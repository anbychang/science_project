"""Check reconstruction bounds and protection of retained sources."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from phases.phase1.code.prep_10_phase_orbit_mean import trailing_mean_element_rows
from phases.phase1.code.prep_legacy_input import copy_columns, ordered_legacy_rows, rebuild_legacy_input


class LegacyInputTest(unittest.TestCase):
    """Input: small historical tables. Output: explicit bounded copy or protected old file."""

    def test_copy_keeps_keys_and_half_open_scope(self):
        """Input: three source keys. Output: only [10,30), original values and unique key."""
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("ATTACH DATABASE ':memory:' AS source")
            db.execute("CREATE TABLE source.original (time_us INTEGER PRIMARY KEY, value REAL)")
            db.executemany("INSERT INTO source.original VALUES (?,?)", [(10, 1.), (20, 2.), (30, 3.)])
            self.assertEqual(copy_columns(db, "original", ["time_us", "value"], (10, 30)), 2)
            self.assertEqual(db.execute("SELECT * FROM original ORDER BY time_us").fetchall(),
                             [(10, 1.), (20, 2.)])
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("INSERT INTO original VALUES (10,99)")

    def test_reconstruction_does_not_replace_existing_file(self):
        """Input: existing source or target. Output: unchanged file bytes."""
        with tempfile.TemporaryDirectory() as folder:
            source, target = (Path(folder) / name for name in ("source.sqlite", "target.sqlite"))
            source.write_bytes(b"retained source")
            target.write_bytes(b"old target")
            with self.assertRaises(FileExistsError):
                rebuild_legacy_input(source, target)
            with self.assertRaisesRegex(ValueError, "Output must differ"):
                rebuild_legacy_input(source, source)
            self.assertEqual(source.read_bytes(), b"retained source")
            self.assertEqual(target.read_bytes(), b"old target")

    def test_bounded_reader_matches_historical_order_and_filters(self):
        """Input: interleaved chunks and rejected rows. Output: identical original reader sequence."""
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE swarm_a_mean_orbit_elements_v1 (
                    time_us INTEGER PRIMARY KEY,mean_semi_major_axis_m REAL,
                    mean_argument_of_perigee_rad REAL,mean_anomaly_rad REAL,rejection_reason TEXT);
                CREATE TABLE swarm_a_pod_quality (
                    time_us INTEGER PRIMARY KEY,is_usable INTEGER,chunk_id INTEGER);
                INSERT INTO swarm_a_mean_orbit_elements_v1 VALUES
                    (10,6800000,0,1,NULL),(20,6800001,0,2,NULL),
                    (30,6800002,0,3,'rejected'),(40,6800003,0,4,NULL);
                INSERT INTO swarm_a_pod_quality VALUES (10,1,2),(20,1,1),(30,1,1),(40,1,2);
            """)
            self.assertEqual(list(ordered_legacy_rows(db,(10,40))),
                             list(trailing_mean_element_rows(db,10,40)))
