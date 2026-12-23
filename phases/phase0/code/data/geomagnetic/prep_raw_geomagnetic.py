"""Write local SYM-H and AE files into SQLite."""

from pathlib import Path

from phases.phase0.code.data.database.prep_raw_identifiers import time_to_us
from phases.phase0.code.data.geomagnetic.load_geomagnetic import load_geomagnetic_file


def geomagnetic_rows(file_path, time_range=None):
    """Input: local SYM-H or AE CSV path, optional [start_us, stop_us)
    Output: [(time_us, value_nt, version), ...]"""
    return [
        (time_to_us(observation["time"]), observation["value_nt"], observation["version"])
        for observation in load_geomagnetic_file(file_path)
        if time_range is None or time_range[0] <= time_to_us(observation["time"]) < time_range[1]
    ]


def _write_series(connection, geomagnetic_folder, prefix, time_range=None):
    """Input: SQLite connection, source folder, series name, optional time range
    Output: number of new source rows"""
    file_paths = sorted(Path(geomagnetic_folder).glob(f"{prefix}_*.csv"))
    if not file_paths:
        label = "SYM-H" if prefix == "sym_h" else "AE"
        raise ValueError(f"No {label} source files found in {geomagnetic_folder}.")

    value_column = f"{prefix}_nt"
    version_column = f"{prefix}_version"

    stored_rows = 0
    for file_path in file_paths:
        rows = geomagnetic_rows(file_path, time_range)
        if not rows:
            continue
        first_time = min(row[0] for row in rows)
        last_time = max(row[0] for row in rows)
        existing = {
            row[0]: (row[1], row[2])
            for row in connection.execute(
                f"SELECT time_us, {value_column}, {version_column} FROM geomagnetic "
                "WHERE time_us BETWEEN ? AND ?",
                (first_time, last_time),
            )
        }
        for time_us, value_nt, version in rows:
            old_value = existing.get(time_us)
            if old_value is not None and old_value[0] is not None and old_value != (value_nt, version):
                raise ValueError(f"Conflicting {prefix} observation at {time_us}.")
        changes_before = connection.total_changes
        connection.executemany(
            f"INSERT INTO geomagnetic (time_us, {value_column}, {version_column}) "
            "VALUES (?, ?, ?) "
            f"ON CONFLICT(time_us) DO UPDATE SET {value_column} = excluded.{value_column}, "
            f"{version_column} = excluded.{version_column} "
            f"WHERE geomagnetic.{value_column} IS NULL",
            rows,
        )
        stored_rows += connection.total_changes - changes_before

    return stored_rows


def write_sym_h(connection, geomagnetic_folder, time_range=None):
    """Input: {SQLite connection, geomagnetic folder, optional time range}
    Output: number of SYM-H source rows written"""
    return _write_series(connection, geomagnetic_folder, "sym_h", time_range)


def write_ae(connection, geomagnetic_folder, time_range=None):
    """Input: {SQLite connection, geomagnetic folder, optional time range}
    Output: number of AE source rows written"""
    return _write_series(connection, geomagnetic_folder, "ae", time_range)
