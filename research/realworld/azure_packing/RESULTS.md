# Azure Trace for Packing 2020 result

## Task

Forecast the number of VM requests starting in each 15-minute bin, four bins (60 minutes) ahead. The evaluation uses the official Azure Trace for Packing 2020 revision 1, one logical zone, and one chronological holdout. The public documentation does not identify the geographic region. The archive license is CC BY 4.0; see [DATASET_NOTICE.md](DATASET_NOTICE.md).

## Data and split

- 5,559,800 rows in the `vm` table.
- 4,699,435 request starts fall within the 14-day window; 860,365 negative-start requests were excluded because they were already active at observation start.
- 1,344 15-minute bins, 1,340 forecastable origins.
- Chronological 80/20 origin split at 1,072; four origins purged; 1,068 training rows and 268 test forecasts.

## Held-out metrics

| Method | MAE | RMSE | R-squared | MASE |
|---|---:|---:|---:|---:|
| Gradient boosting | 555.89 | 710.11 | 0.469 | 0.450 |
| Origin persistence | 612.99 | 839.17 | 0.259 | 0.496 |
| Four-bin rolling mean | 713.09 | 930.58 | 0.089 | 0.577 |
| Daily seasonal naive | 765.07 | 993.41 | -0.038 | 0.619 |

All errors are requests per 15-minute target bin. The model's MAE was 9.3% lower than persistence in this single held-out segment. This is not a significance or cross-workload result.

## Scope boundary

This trace supports a VM request-arrival count target. It has requested resource allocations but no measured running CPU/memory utilization, observed network traffic, provider bill, energy meter, emissions record, or geographic-region label. It therefore does not validate the manuscript's five original CPU, memory, network, cost, and carbon forecasts or any multi-cloud cost/carbon claim.

The reproducible metrics, per-origin forecasts, and run manifest are in `results/`.
