"""Check historical-only helpers without changing saved research databases."""

import sqlite3
from math import tau

import pytest

from phases.phase1.code.calc_orbit_decay_diagnostics import ordinary_least_squares
from phases.phase1.code.prep_10_phase_orbit_mean import (
    phase_orbit_rows,
    trailing_mean_element_rows,
)


def test_ols_preserves_daily_rate_and_invalid_support():
    """Input: linear orbit means and invalid support. Output: exact rate or ValueError."""
    points = [(index * 86_400_000_000, 6_800_000 - 3 * index) for index in range(4)]
    assert ordinary_least_squares(points) == {
        "rate_m_day": -3.0, "rate_1sigma_m_day": 0.0, "residual_std_m": 0.0,
    }
    for invalid in (points[:2], [(0, 1), (0, 2), (0, 3)]):
        with pytest.raises(ValueError):
            ordinary_least_squares(invalid)


def test_phase_orbit_keeps_historical_weights_and_gap_rejection():
    """Input: one constant orbit or a split orbit. Output: weighted orbit or no complete orbit."""
    rows = [(1, index * 10_000_000, 6_800_000.0, 0.0, tau * index / 600)
            for index in range(600)]
    orbit, = phase_orbit_rows(rows)
    assert orbit[:2] == (5_990_000_000, 0)
    assert orbit[2] == pytest.approx(6_800_000.0, abs=1e-6, rel=0)
    assert orbit[3:9] == pytest.approx((0.0,) * 6, abs=1e-6)
    assert orbit[9] == 600
    assert orbit[12] == 1
    assert list(phase_orbit_rows(rows[:300] + rows[301:])) == []
    split_chunks = [row if index < 300 else (2, *row[1:])
                    for index, row in enumerate(rows)]
    assert list(phase_orbit_rows(split_chunks)) == []


def test_historical_reader_filters_quality_rejection_and_stop_boundary():
    """Input: in-memory legacy mean/quality tables. Output: accepted rows in [start, stop)."""
    with sqlite3.connect(":memory:") as database:
        database.executescript("""
            CREATE TABLE swarm_a_mean_orbit_elements_v1 (
                time_us INTEGER, mean_semi_major_axis_m REAL,
                mean_argument_of_perigee_rad REAL, mean_anomaly_rad REAL,
                rejection_reason TEXT);
            CREATE TABLE swarm_a_pod_quality (
                time_us INTEGER, chunk_id INTEGER, is_usable INTEGER);
            INSERT INTO swarm_a_mean_orbit_elements_v1 VALUES
                (10, 6800000, 0.1, 0.2, NULL),
                (20, 6800001, 0.1, 0.2, 'legacy rejection'),
                (30, 6800002, 0.1, 0.2, NULL),
                (40, 6800003, 0.1, 0.2, NULL);
            INSERT INTO swarm_a_pod_quality VALUES
                (10, 1, 1), (20, 1, 1), (30, 1, 0), (40, 1, 1);
        """)
        assert list(trailing_mean_element_rows(database, 10, 40)) == [
            (1, 10, 6800000.0, 0.1, 0.2),
        ]
