# Azure Trace for Packing 2020 attribution

The evaluation uses revision 1 of Microsoft's **Azure Trace for Packing 2020**, a 14-day workload trace represented by one logical zone. The official documentation describes VM request start/end times, anonymized tenant and VM-type identifiers, priority, and requested resource allocations. The trace's `starttime` is a relative fractional-day value; its public description does not identify the zone's geographic region.

The dataset is licensed under **Creative Commons Attribution 4.0 International (CC BY 4.0)**. This repository does not bundle the 51 MB archive. The downloader obtains the official GitHub release and verifies archive SHA-256 `af967499c4f2c38bb37f8fbb202768115cff6c2e522272a498a414762d85fe16`. The evaluator also accepts the extracted SQLite file and verifies member SHA-256 `bb7e935b0bea31389b99060035f50371e384bb192baf8ed5e75b863f00b8159e`.

Attribution required by the dataset documentation:

> Ori Hadary, Luke Marshall, Ishai Menache, Abhisek Pan, David Dion, Esaias Greeff, Star Dorminey, Shailesh Joshi, Yang Chen, Mark Russinovich, and Thomas Moscibroda. “Protean: VM Allocation Service at Scale.” Proceedings of the 14th USENIX Symposium on Operating Systems Design and Implementation (OSDI 2020), USENIX Association, 2020.

Sources:

- [Official dataset documentation](https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md)
- [Official release archive](https://github.com/Azure/AzurePublicDataset/releases/download/dataset-packing-2020/azurevmallocation_dataset2020_AzurePackingTraceV1.zip)
- [Protean paper at USENIX](https://www.usenix.org/conference/osdi20/presentation/hadary)

## Evaluation boundary

The target is the number of VM requests whose relative start time falls in a 15-minute bin. The trace contains requested allocation fields; it does not provide measured running CPU utilization, observed network traffic, provider invoices, energy-meter readings, emissions, or cloud-region identity. Accordingly, this evaluation cannot validate GreenMind-AI's original CPU, memory, network, cost, or carbon targets, nor establish multi-cloud generalization or operational benefit.
