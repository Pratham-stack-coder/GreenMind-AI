r"""
Temporal Baselines for Time-Series Forecasting.

DATA TRUTH & SOUNDNESS:
Baselines evaluate temporal persistence on each metric's OWN historical observations:
1. Last-Value (Persistence) Baseline: \hat{y}_t = y_{t-1}
2. Rolling Mean Baseline: \hat{y}_t = (1/k) \sum_{i=1}^k y_{t-i}
3. Daily Seasonal Baseline: \hat{y}_t = y_{t-24h} (96 samples at 15-minute cadence)

Cross-metric comparisons (e.g. comparing future cost to current CPU) are strictly forbidden.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple
import numpy as np

if TYPE_CHECKING:
    import pandas as pd


class BaselineMetrics(NamedTuple):
    mae: float
    rmse: float
    mape: float


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> BaselineMetrics:
    """Calculate MAE, RMSE, and MAPE between ground truth and predictions."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mae = float(np.mean(np.abs(y_true - y_pred)))
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    denom = np.where(np.abs(y_true) < 1e-4, 1.0, np.abs(y_true))
    mape = float(np.mean(np.abs((y_true - y_pred) / denom)) * 100.0)
    return BaselineMetrics(round(mae, 4), round(rmse, 4), round(mape, 2))


def evaluate_temporal_persistence(y_true: np.ndarray, y_prev: np.ndarray) -> BaselineMetrics:
    """Score predictions that use the observation available at each origin."""
    return compute_metrics(y_true, y_prev)


def evaluate_rolling_mean(series: "pd.Series" | np.ndarray, window: int = 4) -> BaselineMetrics:
    """Evaluates rolling average baseline of preceding k time steps."""
    arr = np.asarray(series, dtype=float)
    if len(arr) <= window:
        if len(arr) < 2:
            return BaselineMetrics(0.0, 0.0, 0.0)
        return compute_metrics(arr[1:], arr[:-1])
    y_true = arr[window:]
    y_pred = np.array([np.mean(arr[i : i + window]) for i in range(len(arr) - window)])
    return compute_metrics(y_true, y_pred)


def evaluate_seasonal(series: "pd.Series" | np.ndarray, period: int = 96) -> BaselineMetrics:
    """Evaluate the prior-day lag by default (96 samples at 15-minute cadence)."""
    arr = np.asarray(series, dtype=float)
    if len(arr) <= period:
        if len(arr) < 2:
            return BaselineMetrics(0.0, 0.0, 0.0)
        return compute_metrics(arr[1:], arr[:-1])
    y_true = arr[period:]
    y_pred = arr[:-period]
    return compute_metrics(y_true, y_pred)


def horizon_aligned_baselines(
    observed: np.ndarray | "pd.Series",
    forecast_origins: np.ndarray,
    horizon: int = 4,
    rolling_window: int = 4,
    seasonal_period: int = 96,
) -> dict[str, np.ndarray]:
    """Return baseline predictions at common target timestamps.

    ``observed[t]`` is the observation available at forecast origin ``t`` and
    the model target is ``observed[t + horizon]``. Every prediction uses only
    observations available at origin ``t``.
    """
    values = np.asarray(observed, dtype=float)
    origins = np.asarray(forecast_origins, dtype=int)
    if values.ndim != 1 or origins.ndim != 1:
        raise ValueError("observed series and forecast origins must be one-dimensional")
    if horizon < 1 or rolling_window < 1 or seasonal_period < horizon:
        raise ValueError("invalid horizon, rolling window, or seasonal period")
    targets = origins + horizon
    if len(origins) == 0 or origins.min() < rolling_window - 1 or origins.max() >= len(values):
        raise ValueError("forecast origins do not have sufficient available history")
    seasonal_origins = targets - seasonal_period
    if seasonal_origins.min() < 0 or seasonal_origins.max() >= len(values):
        raise ValueError("seasonal naive requires at least one full seasonal period")
    rolling = np.asarray(
        [values[t - rolling_window + 1 : t + 1].mean() for t in origins],
        dtype=float,
    )
    return {
        "persistence": values[origins],
        "rolling_mean": rolling,
        "seasonal_naive": values[seasonal_origins],
    }
