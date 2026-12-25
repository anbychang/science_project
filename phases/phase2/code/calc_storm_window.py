"""Find the storm window on the Phase 1 minute grid."""

import math
from bisect import bisect_left

from phases.phase2.code.calc_symh_storm_events import HOUR_US, MINUTE_US


PHASE_ORBITS_BEFORE = 31
PHASE_ORBITS_AFTER = 62
FETCH_BEFORE_US = 60 * HOUR_US
FETCH_AFTER_US = 110 * HOUR_US
ONSET_LEVEL_NT = -30
RECOVERY_HOLD_MINUTES = 6 * 60


def storm_window(rows, t0_us):
    """Return the inclusive start and exclusive end of the storm window."""
    times, phases = [], []
    zero_index = None
    for row in rows:
        minute, usable, angle = row["minute_time_us"], row["usable"], row["u_rad"]
        if usable not in (0, 1):
            raise ValueError("Invalid Phase 1 usable flag.")
        if usable and (angle is None or not 0 <= angle < math.tau):
            raise ValueError("Invalid Phase 1 minute phase.")
        step = (angle - previous + math.pi) % math.tau - math.pi if usable and times else 0
        if not usable or (times and (minute - times[-1] != MINUTE_US or not 0 < step < math.pi)):
            if zero_index is not None:
                break
            times, phases = [], []
        if not usable:
            continue
        if minute == t0_us:
            zero_index = len(times)
        phases.append(phases[-1] + step if times else angle)
        times.append(minute)
        previous = angle

    if zero_index is None:
        return None
    zero = phases[zero_index]
    lower = zero - PHASE_ORBITS_BEFORE * math.tau
    upper = zero + PHASE_ORBITS_AFTER * math.tau
    if phases[0] > lower or phases[-1] < upper:
        return None
    start, stop = bisect_left(phases, lower), bisect_left(phases, upper)
    return times[start], times[stop]


def onset_window(times, symh_nt, t0_us):
    """Input: complete minute clock, SYM-H in nT, storm t0. Output: first minute below
    ONSET_LEVEL_NT before t0 (inclusive) and first minute of a held recovery (exclusive)."""
    zero = bisect_left(times, t0_us)
    if zero == len(times) or times[zero] != t0_us or symh_nt[zero] >= ONSET_LEVEL_NT:
        raise ValueError("Storm t0 is not a minute below the onset level.")
    start = zero
    while start > 0 and symh_nt[start - 1] < ONSET_LEVEL_NT:
        start -= 1
    if start == 0:
        return None
    held = 0
    for index in range(zero + 1, len(times)):
        held = held + 1 if symh_nt[index] >= ONSET_LEVEL_NT else 0
        if held == RECOVERY_HOLD_MINUTES:
            return times[start], times[index - held + 1]
    return None
