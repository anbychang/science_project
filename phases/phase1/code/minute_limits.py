"""Stop a reader that uses minute-table values known to be unfit for results.

Each limit names its columns, its UTC time range and why the values are unfit.
A reader that has checked its own use can pass the limit name in `allowed`."""

from collections import namedtuple
from datetime import datetime, timezone

Limit = namedtuple("Limit", ("name", "columns", "start_us", "stop_us", "reason"))
REPORT = "phases/phase1/report.md"
AP_COLUMNS = ("ap_daily", "ap_now", "ap_3h", "ap_6h", "ap_9h", "ap_12_to_33h_avg", "ap_36_to_57h_avg")


def utc_us(*day):
    """Input: UTC year, month, day. Output: Unix microseconds at 00:00 UTC."""
    return int(datetime(*day, tzinfo=timezone.utc).timestamp()) * 1_000_000


START_US, STOP_US = 0, utc_us(9999, 1, 1)  # the whole table, whatever its Phase 0 range
LIMITS = (
    Limit("ap_not_msis_input", AP_COLUMNS, START_US, STOP_US,
          "the Ap columns start at the current 3-hour slot; MSIS used completed slots only"),
    Limit("ae_real_time", ("ae_nt",), START_US, STOP_US,
          "AE is Kyoto real-time (version 0) or provisional (version 10) data, never final"),
    Limit("sme_few_stations", ("sme_nt",), utc_us(2026, 4, 30), utc_us(2026, 7, 1),
          "SuperMAG had fewer than 50 stations from 2026-04-30 and no data after 2026-05-07 02:35; "
          "the three-year chain keeps this span out of SME use (values here now come from CDPP)"),
    Limit("mean_short_period", ("mean_*",), START_US, STOP_US,
          "mean elements keep a short-period residual of about 60 m; use an orbit average"),
)


def matches(column, pattern):
    """Input: column name and limit pattern (a trailing * matches a prefix). Output: True when they match."""
    return column.startswith(pattern[:-1]) if pattern.endswith("*") else column == pattern


def check_minute_use(columns, start_us, stop_us, allowed=()):
    """Input: columns a reader uses, its UTC [start_us, stop_us), checked limit names. Output: ValueError on unfit use."""
    for limit in LIMITS:
        used = [c for c in columns if any(matches(c, p) for p in limit.columns)]
        if used and start_us < limit.stop_us and stop_us > limit.start_us and limit.name not in allowed:
            raise ValueError(f"Unfit Phase 1 minute values ({limit.name}): {', '.join(used)}; "
                             f"{limit.reason}. See {REPORT}.")
