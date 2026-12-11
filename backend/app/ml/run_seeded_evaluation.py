"""Run descriptive repeated-seed sensitivity analysis on synthetic telemetry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

try:
    from .generate_dataset import generate_series
    from .train import TARGETS, train_model
except ImportError:
    from generate_dataset import generate_series
    from train import TARGETS, train_model

HERE = Path(__file__).resolve().parent


def _summary(values: list[float]) -> dict[str, float | int]:
    array = np.asarray(values, dtype=float)
    return {
        "n": int(len(array)),
        "mean": float(array.mean()),
        "sd": float(array.std(ddof=1)) if len(array) > 1 else 0.0,
        "min": float(array.min()),
        "max": float(array.max()),
    }


def run(start_seed: int = 0, num_seeds: int = 10, days: int = 60) -> dict:
    if num_seeds < 1 or days < 2:
        raise ValueError("num_seeds must be positive and days must be at least two")
    seed_ids = list(range(start_seed, start_seed + num_seeds))
    per_seed: list[dict] = []
    observations: dict[str, dict[str, list[float]]] = {
        target: {
            metric: []
            for metric in ("mae", "rmse", "r2", "mase", "persistence_mae", "rolling_mean_mae", "seasonal_naive_mae")
        }
        for target in TARGETS
    }

    for seed in seed_ids:
        df = generate_series(days=days, seed=seed)
        for name, (features, label, observation, unit) in TARGETS.items():
            _, metrics = train_model(df, features, label, observation, target_unit=unit)
            row = {"seed": seed, "target": name, "metrics": metrics}
            per_seed.append(row)
            target_values = observations[name]
            target_values["mae"].append(metrics["mae"])
            target_values["rmse"].append(metrics["rmse"])
            target_values["r2"].append(metrics["r2"])
            target_values["mase"].append(metrics["mase"])
            target_values["persistence_mae"].append(metrics["baseline_metrics"]["persistence"]["mae"])
            target_values["rolling_mean_mae"].append(metrics["baseline_metrics"]["rolling_mean"]["mae"])
            target_values["seasonal_naive_mae"].append(metrics["baseline_metrics"]["seasonal_naive"]["mae"])

    summary = {
        target: {metric: _summary(values) for metric, values in target_metrics.items()}
        for target, target_metrics in observations.items()
    }
    result = {
        "schema_version": 1,
        "experiment": "synthetic_one_hour_forecast_repeated_seeds",
        "data_source": "deterministic synthetic generator; not provider-observed",
        "days_per_run": days,
        "seeds": seed_ids,
        "test_fraction": 0.2,
        "summary_is_descriptive_only": True,
        "summary_note": "Seed variation measures sensitivity to synthetic noise, not variation across independent cloud workloads.",
        "summary": summary,
        "per_seed": per_seed,
    }
    destination = HERE / "seeded_evaluation.json"
    destination.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {len(seed_ids)}-seed descriptive evaluation to {destination}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-seed", type=int, default=0)
    parser.add_argument("--num-seeds", type=int, default=10)
    parser.add_argument("--days", type=int, default=60)
    args = parser.parse_args()
    run(start_seed=args.start_seed, num_seeds=args.num_seeds, days=args.days)


if __name__ == "__main__":
    main()
