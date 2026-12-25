"""Find quiet SME periods and the observed-to-quiet density ratio inside them."""

import numpy as np

from phases.phase3.code.calc_sme_filter_and_orbit_average import filtered_sme


QUIET_AP = 4.0
QUIET_SME_MAX_NT = 100.0
SME_REFERENCE_NT = 65.0
NEAR_ZERO_NT = 25.0
TAU_GRID_HOURS = tuple(0.25 * step for step in range(41))
WARMUP_MINUTES = 3 * 1440
MIN_RUN_MINUTES = 90
MIN_OBSERVED_FRACTION = 0.8


def quiet_minutes(sme_nt, ap):
    """Mark minutes with low ap and SME whose response is near zero for every tau."""
    quiet = np.zeros(len(sme_nt), dtype=bool)
    edges = np.flatnonzero(np.diff(np.r_[False, np.isfinite(sme_nt), False]))
    for start, stop in zip(edges[::2], edges[1::2], strict=True):
        segment = sme_nt[start:stop]
        with np.errstate(invalid="ignore"):
            selected = (ap[start:stop] <= QUIET_AP) & (segment <= QUIET_SME_MAX_NT)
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


def density_multiplier(observed, quiet, run_minutes):
    """Return the median observed/quiet ratio and its minute count; None if under 80% coverage."""
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = np.asarray(observed, dtype=float) / np.asarray(quiet, dtype=float)
    ratio = ratio[np.isfinite(ratio) & (ratio > 0)]
    if len(ratio) < MIN_OBSERVED_FRACTION * run_minutes:
        return None, len(ratio)
    return float(np.median(ratio)), len(ratio)
