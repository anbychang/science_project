"""Check that small geomagnetic CSV files reach SQLite correctly."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from phases.phase0.code.data.database.prep_raw_database_schema import create_tables
from phases.phase0.code.data.database.source_manifest import write_inventory_manifest
from phases.phase0.code.data.geomagnetic.prep_raw_geomagnetic import write_ae, write_sym_h


def manifest(folder, name="manifest.json"):
    """Input: folder with SYM-H/AE CSVs, new manifest name. Output: manifest path."""
    return write_inventory_manifest(folder, ["sym_h_*.csv", "ae_*.csv"], name)


class GeomagneticSQLiteTest(unittest.TestCase):
    """Input: one small SYM-H CSV and one small AE CSV
    Output: one SQLite row with both values"""

    def test_rejects_missing_geomagnetic_sources(self):
        """Input: a manifest without SYM-H or AE files
        Output: explicit source errors before raw writes"""
        with tempfile.TemporaryDirectory() as temp_folder:
            empty = Path(temp_folder) / "manifest.json"
            empty.write_text('{"files": []}', encoding="utf-8")
            connection = sqlite3.connect(":memory:")
            create_tables(connection)

            with self.assertRaisesRegex(ValueError, "No sym_h_ files listed"):
                write_sym_h(connection, empty)
            with self.assertRaisesRegex(ValueError, "No ae_ files listed"):
                write_ae(connection, empty)

            self.assertEqual(connection.execute("SELECT COUNT(*) FROM geomagnetic").fetchone()[0], 0)
            connection.close()

    def test_writes_sym_h_and_ae_to_one_time(self):
        """Input: matching SYM-H and AE times
        Output: both values are kept in the same table row"""
        with tempfile.TemporaryDirectory() as temp_folder:
            folder = Path(temp_folder)
            (folder / "sym_h_test.csv").write_text(
                "2024-05-10T12:00:00Z,-45,1\n",
                encoding="utf-8",
            )
            (folder / "ae_test.csv").write_text(
                "2024-05-10T12:00:00Z,300,1\n",
                encoding="utf-8",
            )

            listed = manifest(folder)
            connection = sqlite3.connect(":memory:")
            create_tables(connection)
            self.assertEqual(write_sym_h(connection, listed), 1)
            self.assertEqual(write_ae(connection, listed), 1)

            row = connection.execute(
                "SELECT sym_h_nt, ae_nt FROM geomagnetic"
            ).fetchone()
            self.assertEqual(row, (-45.0, 300.0))
            connection.close()

    def test_rejects_changed_sym_h_source(self):
        """Input: same time with a different SYM-H value
        Output: original raw SYM-H observation remains stored"""
        with tempfile.TemporaryDirectory() as temp_folder:
            folder = Path(temp_folder)
            file_path = folder / "sym_h_test.csv"
            file_path.write_text("2024-05-10T12:00:00Z,-45,1\n", encoding="utf-8")
            connection = sqlite3.connect(":memory:")
            create_tables(connection)
            self.assertEqual(write_sym_h(connection, manifest(folder)), 1)
            file_path.write_text("2024-05-10T12:00:00Z,-99,2\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "differs from its manifest"):
                write_sym_h(connection, folder / "manifest.json")
            with self.assertRaisesRegex(ValueError, "Conflicting sym_h observation"):
                write_sym_h(connection, manifest(folder, "manifest2.json"))

            self.assertEqual(
                connection.execute(
                    "SELECT sym_h_nt, sym_h_version FROM geomagnetic"
                ).fetchone(),
                (-45.0, 1),
            )
            connection.close()

    def test_rerun_reports_no_new_geomagnetic_rows(self):
        """Input: previously stored SYM-H and AE observations
        Output: zero new rows while raw values remain unchanged"""
        with tempfile.TemporaryDirectory() as temp_folder:
            folder = Path(temp_folder)
            (folder / "sym_h_test.csv").write_text(
                "2024-05-10T12:00:00Z,-45,1\n", encoding="utf-8",
            )
            (folder / "ae_test.csv").write_text(
                "2024-05-10T12:00:00Z,300,1\n", encoding="utf-8",
            )
            connection = sqlite3.connect(":memory:")
            create_tables(connection)
            first = manifest(folder)
            self.assertEqual(write_sym_h(connection, first), 1)
            self.assertEqual(write_ae(connection, first), 1)
            (folder / "ae_test.csv").write_text(
                "2024-05-10T12:00:00Z,999,2\n", encoding="utf-8",
            )
            second = manifest(folder, "manifest2.json")
            self.assertEqual(write_sym_h(connection, second), 0)
            with self.assertRaisesRegex(ValueError, "Conflicting ae observation"):
                write_ae(connection, second)
            self.assertEqual(
                connection.execute("SELECT sym_h_nt, ae_nt FROM geomagnetic").fetchone(),
                (-45.0, 300.0),
            )
            connection.close()

    def test_rejects_conflicting_overlapping_files(self):
        """Input: two SYM-H files with different values for one minute
        Output: explicit conflict without replacing the first raw row"""
        with tempfile.TemporaryDirectory() as temp_folder:
            folder = Path(temp_folder)
            (folder / "sym_h_a.csv").write_text(
                "2024-05-10T12:00:00Z,-45,1\n", encoding="utf-8"
            )
            (folder / "sym_h_b.csv").write_text(
                "2024-05-10T12:00:00Z,-99,2\n", encoding="utf-8"
            )
            connection = sqlite3.connect(":memory:")
            create_tables(connection)

            with self.assertRaisesRegex(ValueError, "Conflicting sym_h observation"):
                write_sym_h(connection, manifest(folder))

            self.assertEqual(
                connection.execute("SELECT sym_h_nt FROM geomagnetic").fetchone()[0],
                -45.0,
            )
            connection.close()


if __name__ == "__main__":
    unittest.main()
