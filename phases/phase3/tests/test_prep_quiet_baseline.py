"""Check the Phase 3 tables without building a production database."""

import math
import sqlite3
from contextlib import closing

import pytest

from phases.phase3.code.prep_quiet_baseline import (
    MINUTE_US, START_US, build, create_event_minutes_view, insert_quiet_density, insert_quiet_r,
)


def phase_inputs(db, minutes, l2):
    db.execute("ATTACH DATABASE ':memory:' AS p1")
    db.execute("ATTACH DATABASE ':memory:' AS p2")
    db.execute("CREATE TABLE p1.swarm_a_minute_features (minute_time_us INTEGER PRIMARY KEY, rho_l2_kg_m3 REAL)")
    db.executemany("INSERT INTO p1.swarm_a_minute_features VALUES (?,?)", zip(minutes, l2))
    db.execute("CREATE TABLE p2.storm_window (storm_id TEXT, start_time_us INTEGER, end_time_us INTEGER)")


def test_window_edges_and_overlaps_keep_each_storm_minute():
    minutes = [START_US + offset * MINUTE_US for offset in range(4)]
    with closing(sqlite3.connect(":memory:")) as db:
        phase_inputs(db, minutes, [None] * 4)
        db.executemany("INSERT INTO p2.storm_window VALUES (?,?,?)", (
            ("A", minutes[0], minutes[2]), ("B", minutes[1], minutes[3]),
        ))
        create_event_minutes_view(db)
        insert_quiet_density(db, {minutes[1]: 8e-13})

        assert db.execute("SELECT * FROM quiet_density ORDER BY storm_id,minute_time_us").fetchall() == [
            ("A", minutes[0], None), ("A", minutes[1], 8e-13),
            ("B", minutes[1], 8e-13), ("B", minutes[2], None),
        ]


def test_quiet_r_is_the_mean_log_ratio_inside_the_period():
    minutes = [START_US + offset * MINUTE_US for offset in range(100)]
    l2 = [2e-12] * 50 + [4e-12] * 40 + [None] * 10
    with closing(sqlite3.connect(":memory:")) as db:
        phase_inputs(db, minutes, l2)
        quiet = {time_us: 1e-12 for time_us in minutes}
        insert_quiet_r(db, {"A": (minutes[0], minutes[90], minutes[95]),
                            "B": (minutes[0], minutes[0] + 120 * MINUTE_US, minutes[99])}, quiet)

        rows = dict(((storm, (count, r)) for storm, count, r in db.execute(
            "SELECT storm_id,quiet_minute_count,quiet_density_multiplier FROM quiet_r")))
    assert rows["A"][0] == 90 and math.isclose(rows["A"][1], 2.0 ** (130 / 90))
    assert rows["B"] == (90, None)


def test_output_cannot_replace_its_source(tmp_path):
    phase1, phase2 = tmp_path / "phase1.sqlite", tmp_path / "phase2.sqlite"
    for source in (phase1, phase2):
        with pytest.raises(ValueError, match="replace its source"):
            build(source, phase1, phase2)
