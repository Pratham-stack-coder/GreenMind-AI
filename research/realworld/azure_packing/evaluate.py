#!/usr/bin/env python3
"""Evaluate a one-hour VM request-arrival forecast on Azure Trace for Packing 2020.

This is an external workload check for request arrivals only. It does not evaluate
GreenMind's five original targets, provider billing, energy, emissions, or transfer
between clouds.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
import sqlite3
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend"))
from app.ml.baseline import horizon_aligned_baselines  # noqa: E402
from app.ml.protocol import MODEL_PARAMETERS  # noqa: E402

HERE = Path(__file__).resolve().parent
DATASET_URL = "https://github.com/Azure/AzurePublicDataset/releases/download/dataset-packing-2020/azurevmallocation_dataset2020_AzurePackingTraceV1.zip"
EXPECTED_ARCHIVE_SHA256 = "af967499c4f2c38bb37f8fbb202768115cff6c2e522272a498a414762d85fe16"
EXPECTED_SQLITE_SHA256 = "bb7e935b0bea31389b99060035f50371e384bb192baf8ed5e75b863f00b8159e"
PERIOD_DAYS = 14
BINS_PER_DAY = 96
SAMPLE_MINUTES = 15
HORIZON = 4


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def open_database(path: Path):
    if path.suffix.lower() == ".zip":
        temporary = tempfile.TemporaryDirectory(prefix="azure-packing-")
        with zipfile.ZipFile(path) as archive:
            bad_member = archive.testzip()
            if bad_member:
                temporary.cleanup()
                raise ValueError(f"Corrupt ZIP member: {bad_member}")
            members = [name for name in archive.namelist() if name.lower().endswith(".sqlite")]
            if len(members) != 1:
                temporary.cleanup()
                raise ValueError(f"Expected exactly one SQLite member; found {len(members)}")
            member = members[0]
            destination = Path(temporary.name) / Path(member).name
            with archive.open(member) as source, destination.open("wb") as target:
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    target.write(block)
        return sqlite3.connect(f"file:{destination}?mode=ro", uri=True), temporary, member
    if path.suffix.lower() == ".sqlite":
        return sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True), None, path.name
    raise ValueError("Dataset input must be the official .zip archive or its .sqlite member")


def load_trace(connection: sqlite3.Connection) -> tuple[np.ndarray, dict]:
    tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "vm" not in tables:
        raise ValueError("SQLite file has no 'vm' table")
    columns = {row[1] for row in connection.execute("PRAGMA table_info(vm)")}
    if not {"starttime", "vmTypeId", "tenantId", "priority"}.issubset(columns):
        raise ValueError("The 'vm' table is missing expected trace columns")

    n_bins = PERIOD_DAYS * BINS_PER_DAY
    arrivals = np.zeros(n_bins, dtype=np.int64)
    query = """
        SELECT CAST(starttime * ? AS INTEGER) AS bin_index, COUNT(*)
        FROM vm
        WHERE starttime >= 0 AND starttime < ?
        GROUP BY bin_index ORDER BY bin_index
    """
    for bin_index, count in connection.execute(query, (BINS_PER_DAY, PERIOD_DAYS)):
        if 0 <= bin_index < n_bins:
            arrivals[bin_index] = count

    total_rows = connection.execute("SELECT COUNT(*) FROM vm").fetchone()[0]
    in_window = connection.execute(
        "SELECT COUNT(*) FROM vm WHERE starttime >= 0 AND starttime < ?", (PERIOD_DAYS,)
    ).fetchone()[0]
    before_window = connection.execute("SELECT COUNT(*) FROM vm WHERE starttime < 0").fetchone()[0]
    missing_start = connection.execute("SELECT COUNT(*) FROM vm WHERE starttime IS NULL").fetchone()[0]
    distinct_types, distinct_tenants = connection.execute(
        "SELECT COUNT(DISTINCT vmTypeId), COUNT(DISTINCT tenantId) FROM vm "
        "WHERE starttime >= 0 AND starttime < ?", (PERIOD_DAYS,)
    ).fetchone()
    priority_counts = {
        str(priority): count
        for priority, count in connection.execute(
            "SELECT priority, COUNT(*) FROM vm WHERE starttime >= 0 AND starttime < ? "
            "GROUP BY priority ORDER BY priority", (PERIOD_DAYS,)
        )
    }
    summary = {
        "sqlite_vm_rows": int(total_rows),
        "requests_with_starttime_in_window": int(in_window),
        "requests_with_negative_starttime_excluded": int(before_window),
        "requests_with_missing_starttime": int(missing_start),
        "distinct_vm_types_in_window": int(distinct_types),
        "distinct_tenants_in_window": int(distinct_tenants),
        "priority_counts_in_window": priority_counts,
        "nonzero_15_minute_bins": int(np.count_nonzero(arrivals)),
        "arrival_count_min": int(arrivals.min()),
        "arrival_count_max": int(arrivals.max()),
        "arrival_count_mean": float(arrivals.mean()),
        "arrival_count_total": int(arrivals.sum()),
    }
    return arrivals, summary


def feature_row(arrivals: np.ndarray, origin: int) -> list[float]:
    # Mirrors the GreenMind synthetic heads' observed value + one-hour rolling
    # statistics + time features. The trace has relative days, not calendar dates.
    history = arrivals[max(0, origin - 3): origin + 1].astype(float)
    slot = origin % BINS_PER_DAY
    return [
        float(arrivals[origin]),
        float(history.mean()),
        float(history.std()),
        math.sin(2.0 * math.pi * slot / BINS_PER_DAY),
        math.cos(2.0 * math.pi * slot / BINS_PER_DAY),
        float(origin / (PERIOD_DAYS * BINS_PER_DAY)),
    ]


def score(actual: np.ndarray, predicted: np.ndarray, mase_scale: float) -> dict[str, float]:
    errors = predicted - actual
    total = float(np.sum((actual - actual.mean()) ** 2))
    return {
        "mae": float(np.mean(np.abs(errors))),
        "rmse": float(np.sqrt(np.mean(errors ** 2))),
        "r2": 1.0 - float(np.sum(errors ** 2)) / total if total else float("nan"),
        "mase": float(np.mean(np.abs(errors)) / mase_scale) if mase_scale else float("nan"),
    }


def run(dataset: Path, output_dir: Path, allow_hash_mismatch: bool = False) -> dict:
    if not dataset.is_file():
        raise FileNotFoundError(f"Dataset file not found: {dataset}")
    input_hash = sha256_file(dataset)
    expected_hash = (
        EXPECTED_ARCHIVE_SHA256 if dataset.suffix.lower() == ".zip" else EXPECTED_SQLITE_SHA256
    )
    if input_hash != expected_hash and not allow_hash_mismatch:
        raise ValueError("Dataset SHA-256 differs from the verified official release file")

    connection, temporary, sqlite_member = open_database(dataset)
    try:
        arrivals, data_summary = load_trace(connection)
    finally:
        connection.close()
        if temporary:
            temporary.cleanup()

    n_bins = len(arrivals)
    n_origins = n_bins - HORIZON
    split = int(0.8 * n_origins)
    # Rolling statistics use min_periods=1, as the project's synthetic features do.
    train_origins = np.arange(0, split - HORIZON, dtype=int)
    test_origins = np.arange(split, n_origins, dtype=int)
    if len(train_origins) == 0 or len(test_origins) == 0:
        raise ValueError("Trace is too short for the selected horizon and split")
    if train_origins[-1] + HORIZON >= split:
        raise AssertionError("A training label reaches or crosses the test-origin boundary")
    if test_origins[0] != split or test_origins[-1] + HORIZON >= n_bins:
        raise AssertionError("Test origins or target timestamps fall outside the trace")

    x_train = np.asarray([feature_row(arrivals, int(t)) for t in train_origins], dtype=float)
    y_train = arrivals[train_origins + HORIZON].astype(float)
    x_test = np.asarray([feature_row(arrivals, int(t)) for t in test_origins], dtype=float)
    actual = arrivals[test_origins + HORIZON].astype(float)

    model = GradientBoostingRegressor(**MODEL_PARAMETERS)
    model.fit(x_train, y_train)
    predictions = {
        "gradient_boosting": np.maximum(model.predict(x_test), 0.0),
        **horizon_aligned_baselines(
            arrivals,
            test_origins,
            horizon=HORIZON,
            rolling_window=4,
            seasonal_period=BINS_PER_DAY,
        ),
    }
    mase_scale = float(np.mean(np.abs(np.diff(arrivals[:split].astype(float)))))
    metrics = {name: score(actual, values, mase_scale) for name, values in predictions.items()}
    output_dir.mkdir(parents=True, exist_ok=True)

    metrics_path = output_dir / "metrics.csv"
    with metrics_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=["method", "target_unit", "mae", "rmse", "r2", "mase"],
            lineterminator="\n",
        )
        writer.writeheader()
        for method, values in metrics.items():
            writer.writerow({"method": method, "target_unit": "requests per 15-minute bin", **values})

    predictions_path = output_dir / "test_predictions.csv"
    with predictions_path.open("w", newline="", encoding="utf-8") as stream:
        fields = ["forecast_origin_bin", "target_bin", "target_relative_day", "actual_vm_requests", *predictions]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for i, origin in enumerate(test_origins):
            row = {
                "forecast_origin_bin": int(origin),
                "target_bin": int(origin + HORIZON),
                "target_relative_day": float((origin + HORIZON) / BINS_PER_DAY),
                "actual_vm_requests": int(actual[i]),
            }
            row.update({method: float(values[i]) for method, values in predictions.items()})
            writer.writerow(row)

    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "name": "Azure Trace for Packing 2020, revision 1, zone A",
            "provenance": "official Microsoft AzurePublicDataset release",
            "documentation_url": "https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md",
            "release_url": DATASET_URL,
            "license": "Creative Commons Attribution 4.0 International (CC BY 4.0)",
            "input_sha256": input_hash,
            "archive_sha256": input_hash if dataset.suffix.lower() == ".zip" else None,
            "sqlite_member_sha256": EXPECTED_SQLITE_SHA256,
            "expected_release_archive_sha256": EXPECTED_ARCHIVE_SHA256,
            "sqlite_member": sqlite_member,
            "release_metadata": data_summary,
            "target": "VM requests whose relative starttime falls in each 15-minute bin",
            "target_unit": "requests per 15-minute bin",
            "excluded_rows": "negative relative starttime indicates requests already active before observation window",
            "time_basis": "relative fractional days; publication does not identify a geographic region",
            "coverage": "one logical Azure zone over 14 days",
        },
        "protocol": {
            "source_dataset": "one 15-minute count series of VM request arrivals",
            "n_bins": int(n_bins),
            "n_forecast_origins": int(n_origins),
            "sample_interval_minutes": SAMPLE_MINUTES,
            "horizon_samples": HORIZON,
            "horizon_minutes": HORIZON * SAMPLE_MINUTES,
            "split_by_forecast_origin": "chronological 80/20 over all targetable origins",
            "split_index": int(split),
            "train_origin_first": int(train_origins[0]),
            "train_origin_last": int(train_origins[-1]),
            "purged_origins": list(range(split - HORIZON, split)),
            "test_origin_first": int(test_origins[0]),
            "test_origin_last": int(test_origins[-1]),
            "training_rows": int(len(train_origins)),
            "test_rows": int(len(test_origins)),
            "feature_names": [
                "request count at forecast origin",
                "mean and population standard deviation of up to four 15-minute counts through origin",
                "sine and cosine of relative time-of-day slot",
                "relative position in the 14-day trace",
            ],
            "model": {
                "class": "sklearn.ensemble.GradientBoostingRegressor",
                **MODEL_PARAMETERS,
                "negative_predictions_clipped_at": 0.0,
            },
            "baselines": {
                "persistence": "observed count at forecast origin",
                "rolling_mean": "mean of latest four available 15-minute bins ending at origin",
                "seasonal_naive": "observed count at target timestamp one day earlier",
            },
            "mase_scale": mase_scale,
            "metrics": metrics,
            "scope_limit": "does not evaluate utilization, network use, billing, energy, carbon, cross-cloud transfer, or operational decisions",
        },
        "software": {
            "python": sys.version.split()[0],
            "numpy": importlib.metadata.version("numpy"),
            "scikit_learn": importlib.metadata.version("scikit-learn"),
            "sqlite": sqlite3.sqlite_version,
        },
        "source_sha256": {
            "evaluate.py": sha256_file(Path(__file__)),
            "backend/app/ml/baseline.py": sha256_file(ROOT / "backend/app/ml/baseline.py"),
            "backend/app/ml/protocol.py": sha256_file(ROOT / "backend/app/ml/protocol.py"),
        },
        "artifact_sha256": {
            "evaluate.py": sha256_file(Path(__file__)),
            "metrics.csv": sha256_file(metrics_path),
            "test_predictions.csv": sha256_file(predictions_path),
        },
    }
    (output_dir / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True, help="Official release .zip or extracted .sqlite")
    parser.add_argument("--output-dir", type=Path, default=HERE / "results")
    parser.add_argument("--allow-hash-mismatch", action="store_true")
    args = parser.parse_args()
    manifest = run(args.dataset, args.output_dir, args.allow_hash_mismatch)
    print(f"Azure VM arrivals: {manifest['protocol']['test_rows']} test forecasts")
    for name, values in manifest["protocol"]["metrics"].items():
        print(f"{name}: MAE={values['mae']:.3f}, RMSE={values['rmse']:.3f}, R2={values['r2']:.3f}, MASE={values['mase']:.3f}")


if __name__ == "__main__":
    main()
