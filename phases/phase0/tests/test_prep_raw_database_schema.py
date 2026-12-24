"""Check the simple Phase 0 raw database schema."""

import sqlite3
import unittest

from phases.phase0.code.data.database.prep_raw_database_schema import create_tables


class RawSchemaTest(unittest.TestCase):
    """Input: empty SQLite database
    Output: four independent raw observation tables"""

    def test_creates_only_observation_tables(self):
        """Input: empty database
        Output: POD, weather, geomagnetic, and density tables"""
        connection = sqlite3.connect(":memory:")
        create_tables(connection)
        names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        self.assertEqual(
            names,
            {"swarm_a_states", "space_weather", "geomagnetic", "swarm_a_density"},
        )
        connection.close()


if __name__ == "__main__":
    unittest.main()
