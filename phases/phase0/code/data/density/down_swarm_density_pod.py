"""Retain the historical P2.2 DNSAPOD storm-window download entry."""

import json
import sqlite3
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

from phases.phase0.code.data.down_raw_file import write_new
from phases.phase0.code.data.density.down_dnsapod_source import (
    OUTPUT_FOLDER,
    SOURCE_NAME,
    SOURCE_SERVER,
    download_source_file,
    list_pod_source_files,
    select_source_files,
    sha256_file,
    verify_zip,
)
STORM_DATABASE = Path("phases/phase2/data/sqlite/swarm_a_phase2_storm_p2_2.sqlite")
MANIFEST_NAME = "manifest_p2_4_3year.json"
MICROSECONDS_PER_SECOND = 1_000_000


def required_source_days(database_path: Path) -> set[str]:
    """Input: P2.2 SQLite path. Output: UTC YYYYMMDD days touching selected six-day windows."""
    connection = sqlite3.connect(database_path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        storm_times_us = [
            row[0] for row in connection.execute(
                "SELECT t0_time_us FROM storm_candidate_v1 "
                "WHERE symh_screening_status = 'selected'"
            )
        ]
    finally:
        connection.close()
    if not storm_times_us:
        raise ValueError("P2.2 has no selected storms.")

    days = set()
    for storm_time_us in storm_times_us:
        storm_time = datetime.fromtimestamp(
            storm_time_us / MICROSECONDS_PER_SECOND, timezone.utc
        )
        window_start = storm_time - timedelta(hours=48)
        window_end = storm_time + timedelta(hours=96)
        day = window_start.date()
        while datetime.combine(day, time.min, timezone.utc) < window_end:
            days.add(day.strftime("%Y%m%d"))
            day += timedelta(days=1)
    return days


def write_manifest(source_files: list[dict], output_folder: Path) -> Path:
    """Input: selected ESA records and verified ZIP folder. Output: JSON manifest path."""
    manifest_path = output_folder / MANIFEST_NAME
    if manifest_path.exists():
        raise FileExistsError(f"Manifest already exists: {manifest_path}")
    records = []
    for source_file in source_files:
        local_path = output_folder / source_file["name"]
        records.append({
            "name": source_file["name"],
            "source_path": source_file["path"],
            "source_mtime_utc": datetime.fromtimestamp(
                source_file["mtime"], timezone.utc
            ).isoformat(),
            "downloaded_at_utc": datetime.fromtimestamp(
                local_path.stat().st_mtime, timezone.utc
            ).isoformat(),
            "size_bytes": source_file["size"],
            "sha256": sha256_file(local_path),
        })
    manifest = {
        "source": SOURCE_SERVER,
        "collection": "SW_OPER_DNSAPOD_2_",
        "storm_database": STORM_DATABASE.as_posix(),
        "storm_database_sha256": sha256_file(STORM_DATABASE),
        "selected_storm_status": "selected",
        "window_before_hours": 48,
        "window_after_hours": 96,
        "files": records,
    }
    write_new(manifest_path, (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return manifest_path


def main() -> None:
    """Input: P2.2 selected storms and ESA listing. Output: ZIP files and manifest."""
    if (OUTPUT_FOLDER / MANIFEST_NAME).exists():
        raise FileExistsError(f"Manifest already exists: {OUTPUT_FOLDER / MANIFEST_NAME}")
    days = required_source_days(STORM_DATABASE)
    source_files = select_source_files(list_pod_source_files(), days)
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    for index, source_file in enumerate(source_files, start=1):
        download_source_file(source_file, OUTPUT_FOLDER)
        print(f"[{index}/{len(source_files)}] {source_file['name']}", flush=True)
    manifest_path = write_manifest(source_files, OUTPUT_FOLDER)
    print(f"Complete: {len(source_files)} DNSAPOD ZIPs; {manifest_path}")


if __name__ == "__main__":
    main()
