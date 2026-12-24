"""Check the ten-second Phase 1 source-to-output contract."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from phases.phase1.code.prep_orbit_mean_10s import (
    MEAN_FIELDS, TABLE, build_mean_features, calculate_batch,
)


class MeanFeaturesTest(unittest.TestCase):
    """Input: Phase 0 POD rows. Output: original keys and newly calculated mean values."""

    def test_build_keeps_each_original_pod_time(self):
        """Input: two ten-second POD rows. Output: two keyed mean-feature rows."""
        with tempfile.TemporaryDirectory() as folder:
            raw = Path(folder) / "raw.sqlite"
            target = Path(folder) / "mean.sqlite"
            with closing(sqlite3.connect(raw)) as connection:
                connection.execute("""CREATE TABLE swarm_a_states (
                    time_us INTEGER PRIMARY KEY, x_m REAL, y_m REAL, z_m REAL,
                    vx_m_s REAL, vy_m_s REAL, vz_m_s REAL)""")
                connection.executemany("INSERT INTO swarm_a_states VALUES (?, 1, 2, 3, 4, 5, 6)",
                                       [(10_000_000,), (20_000_000,)])
                connection.commit()
            first = dict.fromkeys(MEAN_FIELDS, 0.0)
            first.update(mean_semi_major_axis_m=6_800_000.0,
                         mean_argument_of_perigee_rad=0.1, mean_anomaly_rad=0.2)
            second = {**first, "mean_semi_major_axis_m": 6_800_001.0}
            with patch("phases.phase1.code.prep_orbit_mean_10s.itrf_states_to_gcrf",
                       side_effect=lambda states: states), patch(
                "phases.phase1.code.prep_orbit_mean_10s.calculate_mean_orbital_elements",
                side_effect=[first, second],
            ):
                counts = build_mean_features(raw, target, (0, 30_000_000))
            with closing(sqlite3.connect(target)) as connection:
                columns = {row[1] for row in connection.execute(f"PRAGMA table_info({TABLE})")}
                rows = list(connection.execute(
                    f"SELECT time_us, pod_frame, x_m, y_m, z_m, vx_m_s, vy_m_s, vz_m_s, "
                    f"mean_frame, mean_semi_major_axis_m, u_rad, usable FROM {TABLE} ORDER BY time_us"
                ))
            self.assertEqual(counts, {"mean_rows": 2, "unusable_rows": 0})
            self.assertNotIn("chunk_id", columns)
            self.assertNotIn("algorithm_version", columns)
            self.assertEqual(rows, [(10_000_000, "ITRF", 1, 2, 3, 4, 5, 6,
                                     "GCRF", 6_800_000.0, 0.30000000000000004, 1),
                                    (20_000_000, "ITRF", 1, 2, 3, 4, 5, 6,
                                     "GCRF", 6_800_001.0, 0.30000000000000004, 1)])

    def test_failed_conversion_keeps_pod_and_continues(self):
        """Input: failed then valid POD conversion. Output: retained bad row and later usable row."""
        rows = [(10_000_000, 1, 2, 3, 4, 5, 6), (20_000_000, 7, 8, 9, 10, 11, 12)]
        elements = dict.fromkeys(MEAN_FIELDS, 0.0)
        elements.update(mean_semi_major_axis_m=6_800_000,
                        mean_argument_of_perigee_rad=6.0, mean_anomaly_rad=1.0)
        with patch("phases.phase1.code.prep_orbit_mean_10s.itrf_states_to_gcrf",
                   side_effect=lambda states: states), patch(
            "phases.phase1.code.prep_orbit_mean_10s.calculate_mean_orbital_elements",
            side_effect=[ValueError("no convergence"), elements],
        ):
            result = calculate_batch(rows)
        self.assertEqual(result[0][:7], rows[0])
        self.assertTrue(all(value is None for value in result[0][7:-1]))
        self.assertEqual(result[0][-1], 0)
        self.assertEqual(result[1][:7], rows[1])
        self.assertAlmostEqual(result[1][-2], 7.0 - 2 * 3.141592653589793)
        self.assertEqual(result[1][-1], 1)

    def test_failed_build_leaves_no_output(self):
        """Input: interrupted mean calculation. Output: raw intact, no target or temporary file."""
        with tempfile.TemporaryDirectory() as folder:
            raw, target = (Path(folder) / name for name in ("raw.sqlite", "mean.sqlite"))
            with closing(sqlite3.connect(raw)) as db:
                db.execute("""CREATE TABLE swarm_a_states (
                    time_us INTEGER PRIMARY KEY, x_m REAL, y_m REAL, z_m REAL,
                    vx_m_s REAL, vy_m_s REAL, vz_m_s REAL)""")
                db.execute("INSERT INTO swarm_a_states VALUES (10000000, 1, 2, 3, 4, 5, 6)")
                db.commit()
            raw_before = raw.read_bytes()
            with patch("phases.phase1.code.prep_orbit_mean_10s.calculate_batch",
                       side_effect=RuntimeError("interrupted")):
                with self.assertRaisesRegex(RuntimeError, "interrupted"):
                    build_mean_features(raw, target, (0, 60_000_000))
            self.assertEqual(raw.read_bytes(), raw_before)
            self.assertFalse(target.exists())
            self.assertFalse(target.with_suffix(".sqlite.building").exists())

    def test_build_refuses_existing_output_and_counts_failures(self):
        """Input: existing target, then one failed conversion. Output: FileExistsError, then failure count."""
        with tempfile.TemporaryDirectory() as folder:
            raw, target = (Path(folder) / name for name in ("raw.sqlite", "mean.sqlite"))
            with closing(sqlite3.connect(raw)) as db:
                db.execute("""CREATE TABLE swarm_a_states (
                    time_us INTEGER PRIMARY KEY, x_m REAL, y_m REAL, z_m REAL,
                    vx_m_s REAL, vy_m_s REAL, vz_m_s REAL)""")
                db.execute("INSERT INTO swarm_a_states VALUES (10000000, 1, 2, 3, 4, 5, 6)")
                db.commit()
            target.write_bytes(b"old mean")
            with self.assertRaises(FileExistsError):
                build_mean_features(raw, target, (0, 60_000_000))
            self.assertEqual(target.read_bytes(), b"old mean")
            target.unlink()
            with patch("phases.phase1.code.prep_orbit_mean_10s.itrf_states_to_gcrf",
                       side_effect=lambda states: states), patch(
                "phases.phase1.code.prep_orbit_mean_10s.calculate_mean_orbital_elements",
                side_effect=ValueError("no convergence"),
            ):
                counts = build_mean_features(raw, target, (0, 60_000_000))
            self.assertEqual(counts, {"mean_rows": 1, "unusable_rows": 1})

    def test_mean_command_refuses_existing_output(self):
        """Input: existing output path. Output: FileExistsError and unchanged file."""
        from phases.phase1.code.prep_orbit_mean_10s import main
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "mean.sqlite"
            target.write_bytes(b"old mean")
            with patch("sys.argv", ["prep", "--output", str(target)]), self.assertRaises(FileExistsError):
                main()
            self.assertEqual(target.read_bytes(), b"old mean")


if __name__ == "__main__":
    unittest.main()
