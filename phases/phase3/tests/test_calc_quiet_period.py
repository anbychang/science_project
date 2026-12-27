"""Check the quiet-period rules on short synthetic series."""

import numpy as np

import pytest

from phases.phase2.code.calc_symh_storm_events import storm_id
from phases.phase3.code.calc_quiet_period import (
    MIN_RUN_MINUTES, MINUTE_US, TAU_GRID_HOURS, WARMUP_MINUTES, density_multiplier,
    quiet_minutes, quiet_periods, quiet_runs, run_after, run_before,
)


def test_tau_grid_has_41_values_from_0_to_10_hours():
    assert len(TAU_GRID_HOURS) == 41
    assert TAU_GRID_HOURS[0] == 0 and TAU_GRID_HOURS[-1] == 10


def test_quiet_needs_warmup_low_ap_low_sme_and_a_forgotten_storm():
    size = WARMUP_MINUTES + 3000
    sme = np.full(size, 65.0)
    ap = np.full(size, 3.0)
    sme[WARMUP_MINUTES + 1000] = 2000.0
    ap[WARMUP_MINUTES + 2500] = 5.0
    quiet = quiet_minutes(sme, ap)

    assert not quiet[:WARMUP_MINUTES].any()
    assert quiet[WARMUP_MINUTES:WARMUP_MINUTES + 1000].all()
    assert not quiet[WARMUP_MINUTES + 1000]
    assert not quiet[WARMUP_MINUTES + 1001]
    assert not quiet[WARMUP_MINUTES + 2500]


def test_each_sme_gap_restarts_the_warmup():
    sme = np.full(2 * WARMUP_MINUTES + 200, 65.0)
    sme[WARMUP_MINUTES + 100] = np.nan
    quiet = quiet_minutes(sme, np.zeros(len(sme)))

    assert quiet[WARMUP_MINUTES:WARMUP_MINUTES + 100].all()
    assert not quiet[WARMUP_MINUTES + 100:2 * WARMUP_MINUTES + 101].any()
    assert quiet[2 * WARMUP_MINUTES + 101:].all()


def test_runs_need_90_minutes_and_pick_the_nearest_side():
    quiet = np.zeros(1000, dtype=bool)
    quiet[0:MIN_RUN_MINUTES] = True
    quiet[200:200 + MIN_RUN_MINUTES - 1] = True
    quiet[400:500] = True
    quiet[800:900] = True
    runs = quiet_runs(quiet)

    assert runs == [(0, 90), (400, 500), (800, 900)]
    assert run_before(runs, 600) == (400, 500)
    assert run_before(runs, 450) == (0, 90)
    assert run_after(runs, 600) == (800, 900)
    assert run_before(runs, 50) is None


def test_multiplier_is_the_mean_log_ratio_and_needs_80_percent_coverage():
    observed = np.array([1.0, 2.0, 4.0, np.nan, 8.0])
    quiet = np.ones(5)
    multiplier, count = density_multiplier(observed, quiet, 5)
    assert count == 4 and np.isclose(multiplier, 2.0 ** 1.5)
    assert density_multiplier(observed[:3], quiet[:3], 5) == (None, 3)



def storm_series():
    """Six quiet days with SME spikes at minutes 5000 and 6050, and SYM-H minima at 6000 and 6100."""
    time_us = np.arange(8640, dtype=np.int64) * MINUTE_US
    sme, ap, sym_h = np.full(8640, 65.0), np.full(8640, 2.0), np.zeros(8640)
    sme[5000:5010] = sme[6050:6060] = 500.0
    sym_h[6000], sym_h[6100] = -150.0, -200.0
    return time_us, sme, ap, sym_h, storm_id(6100 * MINUTE_US)


def test_quiet_period_ends_before_the_first_minimum_not_t0():
    time_us, sme, ap, sym_h, storm = storm_series()
    assert quiet_periods(time_us, sme, ap, sym_h, [storm]) == {
        storm: (WARMUP_MINUTES * MINUTE_US, 5000 * MINUTE_US, 6000 * MINUTE_US)}


def test_quiet_periods_stop_without_a_period_or_with_other_storms():
    time_us, sme, ap, sym_h, storm = storm_series()
    with pytest.raises(ValueError, match="storms differ"):
        quiet_periods(time_us, sme, ap, sym_h, [storm, "S20990101T0000"])
    ap[:6000] = 5.0
    with pytest.raises(ValueError, match="No quiet period"):
        quiet_periods(time_us, sme, ap, sym_h, [storm])
