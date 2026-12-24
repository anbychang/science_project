"""Check space-weather rows written to the raw database."""

import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from phases.phase0.code.data.database.prep_raw_database_schema import create_tables
from phases.phase0.code.data.database.utc_timestamp import time_to_us
from phases.phase0.code.data.space_weather.prep_raw_space_weather import write_space_weather


def weather_state(state, _file_path):
    """Input: one UTC time
    Output: complete weather record for a test day"""
    return {
        "time": state["time"],
        "f107_sfu": 100.0,
        "f107a_sfu": 110.0,
        "f107a_last81_sfu": 105.0,
        "ap_values": [1.0] * 7,
        "f107_data_type": "OBS",
    }


class SpaceWeatherSQLiteTest(unittest.TestCase):
    """Input: daily weather CSV
    Output: usable three-hour weather rows"""

    def test_writes_eight_weather_blocks(self):
        """Input: one complete Ap day
        Output: eight three-hour weather rows"""
        with tempfile.TemporaryDirectory() as folder:
            weather_file = Path(folder) / "weather.csv"
            weather_file.write_text(
                "DATE,AP1,AP2,AP3,AP4,AP5,AP6,AP7,AP8\n"
                "2024-04-28,1,1,1,1,1,1,1,1\n"
                "2024-04-29,1,1,1,1,1,1,1,1\n"
                "2024-04-30,1,1,1,1,1,1,1,1\n"
                "2024-05-01,1,1,1,1,1,1,1,1\n",
                encoding="utf-8",
            )
            connection = sqlite3.connect(":memory:")
            create_tables(connection)
            with patch(
                "phases.phase0.code.data.space_weather.prep_raw_space_weather.load_space_weather",
                side_effect=weather_state,
            ):
                start_us = time_to_us(datetime(2024, 5, 1, tzinfo=timezone.utc))
                self.assertEqual(
                    write_space_weather(connection, weather_file, (start_us, start_us + 86_400_000_000)),
                    8,
                )
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM space_weather").fetchone()[0], 8)
            connection.close()

    def test_rejects_missing_interior_ap_slot(self):
        """Input: missing Ap slot between complete days
        Output: failure before writing weather rows"""
        with tempfile.TemporaryDirectory() as folder:
            weather_file = Path(folder) / "weather.csv"
            weather_file.write_text(
                "DATE,AP1,AP2,AP3,AP4,AP5,AP6,AP7,AP8\n"
                "2024-05-01,1,1,1,1,1,1,1,1\n"
                "2024-05-02,1,1,1,,1,1,1,1\n",
                encoding="utf-8",
            )
            connection = sqlite3.connect(":memory:")
            create_tables(connection)
            with self.assertRaisesRegex(ValueError, "missing or invalid"):
                write_space_weather(connection, weather_file)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM space_weather").fetchone()[0], 0)
            connection.close()

    def test_rejects_bad_driver_in_selected_range(self):
        """Input: invalid loader result at a selected slot. Output: explicit failure and no writes."""
        with tempfile.TemporaryDirectory() as folder:
            weather_file = Path(folder) / "weather.csv"
            weather_file.write_text(
                "DATE,AP1,AP2,AP3,AP4,AP5,AP6,AP7,AP8\n"
                "2024-05-01,1,1,1,1,1,1,1,1\n",
                encoding="utf-8",
            )
            selected_time = time_to_us(datetime(2024, 5, 1, tzinfo=timezone.utc))
            connection = sqlite3.connect(":memory:")
            create_tables(connection)
            with (
                patch("phases.phase0.code.data.space_weather.prep_raw_space_weather.weather_days",
                      return_value=(datetime(2024, 4, 1).date(), datetime(2024, 5, 1).date())),
                patch("phases.phase0.code.data.space_weather.prep_raw_space_weather.load_space_weather",
                      side_effect=ValueError("missing F10.7")),
            ):
                with self.assertRaisesRegex(ValueError, "Invalid space-weather drivers"):
                    write_space_weather(connection, weather_file, (selected_time, selected_time + 1))
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM space_weather").fetchone()[0], 0)
            connection.close()


if __name__ == "__main__":
    unittest.main()
