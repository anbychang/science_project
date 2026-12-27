"""Checks for the CDPP-AMDA SME reader."""

import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from phases.phase0.code.data.geomagnetic.load_cdpp_sme import sme_rows

DAY = date(2026, 5, 7)


def day_lines(values):
    """Input: 1440 value strings. Output: CDPP CSV text."""
    start = datetime(2026, 5, 7, tzinfo=timezone.utc)
    return "\n".join(f"{(start + timedelta(minutes=i)):%Y-%m-%dT%H:%M:%S}.000Z,{v}" for i, v in enumerate(values))


class CdppSmeTest(unittest.TestCase):
    def test_values_fill_and_no_station_count(self):
        """Input: one day with one fill minute. Output: None there, station count None everywhere."""
        with TemporaryDirectory() as folder:
            path = Path(folder) / "SME_20260507.csv"
            path.write_text(day_lines(["71.8632", "-1e31"] + ["10"] * 1438), encoding="utf-8")
            rows = list(sme_rows(path, DAY))
        self.assertEqual(len(rows), 1440)
        self.assertEqual(rows[0], (1778112000 * 1_000_000, 71.8632, None))
        self.assertIsNone(rows[1][1])

    def test_short_day_fails(self):
        """Input: 1439 rows. Output: ValueError."""
        with TemporaryDirectory() as folder:
            path = Path(folder) / "SME_20260507.csv"
            path.write_text(day_lines(["1"] * 1439), encoding="utf-8")
            with self.assertRaises(ValueError):
                list(sme_rows(path, DAY))


if __name__ == "__main__":
    unittest.main()
