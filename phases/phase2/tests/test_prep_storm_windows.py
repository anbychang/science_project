"""Check direct Phase 1 handoff and the three-year analysis boundaries."""

import math
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from phases.phase2.code.calc_storm_window import storm_window
from phases.phase2.code.prep_storm_windows import (
    MINUTE_US, START_US, build_storm_windows, create_tables,
)


def minute_rows():
    """Input: none. Output: synthetic minutes covering many complete orbits."""
    return [{"minute_time_us": index*60_000_000, "usable": 1, "u_rad": (index*.5)%math.tau}
            for index in range(1500)]


class DirectAnalysisTests(unittest.TestCase):
    def test_window_uses_first_minute_at_each_phase_threshold(self):
        """Input: wrapped minute phase. Output: inclusive lower and exclusive upper minute."""
        minute = 60_000_000
        start, stop = storm_window(minute_rows(), 400*minute)
        self.assertEqual((start, stop), (11*minute, 1180*minute))

    def test_gap_unusable_or_reverse_phase_cannot_be_bridged(self):
        """Input: broken minute sequence at the event. Output: no complete window."""
        t0 = 401*60_000_000
        for mode in ["missing", "unusable", "reverse"]:
            rows = minute_rows()
            if mode == "missing":
                del rows[401]
            elif mode == "unusable":
                rows[401]["usable"] = 0
            else:
                rows[401]["u_rad"] = rows[400]["u_rad"] - .1
            with self.subTest(mode=mode):
                self.assertIsNone(storm_window(rows, t0))

    def test_only_window_table_and_metadata_are_written(self):
        with closing(sqlite3.connect(":memory:")) as db:
            create_tables(db)
            self.assertEqual(
                {name for name, in db.execute("SELECT name FROM sqlite_master WHERE type='table'")},
                {"storm_window", "analysis_metadata"},
            )
            self.assertEqual(
                [row[1] for row in db.execute("PRAGMA table_info(storm_window)")],
                ["storm_id", "start_time_us", "end_time_us"],
            )
            end = START_US + MINUTE_US
            db.execute("INSERT INTO storm_window VALUES ('S',?,?)", (START_US, end))
            for start, stop in [(START_US + 1, end), (end, end), (START_US - MINUTE_US, end)]:
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("INSERT INTO storm_window VALUES ('bad',?,?)", (start, stop))

    def test_output_cannot_replace_its_source(self):
        """Input: output path equal to the Phase 1 path. Output: rejection before any write."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'minutes.sqlite'; path.write_bytes(b'source')
            with self.assertRaisesRegex(ValueError, "replace its source"):
                build_storm_windows(path, path)
            self.assertEqual(path.read_bytes(), b'source')


if __name__=='__main__':
    unittest.main()
