# Rolling evaluation of cloud request arrivals

This evaluation forecasts the count in a 15-minute bin one hour after the latest observed bin. The two traces are evaluated and fitted separately. Errors are expressed in each trace's own request units.

## Input data

- [Azure Trace for Packing 2020, revision 1](https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md). Microsoft Azure, one logical zone over fourteen days, with relative fractional-day VM start timestamps. The evaluator counts starts in the collection window and excludes negative start times. Cite [Hadary et al., Protean (OSDI 2020)](https://www.usenix.org/conference/osdi20/presentation/hadary).
- [Azure Functions Dataset 2019](https://github.com/Azure/AzurePublicDataset/blob/master/AzureFunctionsDataset2019.md). Microsoft Azure, fourteen days in July 2019, with minute-level invocation counts from a random sample of applications at an undisclosed sampling rate. The evaluator reads the fourteen invocation CSVs and sums the observed counts across rows and consecutive 15-minute intervals. It does not extrapolate to provider-wide traffic. Cite [Shahrad et al., Serverless in the Wild (USENIX ATC 2020)](https://www.usenix.org/conference/atc20/presentation/shahrad).

The traces are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The aggregate series in results are derived from those traces. Neither trace supplies geographic coverage suitable for comparing regions, measured costs or measured emissions. The tasks use the same forecast horizon and aggregation period, with VM request starts and sampled function invocations representing different workload types from one provider.

## Reproduce

Using Python 3.12.16, run the following commands from this directory. The manifests record the input archive SHA-256 and output hashes. The Functions archive used for the published results has SHA-256 `aff8b3ca7240a41a109e4ee598e0a96e45fcb92e7b8395ac19cb3748cd260d89`.

```sh
python -m pip install -r requirements.txt
curl -fL https://github.com/Azure/AzurePublicDataset/releases/download/dataset-packing-2020/azurevmallocation_dataset2020_AzurePackingTraceV1.zip -o packing.zip
curl -fL https://github.com/Azure/AzurePublicDataset/releases/download/dataset-functions-2019/azurefunctions_dataset2019_azurefunctions-dataset2019.tar.xz -o functions.tar.xz
python evaluate.py --packing packing.zip --functions functions.tar.xz --out reproduced
```

## Forecast protocol

Use days 1–7 for initial training and days 8–14 as seven successive test windows defined by forecast origin. Refit at the start of each window using an expanding past. Purge the four training origins immediately before each boundary so their labels precede the first test origin. The final window has 92 origins because the last four labels fall beyond the trace. Features are the latest count, mean and population standard deviation of up to four observed bins, sine and cosine of the time slot within the trace day, and elapsed days. The same features go to both fitted models. Standardization is fitted on the training rows for each Ridge model. Ridge alpha is fixed at 1.0. Gradient boosting uses 150 estimators, depth 3, learning rate 0.08 and seed 42. Hyperparameters are fixed for this comparison. Both fitted count forecasts are clipped below at zero.

Comparators are persistence, four-bin rolling mean, and daily seasonal naive at the target time. MAE is primary. Pooled MAE weights each forecast equally, and pooled RMSE uses squared errors. Mean absolute scaled error (MASE) uses the fold's pre-cutoff mean absolute one-step change, with pooled MASE weighted by the number of forecasts per fold. The fold metrics, individual predictions, aggregate counts, and source and result hashes are included. Comparisons are descriptive. Forecast observations and expanding training windows can overlap in time and cannot be treated as independent evidence for a significance claim.
