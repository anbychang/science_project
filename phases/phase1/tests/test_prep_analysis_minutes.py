"""Check one-minute model pairing and source protection."""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from unittest.mock import patch

from phases.phase1.code import prep_analysis_minutes as prep


def samples():
    """Input: none. Output: two native samples sharing one centered minute."""
    label = prep.START_US+60_000_000
    return [{"time_us":label-30_000_000+i*30_000_000,"latitude_deg":20.0,
             "longitude_deg":30.0,"altitude_m":450_000.0,"rho_l2_kg_m3":value}
            for i,value in enumerate([4e-12,8e-12])]


class EnvironmentTests(unittest.TestCase):
    def test_main_prepares_and_removes_the_temporary_orbit_weather_table(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "minutes.sqlite"
            cache = Path(folder) / "environment.sqlite"
            with patch("sys.argv", ["prep", "--output", str(output), "--environment", str(cache)]), \
                 patch.object(prep, "build_minute_features") as build_base, \
                 patch.object(prep, "build_environment") as build_env, \
                 patch.object(prep, "build_features") as publish:
                prep.main()
            base = build_base.call_args.args[2]
            build_base.assert_called_once_with(prep.MEAN, prep.RAW, base, prep.BOUNDS)
            build_env.assert_not_called()
            publish.assert_called_once_with(output, base, cache)
            self.assertFalse(base.parent.exists())

    def test_scope_text_comes_from_bounds(self):
        """Input: three-year and one-day bounds. Output: matching UTC scope text."""
        self.assertEqual(prep.scope_text(prep.BOUNDS), "[2023-07-01,2026-07-01)")
        self.assertEqual(prep.scope_text((prep.START_US, prep.START_US+prep.DAY_US)), "[2023-07-01,2023-07-02)")

    def test_pair_before_averaging(self):
        """Input: two observed/model pairs. Output: paired means, including the half-minute boundary."""
        with patch.object(prep,"sample_drivers",return_value={}), patch.object(
                prep,"calculate_msis_density",return_value=[1e-12,3e-12]):
            total = prep.paired_day(samples(),{})[prep.START_US+60_000_000]
        self.assertEqual(total,[2,2,12e-12,4e-12])

    def test_missing_weather_does_not_enter_paired_mean(self):
        """Input: one sample without weather. Output: count both observations but pair only one."""
        with patch.object(prep,"sample_drivers",side_effect=[None,{}]), patch.object(
                prep,"calculate_msis_density",return_value=[3e-12]):
            total = prep.paired_day(samples(),{})[prep.START_US+60_000_000]
        self.assertEqual(total,[2,1,8e-12,3e-12])

    def test_missing_model_and_invalid_sample(self):
        """Input: missing model or invalid native density. Output: no invented model or density."""
        with patch.object(prep,"sample_drivers",return_value={}), patch.object(
                prep,"calculate_msis_density",return_value=[None,None]):
            self.assertEqual(prep.paired_day(samples(),{})[prep.START_US+60_000_000],[2,0,0,0])
        for field,value in [("rho_l2_kg_m3",-1),("longitude_deg",500.0),("latitude_deg",95.0)]:
            rows=samples()
            rows[0][field]=value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError,"native"):
                prep.paired_day(rows,{})

    def test_clock_and_output_over_source(self):
        """Input: incomplete minute table, or an output path that is a source. Output: stop, source kept."""
        with sqlite3.connect(':memory:') as db:
            prep.create_tables(db)
            with self.assertRaisesRegex(ValueError,"clock"):
                prep.verify_environment(db)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'saved.sqlite'
            path.write_bytes(b'preserved')
            with self.assertRaisesRegex(ValueError,"replace its source"):
                prep.build_environment(path,raw=path,drivers=path)
            self.assertEqual(path.read_bytes(),b'preserved')

    def test_midnight_pairs_are_merged(self):
        """Input: two samples on opposite UTC days. Output: one paired minute containing both."""
        label=prep.START_US+prep.DAY_US
        with sqlite3.connect(':memory:') as db:
            db.row_factory=sqlite3.Row
            prep.create_tables(db)
            db.execute("ATTACH DATABASE ':memory:' AS raw")
            db.execute("CREATE TABLE raw.swarm_a_density (time_us INTEGER,latitude_deg REAL,"
                       "longitude_deg REAL,altitude_m REAL,rho_l2_kg_m3 REAL)")
            db.executemany("INSERT INTO raw.swarm_a_density VALUES (?,20,30,450000,?)",
                           [(label-30_000_000,4e-12),(label,8e-12)])
            db.execute("INSERT INTO minute_environment (minute_time_us,sme_station_count) VALUES (?,0)",(label,))
            with patch.object(prep,"sample_drivers",return_value={}), patch.object(
                    prep,"calculate_msis_density",side_effect=lambda rows,drivers:[2e-12]*len(rows)):
                prep.insert_density(db,{},(prep.START_US,prep.START_US+2*prep.DAY_US))
            row=db.execute("SELECT rho_l2_kg_m3,rho_msis_kg_m3,l2_sample_count,paired_sample_count "
                           "FROM minute_environment").fetchone()
            self.assertEqual(tuple(row),(6e-12,2e-12,2,2))

    def test_ap_columns_are_the_msis_inputs(self):
        """Input: three days of ap slots. Output: each minute stores the ap values MSIS uses, and no partial history."""
        from datetime import datetime, timedelta, timezone
        from phases.phase0.code.calculation.density.calc_msis_density import ap_drivers
        start = datetime.fromtimestamp(prep.START_US / 1_000_000, timezone.utc)
        slots = {start - timedelta(hours=3 * k): float(k) for k in range(1, 25)}
        slots[start] = 99.0
        minutes = [prep.START_US - prep.MINUTE_US, prep.START_US, prep.START_US + 179 * prep.MINUTE_US]
        with closing(sqlite3.connect(':memory:')) as db:
            prep.create_tables(db)
            db.executemany("INSERT INTO minute_environment (minute_time_us,sme_station_count) VALUES (?,0)",
                           [(m,) for m in minutes])
            prep.insert_ap(db, slots)
            rows = db.execute("SELECT minute_time_us," + ",".join(prep.AP_FIELDS) +
                              " FROM minute_environment ORDER BY 1").fetchall()
        for time_us, *ap in rows:
            expected = ap_drivers(datetime.fromtimestamp(time_us / 1_000_000, timezone.utc), slots)
            self.assertEqual(ap, expected["ap_values"] if expected else [None] * 7)
        self.assertEqual(rows[1][2], 1.0)  # ap_now at the slot start is the slot that just ended.

    def test_environment_reads_phase0_driver_sqlite(self):
        """Input: attached driver tables. Output: SME clock rows and MSIS weather maps."""
        from datetime import date, datetime, timezone
        from phases.phase0.code.data.database.prep_raw_database_schema import create_driver_tables
        with tempfile.TemporaryDirectory() as folder:
            drivers = Path(folder) / "drivers.sqlite"
            with closing(sqlite3.connect(drivers)) as source, source:
                create_driver_tables(source)
                source.executemany("INSERT INTO supermag_sme VALUES (?,?,?)",
                                   [(prep.START_US - prep.MINUTE_US, 1.0, 5), (prep.START_US, 2.0, 7),
                                    (prep.START_US + prep.MINUTE_US, None, 0)])
                source.execute("INSERT INTO gfz_ap VALUES (?,?)", (prep.START_US, 7.0))
                source.executemany("INSERT INTO solar_daily VALUES (?,?,?,'OBS')",
                                   [(prep.START_US - prep.DAY_US, 120.0, 130.0),
                                    (prep.START_US, 125.0, 131.0)])
                source.executemany("INSERT INTO driver_metadata VALUES (?,?)",
                                   [("method_version", prep.DRIVER_METHOD),
                                    ("start_time_us", str(prep.START_US)),
                                    ("stop_time_us", str(prep.STOP_US))])
            with closing(sqlite3.connect(':memory:')) as db:
                prep.create_tables(db)
                db.execute("ATTACH DATABASE ? AS drivers", (str(drivers),))
                prep.check_drivers(db)
                prep.insert_sme(db)
                weather = prep.load_weather(db)
                rows = db.execute("SELECT minute_time_us,sme_nt,sme_station_count FROM minute_environment ORDER BY 1").fetchall()
        self.assertEqual(rows, [(prep.START_US, 2.0, 7), (prep.START_US + prep.MINUTE_US, None, 0)])
        start = datetime.fromtimestamp(prep.START_US / 1_000_000, timezone.utc)
        self.assertEqual(weather["ap_slots"], {start: 7.0})
        self.assertEqual(weather["daily_solar"][date(2023, 7, 1)],
                         {"f107_day_utc": "2023-06-30", "f107_sfu": 120.0, "f107a_sfu": 131.0})

    def test_unified_density_is_single_valued_without_fallback(self):
        """Input: orbit/weather and paired minutes. Output: paired value only, no obsolete fields."""
        from phases.phase1.code.prep_orbit_weather_minutes import TABLE, create_table
        with tempfile.TemporaryDirectory() as folder:
            base,env,out=[Path(folder)/name for name in ['base.sqlite','env.sqlite','out.sqlite']]
            with closing(sqlite3.connect(base)) as db, db:
                create_table(db)
                db.executemany(f"INSERT INTO {TABLE} (minute_time_us,usable) VALUES (?,0)",
                               [(prep.START_US,),(prep.START_US+prep.MINUTE_US,)])
            with closing(sqlite3.connect(env)) as db, db:
                prep.create_tables(db)
                db.executemany("INSERT INTO minute_environment (minute_time_us,sme_nt,sme_station_count,rho_l2_kg_m3,"
                               "rho_msis_kg_m3,l2_sample_count,paired_sample_count) VALUES (?,?,?,?,?,?,?)",
                               [(prep.START_US,10,80,4e-12,2e-12,2,2),
                                (prep.START_US+prep.MINUTE_US,20,75,None,None,1,0)])
                db.execute("INSERT INTO environment_metadata VALUES ('method_version',?)",(prep.METHOD,))
            result=prep.build_features(out,base,env,(prep.START_US,prep.START_US+2*prep.MINUTE_US))
            self.assertEqual(result['columns'],52)
            with closing(sqlite3.connect(out)) as db:
                fields={r[1] for r in db.execute('PRAGMA table_info(swarm_a_minute_features)')}
                self.assertFalse(fields & {'latitude_deg','longitude_deg','altitude_m','rho_l2_orbitmean_kg_m3'})
                self.assertEqual(db.execute('SELECT rho_l2_kg_m3 FROM swarm_a_minute_features ORDER BY minute_time_us').fetchall(),
                                 [(4e-12,),(None,)])


if __name__=='__main__':
    unittest.main()
