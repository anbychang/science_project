"""The one place that sets the Phase 0 data range. To take in new data, change LAST_DAY and rerun."""

from datetime import date, datetime, timedelta, timezone

FIRST_DAY = date(2014, 7, 1)
LAST_DAY = date(2026, 9, 30)  # DNSAPOD ends here; POD, SME, ap and SYM-H go further (checked 2026-12-27).
SME_CDPP_FIRST_DAY = date(2026, 4, 30)  # SuperMAG has under 50 stations, then no data, from this day.
AP_HISTORY_DAYS = 3  # MSIS needs 57 h of ap before the first minute.


def day_us(day: date) -> int:
    """Input: UTC date. Output: Unix microseconds at 00:00 UTC."""
    return int(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp()) * 1_000_000


TIME_RANGE = (day_us(FIRST_DAY), day_us(LAST_DAY + timedelta(days=1)))  # [start_us, stop_us)
GFZ_AP_NAME = f"gfz_ap_{FIRST_DAY - timedelta(days=AP_HISTORY_DAYS)}_{LAST_DAY}.json"
DENSITY_MANIFEST_NAME = f"manifest_dnsapod_{FIRST_DAY:%Y%m%d}_{LAST_DAY:%Y%m%d}.json"
