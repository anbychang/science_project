"""Write SuperMAG SME and GFZ ap sources into the Phase 0 driver SQLite."""

import json
from datetime import datetime, timezone
from pathlib import Path

from phases.phase0.code.data.database.utc_timestamp import time_to_us
from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase0.code.data.geomagnetic.load_supermag_sme import sme_rows
from phases.phase0.code.data.space_weather.load_msis_solar_and_ap import load_gfz_ap

DAY_US = 86_400_000_000
AP_SLOT_US = 10_800_000_000


def write_sme(connection, manifest_path, time_range):
    """Input: SQLite connection, SME manifest, day-aligned [start_us, stop_us)
    Output: number of stored SME minutes"""
    manifest_path = Path(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    records = {record["file_name"]: record for record in manifest["files"]}
    start_us, stop_us = time_range
    if start_us % DAY_US or stop_us % DAY_US:
        raise ValueError("SME time range must use whole UTC days.")

    stored_rows = 0
    for day_start_us in range(start_us, stop_us, DAY_US):
        day = datetime.fromtimestamp(day_start_us / 1_000_000, timezone.utc).date()
        name = f"SME_{day:%Y%m%d}.csv"
        record = records.get(name)
        path = manifest_path.parent / name
        if record is None or not path.is_file() or sha256_file(path) != record["sha256"]:
            raise ValueError(f"SME source missing or changed: {name}")
        rows = list(sme_rows(path, day))
        if sha256_file(path) != record["sha256"]:
            raise ValueError(f"SME source changed during read: {name}")
        connection.executemany("INSERT INTO supermag_sme VALUES (?, ?)", rows)
        stored_rows += len(rows)
    return stored_rows


def write_gfz_ap(connection, gfz_path, time_range):
    """Input: SQLite connection, GFZ ap JSON, [start_us, stop_us)
    Output: number of stored ap slots"""
    rows = [
        (time_to_us(slot_time), ap)
        for slot_time, ap in sorted(load_gfz_ap(gfz_path).items())
        if time_range[0] <= time_to_us(slot_time) < time_range[1]
    ]
    if not rows:
        raise ValueError(f"No GFZ ap slots in the selected range: {gfz_path}")
    if any(later - earlier != AP_SLOT_US for (earlier, _), (later, _) in zip(rows, rows[1:])):
        raise ValueError(f"GFZ ap slots are not continuous: {gfz_path}")
    connection.executemany("INSERT INTO gfz_ap VALUES (?, ?)", rows)
    return len(rows)
