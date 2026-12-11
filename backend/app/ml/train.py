"""Train the five one-hour GreenMind-AI regressors on generated telemetry."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score

try:
    from .generate_dataset import FORECAST_HORIZON, STEP_MINUTES, generate_series
    from .baseline import horizon_aligned_baselines
    from .protocol import MODEL_PARAMETERS, PROTOCOL_VERSION, TEST_FRACTION
except ImportError:
    from generate_dataset import FORECAST_HORIZON, STEP_MINUTES, generate_series
    from baseline import horizon_aligned_baselines
    from protocol import MODEL_PARAMETERS, PROTOCOL_VERSION, TEST_FRACTION

HERE = Path(__file__).resolve().parent
SEASONAL_PERIOD = 24 * 60 // STEP_MINUTES

CPU_FEATURES = ["cpu", "hour", "day_of_week", "cpu_rolling_avg_1h", "cpu_rolling_std_1h"]
MEMORY_FEATURES = ["memory", "hour", "day_of_week", "memory_rolling_avg_1h", "memory_rolling_std_1h"]
NETWORK_FEATURES = ["network", "hour", "day_of_week", "network_rolling_avg_1h", "network_rolling_std_1h"]
COST_FEATURES = ["cpu", "memory", "cost_usd", "hour", "day_of_week"]
CARBON_FEATURES = ["carbon_intensity_gco2_per_kwh", "hour", "day_of_week", "cpu"]

# (features, target column, observation column, unit)
TARGETS = {
    "cpu": (CPU_FEATURES, "future_cpu", "cpu", "percentage points"),
    "memory": (MEMORY_FEATURES, "future_memory", "memory", "percentage points"),
    "network": (NETWORK_FEATURES, "future_network", "network", "Mbps"),
    "cost": (COST_FEATURES, "future_cost_usd", "cost_usd", "USD/hour"),
    "carbon": (
        CARBON_FEATURES,
        "future_carbon_gco2_per_hour",
        "carbon_gco2_per_hour",
        "gCO2/hour (synthetic proxy)",
    ),
}


def chronological_split(df, test_frac: float = TEST_FRACTION, horizon: int = FORECAST_HORIZON):
    """Split forecast origins chronologically and purge horizon-crossing labels."""
    if not 0.0 < test_frac < 1.0:
        raise ValueError("test_frac must be between zero and one")
    if horizon < 1:
        raise ValueError("horizon must be positive")
    split_index = int(len(df) * (1.0 - test_frac))
    training_end = split_index - horizon
    if training_end <= 0 or split_index >= len(df):
        raise ValueError("dataset is too short for the requested split and horizon")
    train = df.iloc[:training_end]
    test = df.iloc[split_index:]
    if len(train) and int(train.index[-1]) + horizon >= int(test.index[0]):
        raise AssertionError("a training target crosses the first test forecast origin")
    return train, test


def _metric_set(y_true: np.ndarray, prediction: np.ndarray, mase_scale: float) -> dict[str, float]:
    mae = float(mean_absolute_error(y_true, prediction))
    rmse = float(np.sqrt(np.mean((y_true - prediction) ** 2)))
    return {
        "mae": mae,
        "rmse": rmse,
        "r2": float(r2_score(y_true, prediction)),
        "mase": float(mae / mase_scale) if mase_scale > 0 else float("nan"),
    }


def train_model(
    df,
    features: list[str],
    target: str,
    baseline_col: str,
    target_unit: str = "",
    test_frac: float = TEST_FRACTION,
    horizon: int = FORECAST_HORIZON,
) -> tuple[GradientBoostingRegressor, dict]:
    train, test = chronological_split(df, test_frac=test_frac, horizon=horizon)
    split_index = int(len(df) * (1.0 - test_frac))
    train_origins = np.asarray(train.index, dtype=int)
    test_origins = np.asarray(test.index, dtype=int)

    model = GradientBoostingRegressor(**MODEL_PARAMETERS)
    model.fit(train[features], train[target])
    prediction = model.predict(test[features])
    actual = test[target].to_numpy(dtype=float)

    observed = df[baseline_col].to_numpy(dtype=float)
    baselines = horizon_aligned_baselines(
        observed,
        test_origins,
        horizon=horizon,
        rolling_window=4,
        seasonal_period=SEASONAL_PERIOD,
    )
    # MASE is scaled by one-step naive errors on the observed training history.
    scale = float(np.mean(np.abs(np.diff(observed[:split_index]))))
    model_metrics = _metric_set(actual, prediction, scale)
    baseline_metrics = {
        name: _metric_set(actual, baseline_prediction, scale)
        for name, baseline_prediction in baselines.items()
    }
    persistence_mae = baseline_metrics["persistence"]["mae"]
    importance = {
        feature: round(float(value), 6)
        for feature, value in zip(features, model.feature_importances_)
    }
    metrics = {
        **model_metrics,
        "naive_mae": baseline_metrics["persistence"]["mae"],
        "rolling_mae": baseline_metrics["rolling_mean"]["mae"],
        "seasonal_naive_mae": baseline_metrics["seasonal_naive"]["mae"],
        "baseline_metrics": baseline_metrics,
        "improvement_pct": round(100.0 * (1.0 - model_metrics["mae"] / persistence_mae), 2)
        if persistence_mae > 0
        else 0.0,
        "n_train": int(len(train_origins)),
        "n_test": int(len(test_origins)),
        "n_purged": int(split_index - len(train_origins)),
        "forecast_horizon_minutes": int(horizon * STEP_MINUTES),
        "target_unit": target_unit,
        "feature_importance": importance,
    }
    return model, metrics


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def train_all(days: int = 60, seed: int = 42) -> dict:
    df = generate_series(days=days, seed=seed)
    all_metrics: dict[str, dict] = {}
    feature_importances: dict[str, dict[str, float]] = {}
    artifacts: dict[str, str] = {}

    for name, (features, target, observation, unit) in TARGETS.items():
        model, metrics = train_model(
            df,
            features,
            target,
            observation,
            target_unit=unit,
        )
        model_path = HERE / f"{name}_model.pkl"
        joblib.dump(model, model_path)
        artifacts[model_path.name] = _sha256(model_path)
        if name == "cpu":
            legacy_path = HERE / "model.pkl"
            joblib.dump(model, legacy_path)
            artifacts[legacy_path.name] = _sha256(legacy_path)
        feature_importances[name] = metrics["feature_importance"]
        all_metrics[name] = metrics

    metrics_path = HERE / "metrics.json"
    importance_path = HERE / "feature_importance.json"
    metrics_path.write_text(json.dumps(all_metrics, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    importance_path.write_text(
        json.dumps(feature_importances, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    artifacts[metrics_path.name] = _sha256(metrics_path)
    artifacts[importance_path.name] = _sha256(importance_path)

    manifest = {
        "schema_version": PROTOCOL_VERSION,
        "protocol": "greenmind_synthetic_one_hour_v2",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "data": {
            "source": "deterministic synthetic generator",
            "days": days,
            "seed": seed,
            "sampling_interval_minutes": STEP_MINUTES,
            "rows_after_target_shift": int(len(df)),
            "target_source": "generated telemetry; no provider measurements, billing, or energy data",
        },
        "split": {
            "method": "chronological by forecast origin",
            "test_fraction": TEST_FRACTION,
            "forecast_horizon_samples": FORECAST_HORIZON,
            "purged_origins": FORECAST_HORIZON,
            "training_rows": int(next(iter(all_metrics.values()))["n_train"]),
            "test_rows": int(next(iter(all_metrics.values()))["n_test"]),
        },
        "model": {
            "class": "sklearn.ensemble.GradientBoostingRegressor",
            "parameters": MODEL_PARAMETERS,
            "features_by_target": {name: details[0] for name, details in TARGETS.items()},
        },
        "baselines": {
            "persistence": "observation available at each forecast origin",
            "rolling_mean": "mean of the four observed 15-minute bins ending at each origin",
            "seasonal_naive": "observation at the target timestamp one day earlier",
        },
        "metrics": ["MAE", "RMSE", "R2", "MASE"],
        "carbon_target": {
            "unit": "gCO2/hour",
            "power_assumption_kw": 0.35,
            "intensity_source": "synthetic fixed regional intensity curve",
            "measurement_status": "synthetic proxy, not measured energy or emissions",
        },
        "software": {
            "python": sys.version.split()[0],
            "numpy": importlib.metadata.version("numpy"),
            "pandas": importlib.metadata.version("pandas"),
            "scikit_learn": importlib.metadata.version("scikit-learn"),
            "joblib": importlib.metadata.version("joblib"),
        },
        "artifacts_sha256": artifacts,
        "results": all_metrics,
    }
    manifest_path = HERE / "evaluation_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {"metrics": all_metrics, "manifest": manifest}


def main(days: int = 60, seed: int = 42) -> dict:
    result = train_all(days=days, seed=seed)
    for name, metrics in result["metrics"].items():
        print(
            f"{name}: MAE={metrics['mae']:.4f} {metrics['target_unit']}; "
            f"persistence={metrics['naive_mae']:.4f}; "
            f"rolling={metrics['rolling_mae']:.4f}; "
            f"seasonal={metrics['seasonal_naive_mae']:.4f}"
        )
    print(f"Wrote protocol-v{PROTOCOL_VERSION} metrics, manifest, and model artifacts to {HERE}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=60)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    main(days=args.days, seed=args.seed)
