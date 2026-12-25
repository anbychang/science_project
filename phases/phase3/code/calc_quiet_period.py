"""Find quiet SME periods and the observed-to-quiet density ratio inside them."""

import numpy as np

from phases.phase2.code.calc_symh_storm_events import find_local_minima, merge_minima
from phases.phase3.code.calc_sme_filter_and_orbit_average import filtered_sme


QUIET_AP = 4.0  # quiet MSIS ap and the quiet-period ap limit
MINUTE_US = 60_000_000
SME_REFERENCE_NT = 65.0
NEAR_ZERO_NT = 25.0
TAU_GRID_HOURS = tuple(0.25 * step for step in range(41))
WARMUP_MINUTES = 3 * 1440
MIN_RUN_MINUTES = 90
MIN_OBSERVED_FRACTION = 0.8


def quiet_minutes(sme_nt, ap):
    """Mark minutes with low ap whose SME response is near zero for every tau."""
    quiet = np.zeros(len(sme_nt), dtype=bool)
    edges = np.flatnonzero(np.diff(np.r_[False, np.isfinite(sme_nt), False]))
    for start, stop in zip(edges[::2], edges[1::2], strict=True):
        segment = sme_nt[start:stop]
        with np.errstate(invalid="ignore"):
            selected = ap[start:stop] <= QUIET_AP
        selected[:WARMUP_MINUTES] = False
        for tau_hours in TAU_GRID_HOURS:
            response = filtered_sme(segment, tau_hours) - SME_REFERENCE_NT
            selected &= np.abs(response) <= NEAR_ZERO_NT
        quiet[start:stop] = selected
    return quiet


def quiet_runs(quiet):
    """Return (start, stop) index pairs of quiet runs of at least 90 minutes."""
    edges = np.flatnonzero(np.diff(np.r_[False, quiet, False]))
    return [(int(start), int(stop)) for start, stop in zip(edges[::2], edges[1::2], strict=True)
            if stop - start >= MIN_RUN_MINUTES]


def run_before(runs, index):
    """Return the run that ends closest before a minute index, or None."""
    return max((run for run in runs if run[1] <= index), key=lambda run: run[1], default=None)


def run_after(runs, index):
    """Return the run that starts closest after a minute index, or None."""
    return min((run for run in runs if run[0] >= index), key=lambda run: run[0], default=None)


def quiet_periods(time_us, sme_nt, ap, sym_h_nt, storms):
    """Return {storm: (start_us, stop_us, anchor_us)} for the quiet run before each storm's first strong minimum.

    time_us must be a gap-free minute clock; stop_us is exclusive.
    """
    minima, _ = merge_minima(find_local_minima(
        (int(t), None if np.isnan(v) else float(v), None, None) for t, v in zip(time_us, sym_h_nt)))
    anchors = {}
    for minimum in minima:
        storm, anchor = minimum.get("storm_id"), minimum["minimum_time_us"]
        if storm in storms:
            anchors[storm] = min(anchors.get(storm, anchor), anchor)
    if sorted(anchors) != sorted(storms):
        raise ValueError("The storms differ from the storms of the SYM-H minima.")
    runs = quiet_runs(quiet_minutes(sme_nt, ap))
    periods = {}
    for storm, anchor in anchors.items():
        run = run_before(runs, (anchor - int(time_us[0])) // MINUTE_US)
        if run is None:
            raise ValueError(f"No quiet period before {storm}.")
        start, stop = (int(time_us[0]) + index * MINUTE_US for index in run)
        periods[storm] = (start, stop, anchor)
    return periods


def density_multiplier(observed, quiet, run_minutes):
    """Return the median observed/quiet ratio and its minute count; None if under 80% coverage."""
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = np.asarray(observed, dtype=float) / np.asarray(quiet, dtype=float)
    ratio = ratio[np.isfinite(ratio) & (ratio > 0)]
    if len(ratio) < MIN_OBSERVED_FRACTION * run_minutes:
        return None, len(ratio)
    return float(np.median(ratio)), len(ratio)
