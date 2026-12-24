"""Check that small geomagnetic CSV files reach SQLite correctly."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from phases.phase0.code.data.database.prep_raw_database_schema import create_tables
from phases.phase0.code.data.geomagnetic.prep_raw_geomagnetic import write_ae, write_sym_h


class GeomagneticSQLiteTest(unittest.TestCase):
    """Input: one small SYM-H CSV and one small AE CSV
    Output: one SQLite row with both values"""

    def test_rejects_missing_geomagnetic_sources(self):
        """Input: a folder without SYM-H or AE files
        Output: explicit source errors before raw writes"""
        with tempfile.TemporaryDirectory() as temp_folder:
            connection = sqlite3.connect(":memory:")
            create_tables(connection)

            with self.assertRaisesRegex(ValueError, "No SYM-H source files"):
                write_sym_h(connection, temp_folder)
            with self.assertRaisesRegex(ValueError, "No AE source files"):
                write_ae(connection, temp_folder)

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

            connection = sqlite3.connect(":memory:")
            create_tables(connection)
            self.assertEqual(write_sym_h(connection, folder), 1)
            self.assertEqual(write_ae(connection, folder), 1)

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
            self.assertEqual(write_sym_h(connection, folder), 1)
            file_path.write_text("2024-05-10T12:00:00Z,-99,2\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Conflicting sym_h observation"):
                write_sym_h(connection, folder)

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
            self.assertEqual(write_sym_h(connection, folder), 1)
            self.assertEqual(write_ae(connection, folder), 1)
            (folder / "ae_test.csv").write_text(
                "2024-05-10T12:00:00Z,999,2\n", encoding="utf-8",
            )
            self.assertEqual(write_sym_h(connection, folder), 0)
            with self.assertRaisesRegex(ValueError, "Conflicting ae observation"):
                write_ae(connection, folder)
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
                write_sym_h(connection, folder)

            self.assertEqual(
                connection.execute("SELECT sym_h_nt FROM geomagnetic").fetchone()[0],
                -45.0,
            )
            connection.close()


if __name__ == "__main__":
    unittest.main()
