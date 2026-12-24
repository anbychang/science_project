"""Check the one-minute Phase 1 feature contract."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

from phases.phase1.code import prep_orbit_weather_minutes
from phases.phase1.code.prep_orbit_weather_minutes import (
    DENSITY_FIELDS, POD_FIELDS, TABLE, WEATHER_FIELDS, build_minute_features, publish_features,
)
from phases.phase1.code.prep_orbit_mean_10s import MEAN_FIELDS


def create_sources(folder, pod_rows):
    """Input: temporary folder and [(time_us, x_m, usable), ...]. Output: matching mean/raw paths."""
    mean, raw = (Path(folder) / name for name in ("mean.sqlite", "raw.sqlite"))
    fields = ", ".join(f"{field} REAL" for field in POD_FIELDS)
    with closing(sqlite3.connect(mean)) as mean_db, closing(sqlite3.connect(raw)) as raw_db:
        mean_db.execute(f"CREATE TABLE swarm_a_mean_features (time_us INTEGER PRIMARY KEY, {fields})")
        raw_db.execute("""CREATE TABLE swarm_a_states (
            time_us INTEGER PRIMARY KEY, x_m REAL, y_m REAL, z_m REAL,
            vx_m_s REAL, vy_m_s REAL, vz_m_s REAL)""")
        for time_us, x_m, usable in pod_rows:
            payload = dict.fromkeys(POD_FIELDS)
            payload.update(pod_frame="ITRF", x_m=x_m, y_m=2, z_m=3,
                           vx_m_s=4, vy_m_s=5, vz_m_s=6, usable=usable)
            if usable:
                payload.update(dict.fromkeys(MEAN_FIELDS, 0.0))
                payload.update(mean_frame="GCRF", mean_semi_major_axis_m=6_800_000.0, u_rad=0.0)
            fields_sql = ", ".join(("time_us", *POD_FIELDS))
            values = (time_us, *(payload[field] for field in POD_FIELDS))
            mean_db.execute(f"INSERT INTO swarm_a_mean_features ({fields_sql}) VALUES "
                            f"({', '.join('?' for _ in values)})", values)
            raw_db.execute("INSERT INTO swarm_a_states VALUES (?, ?, 2, 3, 4, 5, 6)",
                           (time_us, x_m))
        raw_db.execute("CREATE TABLE geomagnetic (time_us INTEGER PRIMARY KEY, sym_h_nt REAL, ae_nt REAL)")
        raw_db.execute("CREATE TABLE space_weather (time_us INTEGER PRIMARY KEY, " +
                       ", ".join(f"{field} REAL" for field in WEATHER_FIELDS) + ")")
        raw_db.execute("CREATE TABLE swarm_a_density (time_us INTEGER PRIMARY KEY, " +
                       ", ".join(f"{field} REAL" for field in DENSITY_FIELDS) + ")")
        mean_db.commit()
        raw_db.commit()
    return mean, raw


class MinuteFeaturesTest(unittest.TestCase):
    """Input: small mean/raw SQLite files. Output: selected minute rows."""

    def test_cli_uses_paired_delivery(self):
        """Input: 3y command. Output: paired publisher receives the formal paths."""
        with patch("sys.argv", ["prep_orbit_weather_minutes", "3y"]), \
             patch("sys.executable", str(Path(".orekitvenv/Scripts/python.exe").resolve())), \
             patch.object(prep_orbit_weather_minutes, "publish_features", return_value=2) as publish:
            prep_orbit_weather_minutes.main()
        publish.assert_called_once()
        self.assertFalse(publish.call_args.args[-1])

    def test_recompute_ignores_existing_mean_and_cache(self):
        """Input: --recompute with existing files. Output: cache-free mean build before minute build."""
        with patch("sys.argv", ["prep_orbit_weather_minutes", "3y", "--recompute"]), \
             patch("sys.executable", str(Path(".orekitvenv/Scripts/python.exe").resolve())), \
             patch.object(prep_orbit_weather_minutes, "publish_features", return_value=2) as publish:
            prep_orbit_weather_minutes.main()
        self.assertTrue(publish.call_args.args[-1])

    def test_selects_pod_and_aligns_environment_without_source_times(self):
        """Input: two minutes of mixed data. Output: one row per minute with no provenance."""
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "minute.sqlite"
            mean, raw = create_sources(folder, [
                (2_000_000, 2, 0), (15_000_000, 15, 1), (22_000_000, 22, 1),
                (62_000_000, 62, 0), (72_000_000, 72, 0),
            ])
            with closing(sqlite3.connect(raw)) as db:
                db.execute("INSERT INTO geomagnetic VALUES (0, -10, 20)")
                db.execute("INSERT INTO space_weather (time_us, f107_sfu) VALUES (0, 100)")
                db.executemany("INSERT INTO swarm_a_density (time_us, latitude_deg) VALUES (?, ?)",
                               [(0, 1), (30_000_000, 2), (60_000_000, 3)])
                db.commit()
            count = build_minute_features(mean, raw, target, (0, 120_000_000))
            with closing(sqlite3.connect(target)) as db:
                columns = {row[1] for row in db.execute(f"PRAGMA table_info({TABLE})")}
                rows = list(db.execute(f"SELECT minute_time_us, x_m, usable, sym_h_nt, "
                                       f"f107_sfu, latitude_deg FROM {TABLE} ORDER BY minute_time_us"))
            self.assertEqual(count, 2)
            self.assertEqual(len(columns), 51)
            self.assertFalse({"pod_time_us", "weather_time_us", "density_time_us"} & columns)
            self.assertEqual(rows, [(0, 15, 1, -10, 100, 1),
                                    (60_000_000, 62, 0, None, 100, 3)])

    def test_missing_pod_minute_retains_environment_without_filling_orbit(self):
        """Input: POD gap and missing weather slot. Output: continuous clock with separate nulls."""
        with tempfile.TemporaryDirectory() as folder:
            mean, raw = create_sources(folder, [(10_740_000_000, 1, 1), (10_860_000_000, 2, 1)])
            target = Path(folder) / "minute.sqlite"
            with closing(sqlite3.connect(raw)) as db:
                db.execute("INSERT INTO space_weather (time_us, f107_sfu) VALUES (0, 100)")
                db.execute("INSERT INTO swarm_a_density (time_us, rho_l2_kg_m3) VALUES (10800000000, 1e-12)")
                db.execute("INSERT INTO swarm_a_density (time_us, rho_l2_kg_m3) VALUES (10830000000, 2e-12)")
                db.commit()
            self.assertEqual(build_minute_features(mean, raw, target,
                                                 (10_740_000_000, 10_920_000_000)), 3)
            with closing(sqlite3.connect(target)) as db:
                rows = db.execute(f"SELECT minute_time_us, f107_sfu, rho_l2_kg_m3 FROM {TABLE} "
                                  "ORDER BY minute_time_us").fetchall()
                missing = db.execute(f"SELECT x_m, mean_frame, usable FROM {TABLE} "
                                     "WHERE minute_time_us=10800000000").fetchone()
            self.assertEqual(rows, [(10_740_000_000, 100, None),
                                    (10_800_000_000, None, 1e-12),
                                    (10_860_000_000, None, None)])
            self.assertEqual(missing, (None, None, 0))

    def test_stale_mean_cannot_replace_existing_output(self):
        """Input: missing key, shifted key, or changed POD in mean. Output: old output preserved."""
        for change in ("DELETE FROM swarm_a_mean_features WHERE time_us=20000000",
                       "UPDATE swarm_a_mean_features SET time_us=30000000 WHERE time_us=20000000",
                       "UPDATE swarm_a_mean_features SET x_m=999 WHERE time_us=20000000"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as folder:
                mean, raw = create_sources(folder, [(10_000_000, 1, 1), (20_000_000, 2, 1)])
                with closing(sqlite3.connect(mean)) as db:
                    db.execute(change)
                    db.commit()
                target = Path(folder) / "minute.sqlite"
                target.write_bytes(b"previous output")
                raw_before = raw.read_bytes()
                with self.assertRaisesRegex(ValueError, "do not match Phase 0"):
                    build_minute_features(mean, raw, target, (0, 60_000_000))
                self.assertEqual(target.read_bytes(), b"previous output")
                self.assertEqual(raw.read_bytes(), raw_before)
                self.assertFalse(target.with_suffix(".sqlite.building").exists())

    def test_output_cannot_replace_either_input(self):
        """Input: output aliases raw or mean. Output: rejection before either file changes."""
        with tempfile.TemporaryDirectory() as folder:
            mean, raw = create_sources(folder, [(10_000_000, 1, 1)])
            for target in (mean, raw):
                with self.subTest(target=target):
                    before = target.read_bytes()
                    with self.assertRaisesRegex(ValueError, "Output must differ"):
                        build_minute_features(mean, raw, target, (0, 60_000_000))
                    self.assertEqual(target.read_bytes(), before)

    def test_invalid_mean_payload_is_rejected(self):
        """Input: valid POD but broken mean values or labels. Output: no minute publication."""
        changes = ["mean_frame='WRONG'", "mean_semi_major_axis_m=NULL",
                   "mean_semi_major_axis_m=-1", "u_rad=-9", "u_rad=1", "usable=7",
                   "usable=0", "mean_x_m=1e999"]
        for change in changes:
            with self.subTest(change=change), tempfile.TemporaryDirectory() as folder:
                mean, raw = create_sources(folder, [(10_000_000, 1, 1)])
                with closing(sqlite3.connect(mean)) as db:
                    db.execute(f"UPDATE swarm_a_mean_features SET {change}")
                    db.commit()
                target = Path(folder) / "minute.sqlite"
                with self.assertRaisesRegex(ValueError, "Invalid mean features"):
                    build_minute_features(mean, raw, target, (0, 60_000_000))
                self.assertFalse(target.exists())

    def test_pair_build_failure_preserves_both_formal_files(self):
        """Input: minute build failure after mean staging. Output: both published files unchanged."""
        with tempfile.TemporaryDirectory() as folder:
            mean, raw = create_sources(folder, [(10_000_000, 1, 1)])
            minute = Path(folder) / "minute.sqlite"
            minute.write_bytes(b"old minute")
            mean_before = mean.read_bytes()
            with patch.object(prep_orbit_weather_minutes, "build_minute_features",
                              side_effect=RuntimeError("failed minute")):
                with self.assertRaisesRegex(RuntimeError, "failed minute"):
                    publish_features(raw, mean, minute, (0, 60_000_000))
            self.assertEqual(mean.read_bytes(), mean_before)
            self.assertEqual(minute.read_bytes(), b"old minute")
            self.assertFalse(mean.with_name(mean.name+".pending").exists())

    def test_pair_success_publishes_complete_clock(self):
        """Input: one POD in two minutes. Output: both files verified before delivery."""
        with tempfile.TemporaryDirectory() as folder:
            mean, raw = create_sources(folder, [(10_000_000, 1, 1)])
            minute = Path(folder) / "minute.sqlite"
            self.assertEqual(publish_features(raw, mean, minute, (0, 120_000_000)), 2)
            with closing(sqlite3.connect(minute)) as db:
                self.assertEqual(db.execute(f"SELECT minute_time_us,usable FROM {TABLE} "
                                            "ORDER BY minute_time_us").fetchall(), [(0, 1), (60_000_000, 0)])

    def test_mean_integrity_failure_stops_before_payload_queries(self):
        """Input: attached mean failing SQLite integrity. Output: reject before payload reads."""
        output = Mock()
        output.execute.return_value.fetchone.return_value = ("damaged page",)
        with self.assertRaisesRegex(ValueError, "Mean features failed SQLite quick_check"):
            prep_orbit_weather_minutes.validate_mean_source(output, (0, 60_000_000))
        output.execute.assert_called_once_with("PRAGMA mean.quick_check(1)")

    def test_stale_stage_is_not_deleted_automatically(self):
        """Input: existing pending build. Output: stop without deleting another builder's file."""
        with tempfile.TemporaryDirectory() as folder:
            mean, raw = create_sources(folder, [(10_000_000, 1, 1)])
            stage = mean.with_name(mean.name+".pending")
            stage.write_bytes(b"pending work")
            with self.assertRaisesRegex(FileExistsError, "Confirm no builder"):
                publish_features(raw, mean, Path(folder)/"minute.sqlite", (0, 60_000_000))
            self.assertEqual(stage.read_bytes(), b"pending work")

    def test_second_publication_failure_requires_offline_revalidation(self):
        """Input: failure replacing the second formal file. Output: explicit stop-reading error."""
        with tempfile.TemporaryDirectory() as folder:
            mean, raw = create_sources(folder, [(10_000_000, 1, 1)])
            minute = Path(folder)/"minute.sqlite"
            minute.write_bytes(b"old minute")
            original_replace = prep_orbit_weather_minutes.replace

            def fail_final_minute(source, target):
                """Input: replacement paths. Output: simulated final publication failure."""
                if target == minute:
                    raise OSError("publication interrupted")
                return original_replace(source, target)

            with patch.object(prep_orbit_weather_minutes, "replace", side_effect=fail_final_minute):
                with self.assertRaisesRegex(RuntimeError, "Stop reading both"):
                    publish_features(raw, mean, minute, (0, 60_000_000))
            self.assertEqual(minute.read_bytes(), b"old minute")


if __name__ == "__main__":
    unittest.main()
