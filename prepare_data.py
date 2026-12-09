"""Rebuild processed data; --download refreshes only the two public IRS files."""
import argparse
from pathlib import Path
import requests
from migration_data import MigrationData, ROOT, SOURCES

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true", help="Download the fixed 2022–2023 IRS release again")
    args = parser.parse_args()
    if args.download:
        directory = ROOT / "data" / "raw"
        directory.mkdir(exist_ok=True, parents=True)
        for url in SOURCES.values():
            response = requests.get(url, timeout=(15, 90))
            response.raise_for_status()
            if response.content.lstrip().startswith(b"<"):
                raise RuntimeError("IRS returned HTML rather than the requested CSV.")
            (directory / url.rsplit("/", 1)[1]).write_bytes(response.content)
    dataset = MigrationData.load()
    dataset.export_processed()
    print(f"Prepared {len(dataset.counties):,} eligible counties and {len(dataset.flows):,} named domestic flows.")
