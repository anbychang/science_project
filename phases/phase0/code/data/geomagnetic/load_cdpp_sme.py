"""Read and validate one daily CDPP-AMDA SME CSV file (time,sme; no header; fill -1e31)."""

import math
from datetime import date, datetime, time, timezone
from pathlib import Path

FILL_VALUE = -1e31


def sme_rows(path: Path, day: date):
    """Input: one CDPP SME CSV and UTC day. Output: (UTC Unix microseconds, SME nT or None, None) per minute.
    The third item is the station count, which CDPP does not give."""
    day_start = datetime.combine(day, time.min, timezone.utc)
    lines = path.read_text(encoding="utf-8").splitlines()
    if len(lines) != 1440:
        raise ValueError(f"Incomplete CDPP SME day: {path.name}")
    for minute, line in enumerate(lines):
        stamp, text = line.split(",")
        actual = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        second = int(day_start.timestamp()) + minute * 60
        if actual.timestamp() != second:
            raise ValueError(f"Unexpected CDPP SME minute: {path.name}:{minute}")
        value = float(text)
        missing = value == FILL_VALUE
        if not missing and (not math.isfinite(value) or value < 0):
            raise ValueError(f"Unexpected CDPP SME value: {path.name}:{minute}")
        yield second * 1_000_000, None if missing else value, None
