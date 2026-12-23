"""Check publication and cleanup at the Phase 0 raw database seam."""

import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest

from phases.phase0.code.data.database.prep_raw_database import write_sqlite_database


MODULE = "phases.phase0.code.data.database.prep_raw_database"


def test_build_publishes_four_table_database():
    """Input: successful source writers. Output: one published four-table SQLite."""
    with TemporaryDirectory() as folder:
        database_path = Path(folder) / "raw.sqlite"
        with (
            patch(f"{MODULE}.write_space_weather", return_value=8),
            patch(f"{MODULE}.write_sym_h", return_value=2),
            patch(f"{MODULE}.write_ae", return_value=2),
            patch(f"{MODULE}.write_density_folder", return_value=3),
            patch(f"{MODULE}.write_pod_folder", return_value=(1, 4)),
        ):
            result = write_sqlite_database(database_path=database_path)

        with closing(sqlite3.connect(database_path)) as connection:
            tables = {row[0] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )}
        assert tables == {"space_weather", "geomagnetic", "swarm_a_states", "swarm_a_density"}
        assert result["state_rows"] == 4
        assert not list(Path(folder).glob("*.building"))


def test_build_failure_does_not_publish_database():
    """Input: failed source writer. Output: no final or temporary raw database."""
    with TemporaryDirectory() as folder:
        database_path = Path(folder) / "raw.sqlite"
        with patch(f"{MODULE}.write_space_weather", side_effect=ValueError("bad source")):
            with pytest.raises(ValueError, match="bad source"):
                write_sqlite_database(database_path=database_path)
        assert not database_path.exists()
        assert not list(Path(folder).glob("*.building"))
