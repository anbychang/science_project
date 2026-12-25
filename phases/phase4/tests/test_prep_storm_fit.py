"""Check the storm fit against known response and event parameters."""

import sqlite3
from contextlib import closing

import numpy as np
import pytest

from phases.phase4.code.prep_storm_fit import (
    MINUTE_US, START_US, TAU_HOURS, WARMUP_MINUTES, build, collect_minutes, fit_shared_gain,
    sme_response, write_storm_fit,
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


def test_fit_minutes_need_warmed_sme_and_both_densities():
    with closing(sqlite3.connect(":memory:")) as db:
        for alias in ("p1", "p3"):
            db.execute(f"ATTACH DATABASE ':memory:' AS {alias}")
        db.execute("CREATE TABLE p1.swarm_a_minute_features (minute_time_us INTEGER, rho_l2_kg_m3 REAL)")
        db.execute("CREATE TABLE p3.quiet_density (storm_id TEXT, minute_time_us INTEGER, rho_msis_quiet_kg_m3 REAL)")
        offsets = [WARMUP_MINUTES - 1, WARMUP_MINUTES, WARMUP_MINUTES + 1, WARMUP_MINUTES + 2]
        observed = [1e-12, 1e-12, None, 1e-12]
        quiet = [1e-12, 1e-12, 1e-12, None]
        for offset, l2, q in zip(offsets, observed, quiet):
            time_us = START_US + offset * MINUTE_US
            db.execute("INSERT INTO p1.swarm_a_minute_features VALUES (?,?)", (time_us, l2))
            for storm in (f"S{index:02d}" for index in range(25)):
                db.execute("INSERT INTO p3.quiet_density VALUES (?,?,?)", (storm, time_us, q))
        response = np.r_[np.full(WARMUP_MINUTES, np.nan), np.zeros(10)]
        *_, eligible = collect_minutes(db, response)
    assert eligible.reshape(25, 4).tolist() == [[False, True, False, False]] * 25
