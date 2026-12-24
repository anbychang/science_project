"""Check the ten-second Phase 1 source-to-output contract."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from phases.phase1.code.prep_orbit_mean_10s import (
    MEAN_FIELDS, TABLE, build_mean_features, cached_elements, calculate_batch,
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
                count = build_mean_features(raw, target, (0, 30_000_000))
            with closing(sqlite3.connect(target)) as connection:
                columns = {row[1] for row in connection.execute(f"PRAGMA table_info({TABLE})")}
                rows = list(connection.execute(
                    f"SELECT time_us, pod_frame, x_m, y_m, z_m, vx_m_s, vy_m_s, vz_m_s, "
                    f"mean_frame, mean_semi_major_axis_m, u_rad, usable FROM {TABLE} ORDER BY time_us"
                ))
            self.assertEqual(count, 2)
            self.assertNotIn("chunk_id", columns)
            self.assertNotIn("algorithm_version", columns)
            self.assertEqual(rows, [(10_000_000, "ITRF", 1, 2, 3, 4, 5, 6,
                                     "GCRF", 6_800_000.0, 0.30000000000000004, 1),
                                    (20_000_000, "ITRF", 1, 2, 3, 4, 5, 6,
                                     "GCRF", 6_800_001.0, 0.30000000000000004, 1)])

    def test_matching_cache_skips_conversion(self):
        """Input: one cache row with identical POD state. Output: copied mean values."""
        raw = (10_000_000, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
        mean = dict.fromkeys(MEAN_FIELDS, 0.0)
        mean.update(mean_semi_major_axis_m=6_800_000.0,
                    mean_argument_of_perigee_rad=0.1, mean_anomaly_rad=0.2)
        row = (*raw, *raw[1:], *(mean[field] for field in MEAN_FIELDS))
        with patch("phases.phase1.code.prep_orbit_mean_10s.itrf_states_to_gcrf") as convert:
            result = calculate_batch([row])
        convert.assert_not_called()
        self.assertEqual(result[0][7], "GCRF")
        self.assertEqual(result[0][8], 6_800_000.0)
        self.assertEqual(result[0][-1], 1)

    def test_changed_pod_state_recalculates_mean(self):
        """Input: cached mean with changed POD position. Output: fresh mean value."""
        raw = (10_000_000, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
        old = dict.fromkeys(MEAN_FIELDS, 0.0)
        old.update(mean_semi_major_axis_m=6_800_000.0,
                   mean_argument_of_perigee_rad=0.1, mean_anomaly_rad=0.2)
        fresh = {**old, "mean_semi_major_axis_m": 6_900_000.0}
        row = (*raw, 9.0, *raw[2:], *(old[field] for field in MEAN_FIELDS))
        with patch("phases.phase1.code.prep_orbit_mean_10s.itrf_states_to_gcrf",
                   side_effect=lambda states: states), patch(
            "phases.phase1.code.prep_orbit_mean_10s.calculate_mean_orbital_elements",
            return_value=fresh,
        ) as calculate:
            result = calculate_batch([row])
        calculate.assert_called_once()
        self.assertEqual(result[0][8], 6_900_000.0)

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

    def test_output_cannot_replace_raw_or_cache(self):
        """Input: output aliases an input file. Output: rejection without changing its bytes."""
        with tempfile.TemporaryDirectory() as folder:
            raw, cache = (Path(folder) / name for name in ("raw.sqlite", "cache.sqlite"))
            raw.write_bytes(b"raw data")
            cache.write_bytes(b"cached data")
            for target in (raw, cache):
                with self.subTest(target=target):
                    before = target.read_bytes()
                    with self.assertRaisesRegex(ValueError, "Output must differ"):
                        build_mean_features(raw, target, (0, 60_000_000), cache)
                    self.assertEqual(target.read_bytes(), before)

    def test_wrong_cache_method_recalculates_from_raw(self):
        """Input: cache with a different method. Output: newly calculated mean, no cache table read."""
        with tempfile.TemporaryDirectory() as folder:
            raw, cache, target = (Path(folder) / name for name in
                                  ("raw.sqlite", "cache.sqlite", "mean.sqlite"))
            with closing(sqlite3.connect(raw)) as db:
                db.execute("""CREATE TABLE swarm_a_states (
                    time_us INTEGER PRIMARY KEY, x_m REAL, y_m REAL, z_m REAL,
                    vx_m_s REAL, vy_m_s REAL, vz_m_s REAL)""")
                db.execute("INSERT INTO swarm_a_states VALUES (10000000, 1, 2, 3, 4, 5, 6)")
                db.commit()
            with closing(sqlite3.connect(cache)) as db:
                db.execute("CREATE TABLE metadata (name TEXT, value TEXT)")
                db.execute("INSERT INTO metadata VALUES ('mean_orbit_elements_algorithm', 'other')")
                db.commit()
            elements = dict.fromkeys(MEAN_FIELDS, 0.0)
            elements["mean_semi_major_axis_m"] = 6_800_000.0
            with patch("phases.phase1.code.prep_orbit_mean_10s.itrf_states_to_gcrf",
                       side_effect=lambda states: states), patch(
                "phases.phase1.code.prep_orbit_mean_10s.calculate_mean_orbital_elements",
                return_value=elements,
            ) as calculate:
                self.assertEqual(build_mean_features(raw, target, (0, 60_000_000), cache), 1)
            calculate.assert_called_once()

    def test_failed_build_preserves_published_output_and_raw(self):
        """Input: interrupted mean calculation. Output: old target/raw intact, temporary removed."""
        with tempfile.TemporaryDirectory() as folder:
            raw, target = (Path(folder) / name for name in ("raw.sqlite", "mean.sqlite"))
            with closing(sqlite3.connect(raw)) as db:
                db.execute("""CREATE TABLE swarm_a_states (
                    time_us INTEGER PRIMARY KEY, x_m REAL, y_m REAL, z_m REAL,
                    vx_m_s REAL, vy_m_s REAL, vz_m_s REAL)""")
                db.execute("INSERT INTO swarm_a_states VALUES (10000000, 1, 2, 3, 4, 5, 6)")
                db.commit()
            raw_before = raw.read_bytes()
            target.write_bytes(b"previous output")
            with patch("phases.phase1.code.prep_orbit_mean_10s.calculate_batch",
                       side_effect=RuntimeError("interrupted")):
                with self.assertRaisesRegex(RuntimeError, "interrupted"):
                    build_mean_features(raw, target, (0, 60_000_000))
            self.assertEqual(raw.read_bytes(), raw_before)
            self.assertEqual(target.read_bytes(), b"previous output")
            self.assertFalse(target.with_suffix(".sqlite.building").exists())

    def test_invalid_cached_values_are_not_usable(self):
        """Input: matching POD with nonpositive, missing or nonnumeric cached mean. Output: no reuse."""
        raw = (10_000_000, 1., 2., 3., 4., 5., 6.)
        for value in (-1., 0., None, float("inf"), float("nan"), "bad number"):
            with self.subTest(value=value):
                mean = [0.] * len(MEAN_FIELDS)
                mean[0] = value
                self.assertIsNone(cached_elements((*raw, *raw[1:], *mean)))

    def test_cache_missing_schema_stops_and_preserves_target(self):
        """Input: existing cache with no metadata. Output: clear error, no formal replacement."""
        with tempfile.TemporaryDirectory() as folder:
            raw, cache, target = (Path(folder) / name for name in ("raw.sqlite", "cache.sqlite", "mean.sqlite"))
            with closing(sqlite3.connect(raw)) as db:
                db.execute("CREATE TABLE placeholder (value INTEGER)")
            with closing(sqlite3.connect(cache)) as db:
                db.execute("CREATE TABLE placeholder (value INTEGER)")
            target.write_bytes(b"old mean")
            with self.assertRaisesRegex(ValueError, "cache/schema"):
                build_mean_features(raw, target, (0, 60_000_000), cache)
            self.assertEqual(target.read_bytes(), b"old mean")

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
