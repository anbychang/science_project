"""Check the one-minute Phase 1 feature contract."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock

from phases.phase1.code import prep_orbit_weather_minutes
from phases.phase1.code.prep_orbit_weather_minutes import (
    POD_FIELDS, TABLE, WEATHER_FIELDS, build_minute_features,
)
from phases.phase1.code.prep_orbit_mean_10s import MEAN_FIELDS

DENSITY_FIELDS = ("latitude_deg", "longitude_deg", "altitude_m", "rho_l2_kg_m3", "rho_l2_orbitmean_kg_m3")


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
                                       f"f107_sfu FROM {TABLE} ORDER BY minute_time_us"))
            self.assertEqual(count, 2)
            self.assertEqual(len(columns), 40)
            self.assertEqual([name for name in WEATHER_FIELDS if name.startswith("ap_")], ["ap_now"])
            self.assertFalse({"pod_time_us", "weather_time_us", "latitude_deg", "rho_l2_kg_m3"} & columns)
            self.assertEqual(rows, [(0, 15, 1, -10, 100),
                                    (60_000_000, 62, 0, None, 100)])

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
                rows = db.execute(f"SELECT minute_time_us, f107_sfu FROM {TABLE} "
                                  "ORDER BY minute_time_us").fetchall()
                missing = db.execute(f"SELECT x_m, mean_frame, usable FROM {TABLE} "
                                     "WHERE minute_time_us=10800000000").fetchone()
            self.assertEqual(rows, [(10_740_000_000, 100),
                                    (10_800_000_000, None),
                                    (10_860_000_000, None)])
            self.assertEqual(missing, (None, None, 0))

    def test_stale_mean_is_rejected(self):
        """Input: missing key, shifted key, or changed POD in mean. Output: no output, raw unchanged."""
        for change in ("DELETE FROM swarm_a_mean_features WHERE time_us=20000000",
                       "UPDATE swarm_a_mean_features SET time_us=30000000 WHERE time_us=20000000",
                       "UPDATE swarm_a_mean_features SET x_m=999 WHERE time_us=20000000"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as folder:
                mean, raw = create_sources(folder, [(10_000_000, 1, 1), (20_000_000, 2, 1)])
                with closing(sqlite3.connect(mean)) as db:
                    db.execute(change)
                    db.commit()
                target = Path(folder) / "minute.sqlite"
                raw_before = raw.read_bytes()
                with self.assertRaisesRegex(ValueError, "do not match Phase 0"):
                    build_minute_features(mean, raw, target, (0, 60_000_000))
                self.assertFalse(target.exists())
                self.assertEqual(raw.read_bytes(), raw_before)
                self.assertFalse(list(Path(folder).glob("*.building")))

    def test_existing_output_is_refused(self):
        """Input: output is a source file, raw or mean. Output: rejection, file unchanged."""
        with tempfile.TemporaryDirectory() as folder:
            mean, raw = create_sources(folder, [(10_000_000, 1, 1)])
            for target in (mean, raw):
                with self.subTest(target=target):
                    before = target.read_bytes()
                    with self.assertRaisesRegex(ValueError, "replace its source"):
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

    def test_mean_integrity_failure_stops_before_payload_queries(self):
        """Input: attached mean failing SQLite integrity. Output: reject before payload reads."""
        output = Mock()
        output.execute.return_value.fetchone.return_value = ("damaged page",)
        with self.assertRaisesRegex(ValueError, "Mean features failed SQLite quick_check"):
            prep_orbit_weather_minutes.validate_mean_source(output, (0, 60_000_000))
        output.execute.assert_called_once_with("PRAGMA mean.quick_check(1)")


if __name__ == "__main__":
    unittest.main()
