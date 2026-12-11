#!/usr/bin/env python3
"""Download the official Azure Trace for Packing 2020 archive and verify it."""
from __future__ import annotations
import hashlib
import urllib.request
from pathlib import Path

URL = "https://github.com/Azure/AzurePublicDataset/releases/download/dataset-packing-2020/azurevmallocation_dataset2020_AzurePackingTraceV1.zip"
SHA256 = "af967499c4f2c38bb37f8fbb202768115cff6c2e522272a498a414762d85fe16"
DESTINATION = Path(__file__).resolve().parent / "data" / "azurevmallocation_dataset2020_AzurePackingTraceV1.zip"


def main() -> None:
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    if not DESTINATION.exists():
        temporary = DESTINATION.with_suffix(".zip.part")
        urllib.request.urlretrieve(URL, temporary)
        temporary.replace(DESTINATION)
    digest = hashlib.sha256(DESTINATION.read_bytes()).hexdigest()
    if digest != SHA256:
        DESTINATION.unlink(missing_ok=True)
        raise SystemExit(f"Archive SHA-256 mismatch; removed download: {digest}")
    print(f"Verified official archive: {DESTINATION}")
    print(f"SHA-256: {digest}")


if __name__ == "__main__":
    main()
