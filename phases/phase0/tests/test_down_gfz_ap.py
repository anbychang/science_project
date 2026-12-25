"""Check GFZ ap coverage and source-value safeguards without network access."""

import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from phases.phase0.code.data.write_raw_file import write_file
from phases.phase0.code.data.geomagnetic.down_gfz_ap import validate_ap


def one_day_payload() -> dict:
    """Input: none. Output: one UTC day of synthetic GFZ ap slots."""
    first_slot = datetime(2023, 7, 1, tzinfo=timezone.utc)
    return {
        "datetime": [(first_slot + timedelta(hours=3 * index)).isoformat().replace("+00:00", "Z") for index in range(8)],
        "ap": [7.0] * 8,
        "status": ["def"] * 8,
    }


class GfzApDownloadTest(unittest.TestCase):
    """Input: synthetic GFZ JSON. Output: validated or rejected UTC slots."""

    def test_accepts_complete_definitive_day(self):
        """Input: eight valid three-hour slots. Output: eight accepted slots."""
        payload = json.dumps(one_day_payload()).encode()
        self.assertEqual(validate_ap(payload, date(2023, 7, 1), date(2023, 7, 1)), 8)

    def test_rejects_missing_slot(self):
        """Input: seven slots. Output: explicit coverage error."""
        data = one_day_payload()
        for values in data.values():
            values.pop()
        with self.assertRaisesRegex(ValueError, "cover"):
            validate_ap(json.dumps(data).encode(), date(2023, 7, 1), date(2023, 7, 1))

    def test_rejects_shifted_slot(self):
        """Input: one shifted time. Output: UTC grid error."""
        data = one_day_payload()
        data["datetime"][3] = "2023-07-01T09:01:00Z"
        with self.assertRaisesRegex(ValueError, "UTC start"):
            validate_ap(json.dumps(data).encode(), date(2023, 7, 1), date(2023, 7, 1))

    def test_rejects_non_definitive_slot(self):
        """Input: provisional source value. Output: status error."""
        data = one_day_payload()
        data["status"][2] = "nowcast"
        with self.assertRaisesRegex(ValueError, "definitive"):
            validate_ap(json.dumps(data).encode(), date(2023, 7, 1), date(2023, 7, 1))

    def test_replaces_old_file_and_leaves_no_temporary(self):
        """Input: an older file at the target. Output: the new bytes and no temporary file."""
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "ap.json"
            target.write_bytes(b"old")
            write_file(target, b"new")
            self.assertEqual(target.read_bytes(), b"new")
            self.assertEqual([p.name for p in Path(folder).iterdir()], ["ap.json"])


if __name__ == "__main__":
    unittest.main()
