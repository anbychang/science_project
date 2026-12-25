"""Check raw SME minutes and missing values."""

import csv
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

from phases.phase0.code.data.geomagnetic.load_supermag_sme import sme_rows


class GeomagMinuteTest(unittest.TestCase):
    """Input: small raw CSV fixtures. Output: validated one-minute records."""

    def test_sme_fill_becomes_null_without_changing_other_minutes(self):
        """Input: complete SME day with one fill. Output: one missing minute."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "SME_20230701.csv"
            first_second = int(datetime(2023, 7, 1, tzinfo=timezone.utc).timestamp())
            with path.open("w", newline="", encoding="utf-8") as output:
                writer = csv.writer(output)
                writer.writerow(("tval", "SME", "SMEnum"))
                for minute in range(1440):
                    writer.writerow((first_second + 60 * minute,
                                     999999 if minute == 1 else 12.5,
                                     0 if minute == 1 else 23))
            rows = list(sme_rows(path, date(2023, 7, 1)))
        self.assertEqual(rows[1], (1688169660000000, None, 0))
        self.assertEqual(rows[0], (1688169600000000, 12.5, 23))

    def test_sme_rejects_incomplete_day(self):
        """Input: one-minute SME file. Output: explicit incomplete-day error."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "SME_20230701.csv"
            path.write_text("tval,SME,SMEnum\n1688169600,10,20\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                list(sme_rows(path, date(2023, 7, 1)))
