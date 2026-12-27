"""Download Swarm-A DNSAPOD for the Phase 0 range and write its manifest."""

import json
from datetime import date, timedelta
from pathlib import Path

from phases.phase0.code.data.project_range import FIRST_DAY, LAST_DAY
from phases.phase0.code.data.write_raw_file import write_file
from phases.phase0.code.data.density.down_dnsapod_source import (
    OUTPUT_FOLDER,
    SOURCE_NAME,
    download_source_file,
    list_pod_source_files,
    select_source_files,
    sha256_file,
)


def required_days(first_day: date, last_day: date) -> set[str]:
    """Input: inclusive UTC date bounds. Output: {YYYYMMDD, ...}."""
    if first_day > last_day:
        raise ValueError("First day must not follow last day.")
    return {
        (first_day + timedelta(days=offset)).strftime("%Y%m%d")
        for offset in range((last_day - first_day).days + 1)
    }


def download_range(first_day: date, last_day: date, output_folder: Path) -> Path:
    """Input: UTC day bounds and raw folder. Output: verified ZIPs and new manifest."""
    output_folder = Path(output_folder)
    manifest_path = output_folder / f"manifest_dnsapod_{first_day:%Y%m%d}_{last_day:%Y%m%d}.json"

    days = required_days(first_day, last_day)
    listing = list_pod_source_files()
    listed = {match[1] for f in listing if (match := SOURCE_NAME.fullmatch(f["name"]))}
    missing_days = sorted(days - listed)  # ESA has no file for these days
    source_files = select_source_files(listing, days - set(missing_days))
    output_folder.mkdir(parents=True, exist_ok=True)
    records = []
    for index, source_file in enumerate(source_files, start=1):
        local_path = output_folder / source_file["name"]
        download_source_file(source_file, output_folder)
        records.append({
            "name": local_path.name,
            "sha256": sha256_file(local_path),
        })
        if index % 25 == 0 or index == len(source_files):
            print(f"DNSAPOD ZIPs: {index}/{len(source_files)}", flush=True)

    manifest = {
        "collection": "SW_OPER_DNSAPOD_2_",
        "first_day_utc": first_day.isoformat(),
        "last_day_utc": last_day.isoformat(),
        "missing_days_utc": missing_days,
        "files": records,
    }
    write_file(manifest_path, (json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    return manifest_path


def main() -> None:
    """Input: the Phase 0 range. Output: raw ZIPs (existing ones verified) and manifest."""
    print(download_range(FIRST_DAY, LAST_DAY, OUTPUT_FOLDER))


if __name__ == "__main__":
    main()
