"""Find and merge magnetic storms on the UTC minute grid."""

from datetime import datetime, timezone


MINUTE_US = 60_000_000
HOUR_US = 60 * MINUTE_US
NEAR_GAP_US = 72 * HOUR_US
BEFORE_US = 48 * HOUR_US
AFTER_US = 96 * HOUR_US
THRESHOLD_NT = -100


def constant_runs(rows):
    """Input: time-ordered minute rows. Output: constant contiguous SYM-H runs."""
    current = None
    for time_us, value, version, file_name in rows:
        if current is not None and time_us == current[1] + MINUTE_US and value == current[2]:
            current[1] = time_us
        else:
            if current is not None:
                yield current
            current = [time_us, time_us, value, version, file_name]
    if current is not None:
        yield current


def find_local_minima(rows) -> list[dict]:
    """Input: ordered observed SYM-H rows. Output: sub-threshold local minima."""
    previous = current = None
    minima = []
    for upcoming in constant_runs(rows):
        if previous is not None and current is not None:
            start, end, value, version, file_name = current
            if (value is not None and value < THRESHOLD_NT
                    and previous[2] is not None and upcoming[2] is not None
                    and previous[1] + MINUTE_US == start
                    and end + MINUTE_US == upcoming[0]
                    and value < previous[2] and value < upcoming[2]):
                minima.append({
                    "minimum_time_us": start,
                    "symh_min_nt": value,
                    "symh_version": version,
                    "symh_source_file_name": file_name,
                })
        previous, current = current, upcoming
    return minima


def nearby_groups(minima: list[dict]) -> list[list[dict]]:
    """Input: ordered minima. Output: groups with adjacent gaps below 72 h."""
    groups = []
    for minimum in minima:
        if not groups or minimum["minimum_time_us"] - groups[-1][-1]["minimum_time_us"] >= NEAR_GAP_US:
            groups.append([minimum])
        else:
            groups[-1].append(minimum)
    return groups


def overlapping_groups(near_groups: list[list[dict]]) -> list[list[list[dict]]]:
    """Input: nearby groups. Output: groups with connected storm windows."""
    events = []
    for group in near_groups:
        window_start = group[0]["minimum_time_us"] - BEFORE_US
        if events:
            current_end = max(
                minimum["minimum_time_us"] + AFTER_US
                for near_group in events[-1] for minimum in near_group
            )
            if window_start < current_end:
                events[-1].append(group)
                continue
        events.append([group])
    return events


def storm_id(time_us: int) -> str:
    """Input: UTC minimum time in us. Output: minute-specific storm identifier."""
    moment = datetime.fromtimestamp(time_us // 1_000_000, timezone.utc)
    return moment.strftime("S%Y%m%dT%H%M")


def merge_minima(minima: list[dict]) -> tuple[list[dict], list[dict]]:
    """Input: ordered minima. Output: assigned minima and merged event records."""
    events = []
    for event_groups in overlapping_groups(nearby_groups(minima)):
        members = [minimum for group in event_groups for minimum in group]
        deepest = min(members, key=lambda row: (row["symh_min_nt"], row["minimum_time_us"]))
        event_id = storm_id(deepest["minimum_time_us"])
        events.append({
            "storm_id": event_id,
            "t0_time_us": deepest["minimum_time_us"],
            "symh_min_nt": deepest["symh_min_nt"],
            "window_start_time_us": min(row["minimum_time_us"] - BEFORE_US for row in members),
            "window_end_time_us": max(row["minimum_time_us"] + AFTER_US for row in members),
            "compound": int(len(members) > 1),
            "n_minima": len(members),
        })
        for group in event_groups:
            near_deepest = min(group, key=lambda row: (row["symh_min_nt"], row["minimum_time_us"]))
            for row in group:
                row["storm_id"] = event_id
                row["merge_reason"] = (
                    "representative" if row is deepest else
                    "within_72h" if row is not near_deepest else "overlap_window"
                )
    return minima, events
