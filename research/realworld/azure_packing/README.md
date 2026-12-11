# External workload evaluation: Azure VM request arrivals

This is a separately reported real-world workload check of one narrowly defined target: VM request-arrival counts in a 15-minute bin, forecast 60 minutes ahead. It uses Microsoft's public Azure Trace for Packing 2020, one logical zone, 14 days. It does not validate the five original GreenMind targets, costs, emissions, or cross-cloud performance.

## Reproduce

From the repository root, install the pinned dependencies for this evaluation:

```bash
python -m pip install -r research/realworld/azure_packing/requirements.txt
python research/realworld/azure_packing/download_dataset.py
python research/realworld/azure_packing/evaluate.py \
  --dataset research/realworld/azure_packing/data/azurevmallocation_dataset2020_AzurePackingTraceV1.zip
```

The download is from the official Microsoft AzurePublicDataset release and is checked against a pinned SHA-256. To use the extracted SQLite file instead, pass its path to `--dataset`; the evaluator checks the extracted member's pinned SHA-256 too. The script opens it read-only, validates the expected schema, and writes `metrics.csv`, `test_predictions.csv`, and `run_manifest.json` under `research/realworld/azure_packing/results/`.

## Protocol

- Convert relative `starttime` days to 15-minute bins using `floor(starttime * 96)`; requests with negative start times are excluded because they began before the observation window.
- Use every forecastable origin in the 1,344-bin series; forecast the count four bins (60 minutes) after the origin.
- Split forecast origins chronologically 80/20 (1,072/268). Purge the four origins immediately before the cutoff so their labels do not cross into the held-out period.
- Use the repository's GradientBoostingRegressor parameters and shared horizon-aligned persistence, rolling-mean, and daily-seasonal baselines. Model inputs are the current count, latest rolling mean and standard deviation, cyclical relative time-of-day, and normalized trace position. Calendar day-of-week is unavailable.
- Report MAE, RMSE, R-squared, and MASE in request-count units. Clip model outputs at zero; score all methods at the same test origins and targets.

Dataset license and citation are in [DATASET_NOTICE.md](DATASET_NOTICE.md). The complete dataset schema, provenance, limitations, metrics, predictions, and software versions are recorded in the run manifest.
