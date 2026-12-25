"""Read and validate one daily SuperMAG SME CSV file."""

import csv
import math
from datetime import date, datetime, time, timezone
from pathlib import Path


def sme_rows(path: Path, day: date):
    """Input: one raw SME CSV and UTC day. Output: (UTC Unix microseconds, SME nT or None, station count) per minute."""
    day_start = int(datetime.combine(day, time.min, timezone.utc).timestamp())
    with path.open(newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != ["tval", "SME", "SMEnum"]:
            raise ValueError(f"Unexpected SME columns: {path.name}")
        row_count = 0
        for minute, row in enumerate(reader):
            row_count += 1
            second = int(float(row["tval"]))
            if float(row["tval"]) != second or second != day_start + minute * 60:
                raise ValueError(f"Unexpected SME minute: {path.name}:{minute}")
            value = float(row["SME"])
            stations = int(row["SMEnum"])
            missing = value == 999999.0 and stations == 0
            if not missing and (not math.isfinite(value) or value < 0 or value >= 999998 or stations < 1):
                raise ValueError(f"Unexpected SME value: {path.name}:{minute}")
            if (value == 999999.0) != (stations == 0):
                raise ValueError(f"Ambiguous SME fill: {path.name}:{minute}")
            time_us = second * 1_000_000
            yield time_us, None if missing else value, stations
        if row_count != 1440:
            raise ValueError(f"Incomplete SME day: {path.name}")
