"""Write derived SQLite tables safely: temporary file, integrity check, then replace."""

import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


def write_sqlite(path: Path, schema: str, tables: dict[str, list[tuple]]) -> None:
    """Input: output path, CREATE TABLE SQL, {table: rows}. The old file is replaced only on success."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(suffix=".sqlite", dir=path.parent)
    os.close(handle)
    try:
        with closing(sqlite3.connect(temp_name)) as db:
            db.executescript(schema)
            for table, rows in tables.items():
                rows = list(rows)
                db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(rows[0]))})", rows)
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError(f"{path.name} failed the SQLite integrity check.")
        os.replace(temp_name, path)
    finally:
        Path(temp_name).unlink(missing_ok=True)
