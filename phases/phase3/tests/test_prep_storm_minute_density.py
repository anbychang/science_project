"""Check the Phase 2 window handoff without building a production database."""

import sqlite3
from contextlib import closing

import numpy as np

from phases.phase3.code.prep_storm_minute_density import (
    MINUTE_US, START_US, create_event_minutes_view, insert_minutes,
)


def test_window_edges_and_overlaps_preserve_phase1_minute_values():
    minutes = [START_US + offset * MINUTE_US for offset in range(4)]
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("ATTACH DATABASE ':memory:' AS p1")
        db.execute("ATTACH DATABASE ':memory:' AS p2")
        db.execute("""
            CREATE TABLE p1.swarm_a_minute_features (
                minute_time_us INTEGER PRIMARY KEY, rho_l2_kg_m3 REAL, rho_msis_kg_m3 REAL,
                paired_sample_count INTEGER
            )
        """)
        db.executemany("INSERT INTO p1.swarm_a_minute_features VALUES (?,?,?,?)", (
            (minutes[0], 2e-12, 1e-12, 2),
            (minutes[1], None, None, 0),
            (minutes[2], 4e-12, 3e-12, 1),
            (minutes[3], 6e-12, 5e-12, 2),
        ))
        db.execute("CREATE TABLE p2.storm_window (storm_id TEXT, start_time_us INTEGER, end_time_us INTEGER)")
        db.executemany("INSERT INTO p2.storm_window VALUES (?,?,?)", (
            ("A", minutes[0], minutes[2]),
            ("B", minutes[1], minutes[3]),
        ))
        create_event_minutes_view(db)
        insert_minutes(db, {minutes[1]: 8e-13}, np.zeros(4))

        assert db.execute("""
            SELECT storm_id,minute_time_us,rho_l2_kg_m3,rho_msis_kg_m3,
                   rho_msis_quiet_kg_m3,paired_sample_count
            FROM phase3_minute_density ORDER BY storm_id,minute_time_us
        """).fetchall() == [
            ("A", minutes[0], 2e-12, 1e-12, None, 2),
            ("A", minutes[1], None, None, 8e-13, 0),
            ("B", minutes[1], None, None, 8e-13, 0),
            ("B", minutes[2], 4e-12, 3e-12, None, 1),
        ]
