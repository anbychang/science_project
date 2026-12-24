"""Check direct DNSAPOD density import."""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from phases.phase0.code.data.database.prep_raw_database_schema import create_tables
from phases.phase0.code.data.database.source_manifest import write_inventory_manifest
from phases.phase0.code.data.density.prep_raw_dnsapod_density import write_density_files


class RawDensityTest(unittest.TestCase):
    """Input: DNSAPOD samples
    Output: one independent raw density table"""

    def test_stores_only_samples_in_requested_range(self):
        """Input: two samples and [10, 20) time range
        Output: one density row without source-file columns"""
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "density.ZIP").write_bytes(b"test")
            manifest = write_inventory_manifest(folder, ["*.ZIP"], "manifest.json")
            samples = [
                {"time_us": time_us, "latitude_deg": 1.0, "longitude_deg": 2.0,
                 "altitude_m": 400_000.0, "rho_l2_kg_m3": 1e-12,
                 "rho_l2_orbitmean_kg_m3": None}
                for time_us in (9, 10)
            ]
            connection = sqlite3.connect(":memory:")
            create_tables(connection)
            with patch(
                "phases.phase0.code.data.density.prep_raw_dnsapod_density.load_dnsapod",
                return_value={"samples": samples},
            ):
                self.assertEqual(write_density_files(connection, manifest, (10, 20)), 1)
            self.assertEqual(connection.execute("SELECT time_us FROM swarm_a_density").fetchone()[0], 10)
            connection.close()


if __name__ == "__main__":
    unittest.main()
