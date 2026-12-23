"""Check SP3 header counts used by the POD importer."""

import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from phases.phase0.code.data.pod.load_sp3_inventory import load_sp3_inventory


HEADER = "\n".join([
    "#dV2022  1  1  0  0  0.00000000    8640 U+u   IGb14 FIT TUD",
    "## 2190 518400.00000000    10.00000000 59580 0.0000000000000",
    "+", "+", "+", "+", "+", "++", "++", "++", "++", "++",
    "%c M  cc GPS ccc cccc cccc cccc cccc ccccc ccccc ccccc ccccc",
])


class Sp3InventoryTest(unittest.TestCase):
    """Input: Swarm-style SP3 header
    Output: epoch count and UTC coverage"""

    def test_reads_epoch_count_and_coverage(self):
        """Input: GPS SP3 header
        Output: count, cadence, and UTC coverage"""
        with tempfile.TemporaryDirectory() as folder:
            zip_path = Path(folder) / "POD.ZIP"
            with ZipFile(zip_path, "w") as archive:
                archive.writestr("orbit.sp3", HEADER)
            inventory = load_sp3_inventory(zip_path)

        self.assertEqual(inventory["epoch_count"], 8640)
        self.assertEqual(inventory["cadence_s"], 10.0)
        self.assertEqual(inventory["coverage_start"].isoformat(), "2021-12-31T23:59:42+00:00")

    def test_rejects_non_gps_time_system(self):
        """Input: UTC-labeled SP3. Output: rejection before GPS conversion."""
        with tempfile.TemporaryDirectory() as folder:
            zip_path = Path(folder) / "POD.ZIP"
            with ZipFile(zip_path, "w") as archive:
                archive.writestr("orbit.sp3", HEADER.replace("cc GPS ccc", "cc UTC ccc"))
            with self.assertRaisesRegex(ValueError, "time system must be GPS"):
                load_sp3_inventory(zip_path)


if __name__ == "__main__":
    unittest.main()
