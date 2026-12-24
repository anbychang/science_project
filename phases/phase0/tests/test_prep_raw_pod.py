"""Check direct POD import into the raw orbit table."""

import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from phases.phase0.code.data.database.utc_timestamp import time_to_us
from phases.phase0.code.data.database.prep_raw_database_schema import create_tables
from phases.phase0.code.data.database.source_manifest import write_inventory_manifest
from phases.phase0.code.data.pod.prep_raw_pod import write_pod_file, write_pod_files


def state_at(time_utc):
    """Input: UTC datetime
    Output: one test orbit state"""
    return {
        "time": time_utc,
        "position_m": [1.0, 2.0, 3.0],
        "velocity_m_s": [4.0, 5.0, 6.0],
    }


class RawPodTest(unittest.TestCase):
    """Input: small POD source fixtures
    Output: raw states without weather or source-file tables"""

    def test_reads_only_listed_pod_files(self):
        """Input: manifest with one ZIP and an unlisted ZIP added later. Output: only the listed file read."""
        with tempfile.TemporaryDirectory() as folder:
            listed = Path(folder) / "A.ZIP"
            listed.write_bytes(b"listed")
            manifest = write_inventory_manifest(folder, ["*.ZIP"], "manifest.json")
            (Path(folder) / "B.ZIP").write_bytes(b"unlisted")
            connection = sqlite3.connect(":memory:")
            create_tables(connection)
            with patch("phases.phase0.code.data.pod.prep_raw_pod.write_pod_file", return_value=2) as write:
                self.assertEqual(write_pod_files(connection, manifest), (1, 2))
            self.assertEqual([call.args[1] for call in write.call_args_list], [listed])
            connection.close()

    def test_stores_state_without_weather(self):
        """Input: one POD epoch and no weather rows
        Output: one raw orbit row"""
        with tempfile.TemporaryDirectory() as folder:
            zip_path = Path(folder) / "POD.ZIP"
            zip_path.write_bytes(b"test")
            time_utc = datetime(2023, 7, 1, tzinfo=timezone.utc)
            connection = sqlite3.connect(":memory:")
            create_tables(connection)
            with (
                patch(
                    "phases.phase0.code.data.pod.prep_raw_pod.load_swarm_pod",
                    return_value=[state_at(time_utc)],
                ),
                patch(
                    "phases.phase0.code.data.pod.prep_raw_pod.load_sp3_inventory",
                    return_value={"epoch_count": 1, "coverage_start": time_utc,
                                  "coverage_end": time_utc},
                ),
            ):
                self.assertEqual(write_pod_file(connection, zip_path), 1)
            self.assertEqual(
                connection.execute("SELECT time_us FROM swarm_a_states").fetchone()[0],
                time_to_us(time_utc),
            )
            connection.close()

    def test_rejects_header_coverage_mismatch(self):
        """Input: header and state with equal count but different time. Output: no raw row."""
        with tempfile.TemporaryDirectory() as folder:
            zip_path = Path(folder) / "POD.ZIP"
            zip_path.write_bytes(b"test")
            time_utc = datetime(2023, 7, 1, tzinfo=timezone.utc)
            wrong_time = datetime(2023, 7, 2, tzinfo=timezone.utc)
            connection = sqlite3.connect(":memory:")
            create_tables(connection)
            with (
                patch("phases.phase0.code.data.pod.prep_raw_pod.load_swarm_pod",
                      return_value=[state_at(time_utc)]),
                patch("phases.phase0.code.data.pod.prep_raw_pod.load_sp3_inventory",
                      return_value={"epoch_count": 1, "coverage_start": wrong_time,
                                    "coverage_end": wrong_time}),
            ):
                with self.assertRaisesRegex(ValueError, "coverage differs"):
                    write_pod_file(connection, zip_path)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM swarm_a_states").fetchone()[0], 0)
            connection.close()

    def test_range_selects_only_matching_epochs(self):
        """Input: two valid epochs and a one-epoch range
        Output: only the in-range raw state"""
        with tempfile.TemporaryDirectory() as folder:
            zip_path = Path(folder) / "POD.ZIP"
            zip_path.write_bytes(b"test")
            before = datetime(2023, 6, 30, tzinfo=timezone.utc)
            inside = datetime(2023, 7, 1, tzinfo=timezone.utc)
            connection = sqlite3.connect(":memory:")
            create_tables(connection)
            with (
                patch(
                    "phases.phase0.code.data.pod.prep_raw_pod.load_swarm_pod",
                    return_value=[state_at(before), state_at(inside)],
                ),
                patch(
                    "phases.phase0.code.data.pod.prep_raw_pod.load_sp3_inventory",
                    return_value={"epoch_count": 2, "coverage_start": before,
                                  "coverage_end": inside},
                ),
            ):
                self.assertEqual(
                    write_pod_file(connection, zip_path, (time_to_us(inside), time_to_us(inside) + 1)),
                    1,
                )
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM swarm_a_states").fetchone()[0], 1)
            connection.close()


if __name__ == "__main__":
    unittest.main()
