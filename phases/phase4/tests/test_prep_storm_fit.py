"""Check the storm fit against known response and event parameters."""

import sqlite3
from contextlib import closing

import numpy as np
import pytest

from phases.phase4.code.calc_orbit_average import orbit_mean, orbit_support_ending_at
from phases.phase4.code.prep_storm_fit import (
    TAU_HOURS, WARMUP_MINUTES, build, fit_shared_gain, sme_response, write_storm_fit,
)


def test_shared_fit_recovers_gain_and_two_event_multipliers():
    time = np.arange(WARMUP_MINUTES + 700)
    sme = 200 + 150 * np.sin(time / 35) + 20 * np.cos(time / 4)
    clock = np.r_[time[-600:-400], time[-300:]]
    storm_indices = np.repeat([0, 1], [200, 300])
    multipliers = np.array([0.8, 1.2])
    quiet = np.full(len(clock), 1e-12)
    known_gain = 0.001
    response = sme_response(sme, TAU_HOURS)[clock]
    observed = quiet * multipliers[storm_indices] * np.exp(known_gain * response)

    gain, offsets, rmse, _, counts = fit_shared_gain(
        response, storm_indices, observed, quiet, len(multipliers),
    )

    np.testing.assert_allclose(gain, known_gain)
    np.testing.assert_allclose(np.exp(offsets), multipliers)
    np.testing.assert_array_equal(counts, [200, 300])
    assert rmse < 1e-10


def test_fit_needs_a_warmed_response():
    with pytest.raises(ValueError, match="warmed"):
        fit_shared_gain(np.array([np.nan]), np.array([0]), np.array([1.0]), np.array([1.0]), 1)


def test_output_cannot_replace_its_source(tmp_path):
    phase1, phase3 = tmp_path / "phase1.sqlite", tmp_path / "phase3.sqlite"
    for source in (phase1, phase3):
        with pytest.raises(ValueError, match="replace its source"):
            build(source, phase1, phase3)


def test_output_keeps_one_row_per_storm():
    with closing(sqlite3.connect(":memory:")) as db:
        storm_index = np.array([0, 0, 1])
        response = np.array([10.0, 20.0, 30.0])
        quiet = np.full(3, 1e-12)
        observed = quiet * np.exp(0.001 * response) * np.array([0.9, 0.9, 1.1])
        fit = fit_shared_gain(response, storm_index, observed, quiet, 2)
        metadata = write_storm_fit(db, np.array(["A", "B"]), np.ones(3, dtype=bool), fit)

        tables = [name for name, in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        rows = db.execute("SELECT storm_id,fit_minute_count FROM storm_fit ORDER BY storm_id").fetchall()

    assert tables == ["analysis_metadata", "storm_fit"]
    assert rows == [("A", 2), ("B", 1)]
    assert metadata["tau_hours"] == TAU_HOURS


def test_orbit_window_ends_at_each_minute_and_needs_a_full_orbit():
    step = 2 * np.pi / 4
    u_rad = np.arange(10) * step
    pair_count = np.full(10, 2)
    support = orbit_support_ending_at(u_rad, pair_count)

    # One orbit is four minutes here: minute i averages minutes i-3..i, so it never uses later data.
    assert support["valid"].tolist() == [False] * 4 + [True] * 6
    assert support["left"][4] == 1 and support["right"][4] == 5
    means = orbit_mean(np.arange(10.0), pair_count, support)
    np.testing.assert_allclose(means[4:], np.arange(4, 10) - 1.5)


def test_orbit_window_needs_80_percent_paired_coverage():
    u_rad = np.arange(10) * (2 * np.pi / 4)
    pair_count = np.array([2, 2, 2, 2, 2, 0, 0, 2, 2, 2])
    support = orbit_support_ending_at(u_rad, pair_count)

    # Paired samples out of 8 possible: minute 4 sees 8, minute 6 sees 4, minute 9 sees 6 (75%).
    assert support["valid"][[4, 6, 9]].tolist() == [True, False, False]
