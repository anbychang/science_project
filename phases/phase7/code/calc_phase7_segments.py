"""Find the Phase 7 storms with the Phase 2 rule and the day ranges each storm needs."""

from datetime import date, datetime, timedelta, timezone

from phases.phase2.code.calc_symh_storm_events import MINUTE_US, find_local_minima, merge_minima

DAY_US = 86_400_000_000
DAYS_BEFORE = 45
DAYS_AFTER = 2


def utc_us(day: date) -> int:
    """Input: UTC day. Output: its 00:00 in Unix microseconds."""
    return int(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp()) * 1_000_000


def utc_day(time_us: int) -> date:
    """Input: Unix microseconds. Output: UTC day."""
    return datetime.fromtimestamp(time_us // 1_000_000, timezone.utc).date()


def storm_events(sym_h: dict[int, float], start_us: int, stop_us: int) -> list[dict]:
    """Input: {minute time_us: SYM-H nT} and [start, stop). Output: Phase 2 merged storm events."""
    rows = ((t, sym_h.get(t), None, None) for t in range(start_us, stop_us, MINUTE_US))
    return merge_minima(find_local_minima(rows))[1]


def segments(events: list[dict]) -> list[tuple[date, date]]:
    """Input: storm events. Output: merged [first day, stop day) ranges, 45 d before to 2 d after."""
    ranges = sorted((utc_day(e["window_start_time_us"]) - timedelta(DAYS_BEFORE),
                     utc_day(e["window_end_time_us"]) + timedelta(DAYS_AFTER)) for e in events)
    merged = []
    for first, stop in ranges:
        if merged and first <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], stop))
        else:
            merged.append((first, stop))
    return merged


def segment_days(ranges: list[tuple[date, date]]) -> list[date]:
    """Input: [first, stop) day ranges. Output: every UTC day in them, in order."""
    return [first + timedelta(k) for first, stop in ranges for k in range((stop - first).days)]
