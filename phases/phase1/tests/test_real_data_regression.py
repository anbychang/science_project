"""Rebuild whole days from the local SQLite files and compare them with the formal minute table.

Run with PHASE1_REAL_DATA=1. Each day reads the raw, driver and mean SQLite (about 4 GB in all)."""

import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from phases.phase1.code import prep_analysis_minutes as prep

DAYS_US = {
    "2023-07-01": 1688169600000000,
    "2024-05-10": 1715299200000000,
    "2025-01-01": 1735689600000000,
    "2026-06-30": 1782777600000000,
}
SOURCES = (prep.RAW, prep.DRIVERS, prep.MEAN, prep.OUTPUT)


@unittest.skipUnless(os.environ.get("PHASE1_REAL_DATA") == "1" and all(p.is_file() for p in SOURCES),
                     "set PHASE1_REAL_DATA=1 and keep the local SQLite files")
class RealDataRegressionTest(unittest.TestCase):
    """Input: one rebuilt UTC day at a time. Output: all 52 columns equal to the v2 minute table."""

    def test_rebuilt_days_match_formal_minutes(self):
        """Input: four days, including the first and last. Output: no differing rows.
        A day's first minute also takes samples from 30 s before the day, so its density is skipped."""
        fields = prep.UNIFIED_FIELDS
        paired = set(prep.PAIRED_FIELDS) - {"sme_nt", "sme_station_count"}
        for name, start in DAYS_US.items():
            bounds = (start, start + prep.DAY_US)
            with self.subTest(day=name), tempfile.TemporaryDirectory() as folder:
                base, environment, output = (Path(folder) / f for f in ("base.sqlite", "env.sqlite", "out.sqlite"))
                prep.build_minute_features(prep.MEAN, prep.RAW, base, bounds)
                prep.build_environment(environment, bounds=bounds)
                prep.build_features(output, base, environment, bounds)
                with closing(sqlite3.connect(":memory:", uri=True)) as db:
                    for alias, path in (("new", output), ("formal", prep.OUTPUT)):
                        db.execute(f"ATTACH DATABASE ? AS {alias}", (path.resolve().as_uri() + "?mode=ro",))
                    checks = (  # (columns, first minute, stop)
                        (fields, start + prep.MINUTE_US, bounds[1]),
                        ([f for f in fields if f not in paired], start, start + prep.MINUTE_US),
                    )
                    for columns, first, stop in checks:
                        new, formal = (f"SELECT {', '.join(columns)} FROM {alias}.swarm_a_minute_features "
                                       f"WHERE minute_time_us>={first} AND minute_time_us<{stop}"
                                       for alias in ("new", "formal"))
                        for left, right in ((new, formal), (formal, new)):
                            self.assertIsNone(db.execute(f"{left} EXCEPT {right} LIMIT 1").fetchone())
                    count = db.execute("SELECT count(*) FROM new.swarm_a_minute_features").fetchone()[0]
                    self.assertEqual(count, 1440)


if __name__ == "__main__":
    unittest.main()
