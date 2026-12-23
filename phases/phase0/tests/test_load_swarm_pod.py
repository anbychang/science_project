"""Check Swarm-A POD SP3 field parsing."""

import unittest
import tempfile
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

from phases.phase0.code.data.pod.load_swarm_pod import _read_time, load_swarm_pod


class PodTimeParseTest(unittest.TestCase):
    """Input: SP3 epoch line
    Output: normalized GPS datetime"""

    def test_carries_fractional_second_rounding_into_next_minute(self):
        """Input: 59.9999996 seconds
        Output: next minute at zero microseconds"""
        result = _read_time("*  2026  8 11 23 59 59.9999996\n")

        self.assertEqual(result, datetime(2026, 8, 12, 0, 0, 0))

    def test_rejects_mismatched_sp3_position_and_velocity(self):
        """Input: one epoch with P and V rows for different satellites
        Output: parse error before a raw state is produced"""
        with tempfile.TemporaryDirectory() as temp_folder:
            zip_path = Path(temp_folder) / "POD.ZIP"
            position = f"PL47{1.0:14.7f}{2.0:14.7f}{3.0:14.7f}\n"
            velocity = f"VL48{1.0:14.7f}{2.0:14.7f}{3.0:14.7f}\n"
            with ZipFile(zip_path, "w") as zip_file:
                zip_file.writestr(
                    "orbit.sp3",
                    "*  2026  1  1  0  0  0.00000000\n" + position + velocity,
                )

            with self.assertRaisesRegex(ValueError, "no matching position"):
                load_swarm_pod(zip_path)


if __name__ == "__main__":
    unittest.main()
