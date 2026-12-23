"""Checks for the full three-year DNSAPOD download selection."""

import unittest
import hashlib
import json
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from phases.phase0.code.data.density.down_dnsapod_three_year import (
    download_three_year,
    required_days,
)


class RequiredDaysTest(unittest.TestCase):
    """Input: date bounds. Output: exact UTC day selection."""

    def test_inclusive_days(self) -> None:
        """Input: two UTC days. Output: both day identifiers."""
        self.assertEqual(
            required_days(date(2024, 2, 28), date(2024, 3, 1)),
            {"20240228", "20240229", "20240301"},
        )

    def test_reversed_range(self) -> None:
        """Input: reversed bounds. Output: ValueError."""
        with self.assertRaises(ValueError):
            required_days(date(2024, 3, 1), date(2024, 2, 28))

    def test_existing_manifest_is_not_overwritten(self) -> None:
        """Input: existing range manifest. Output: refusal before any request."""
        with TemporaryDirectory() as folder:
            path = Path(folder) / "manifest_dnsapod_20240228_20240301.json"
            path.write_text("retained", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                download_three_year(date(2024, 2, 28), date(2024, 3, 1), Path(folder))
            self.assertEqual(path.read_text(encoding="utf-8"), "retained")

    def test_manifest_keeps_fields_used_by_downstream_readers(self) -> None:
        """Input: one downloaded day. Output: minimal manifest accepted by Phase 2."""
        from phases.phase2.code.prep_24_density_t0_phase import DensityPaths, checked_manifest

        with TemporaryDirectory() as folder:
            output_folder = Path(folder)
            name = "SW_OPER_DNSAPOD_2__20240228T000000_20240228T235930_0301.ZIP"
            archive = output_folder / name
            archive.write_bytes(b"retained source")
            source = {"name": name}
            with (
                patch("phases.phase0.code.data.density.down_dnsapod_three_year.list_pod_source_files",
                      return_value=[source]),
                patch("phases.phase0.code.data.density.down_dnsapod_three_year.download_source_file"),
            ):
                manifest_path = download_three_year(date(2024, 2, 28), date(2024, 2, 28), output_folder)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(set(manifest), {"collection", "first_day_utc", "last_day_utc", "files"})
            self.assertEqual(manifest["files"], [{
                "name": name, "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
            }])
            self.assertEqual(checked_manifest(DensityPaths(manifest=manifest_path), {"20240228"}), [archive])


if __name__ == "__main__":
    unittest.main()
