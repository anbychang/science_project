"""Reconstruct only the historical inputs required by existing downstream readers."""

import argparse
import sqlite3
from contextlib import closing
from itertools import islice
from os import replace
from pathlib import Path

from phases.phase1.code.prep_10_phase_orbit_mean import (
    phase_orbit_rows,
)
from phases.phase1.code.prep_mean_features import PERIODS, check_output_path

TARGET = Path("phases/phase2/data/sqlite/archive/swarm_a_legacy_2023_2026_rebuilt.sqlite")
MEAN_TABLE = "swarm_a_mean_orbit_elements_v1"
ORBIT_TABLE = "swarm_a_phase_orbit_mean_v2"
MEAN_COLUMNS = ("time_us", "mean_semi_major_axis_m", "mean_argument_of_perigee_rad",
                "mean_anomaly_rad", "rejection_reason")
RATE_COLUMNS = ("time_us", *(
    f"orbit_{orbits}_{field}" for orbits in (3, 5)
    for field in ("decay_rate_m_s", "decay_rate_1sigma_m_s", "sample_count", "reject_reason")
))


def copy_columns(output, table, fields, bounds):
    """Input: attached historical source, table/columns, UTC bounds. Output: keyed subset table."""
    types = {row[1]: row[2] for row in output.execute(f"PRAGMA source.table_info({table})")}
    definitions = ", ".join(f"{field} {types[field]}" + (" PRIMARY KEY" if field == "time_us" else "")
                             for field in fields)
    columns = ", ".join(fields)
    output.execute(f"CREATE TABLE {table} ({definitions})")
    output.execute(f"INSERT INTO {table} ({columns}) SELECT {columns} FROM source.{table} "
                   "WHERE time_us>=? AND time_us<? ORDER BY time_us", bounds)
    output.commit()
    count = output.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
    print(f"rebuilt {table}: {count}", flush=True)
    return count


def write_legacy_orbits(output, bounds):
    """Input: historical mean/quality rows. Output: original-method orbit means in this new copy."""
    output.execute(f"""CREATE TABLE {ORBIT_TABLE} (
        time_us INTEGER PRIMARY KEY, orbit_start_time_us INTEGER NOT NULL,
        phase_weighted_mean_semi_major_axis_m REAL NOT NULL,
        h2_cosine_m REAL NOT NULL, h2_sine_m REAL NOT NULL, h2_amplitude_m REAL NOT NULL,
        h3_cosine_m REAL NOT NULL, h3_sine_m REAL NOT NULL, h3_amplitude_m REAL NOT NULL,
        pod_count INTEGER NOT NULL, phase_coverage_rad REAL NOT NULL,
        max_pod_gap_s REAL NOT NULL, chunk_id INTEGER NOT NULL, algorithm_version TEXT NOT NULL
    )""")
    source = ordered_legacy_rows(output, bounds)
    rows = iter(phase_orbit_rows(source))
    count = 0
    while batch := list(islice(rows, 1000)):
        output.executemany(f"INSERT INTO {ORBIT_TABLE} VALUES ({','.join('?' for _ in range(14))})",
                           batch)
        count += len(batch)
        print(f"rebuilt historical orbits: {count}", flush=True)
    output.commit()
    return count


def ordered_legacy_rows(output, bounds):
    """Input: reconstructed mean/quality tables and UTC bounds. Output: original chunk/time order."""
    chunks = output.execute("SELECT DISTINCT chunk_id FROM swarm_a_pod_quality "
                            "WHERE time_us>=? AND time_us<? AND is_usable=1 "
                            "AND chunk_id IS NOT NULL ORDER BY chunk_id", bounds).fetchall()
    for (chunk_id,) in chunks:
        yield from output.execute("""
            SELECT q.chunk_id,m.time_us,m.mean_semi_major_axis_m,
                   m.mean_argument_of_perigee_rad,m.mean_anomaly_rad
            FROM swarm_a_mean_orbit_elements_v1 m
            JOIN swarm_a_pod_quality q ON q.time_us=m.time_us
            WHERE m.time_us>=? AND m.time_us<? AND q.chunk_id=? AND q.is_usable=1
              AND m.rejection_reason IS NULL AND m.mean_semi_major_axis_m IS NOT NULL
              AND m.mean_argument_of_perigee_rad IS NOT NULL AND m.mean_anomaly_rad IS NOT NULL
            ORDER BY m.time_us
        """, (*bounds, chunk_id))


def rebuild_legacy_input(source_path, target_path=TARGET):
    """Input: retained candidate and new output path. Output: explicitly reconstructed legacy input."""
    source_path, target_path = map(Path, (source_path, target_path))
    check_output_path(target_path, [source_path])
    if target_path.exists():
        raise FileExistsError(target_path)
    bounds = PERIODS["3y"][1:]
    temporary = target_path.with_name(target_path.name+".building")
    target_path.parent.mkdir(parents=True, exist_ok=True)
    temporary.touch(exist_ok=False)
    try:
        with closing(sqlite3.connect(temporary, uri=True)) as output:
            output.execute("ATTACH DATABASE ? AS source", (source_path.resolve().as_uri()+"?mode=ro",))
            copy_columns(output, MEAN_TABLE, MEAN_COLUMNS, bounds)
            copy_columns(output, "swarm_a_pod_quality", ("time_us", "is_usable", "chunk_id"), bounds)
            for name in ("raw_b_l", "joint_h2_h3"):
                copy_columns(output, f"swarm_a_phase_harmonic_decay_{name}_sets_v2", RATE_COLUMNS, bounds)
            weather = [row[1] for row in output.execute("PRAGMA source.table_info(space_weather)")]
            copy_columns(output, "space_weather", weather, bounds)
            count = write_legacy_orbits(output, bounds)
            output.execute("CREATE TABLE metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL)")
            output.executemany("INSERT INTO metadata VALUES (?,?)", [
                ("reconstruction_source", str(source_path)),
                ("reconstruction_scope", "2023-07-01 <= UTC < 2026-07-01"),
                ("input_identity", "reconstructed subset; not the deleted original checkpoint"),
            ])
            output.commit()
            if output.execute("PRAGMA quick_check(1)").fetchone()[0] != "ok":
                raise ValueError("Reconstructed legacy input failed SQLite quick_check.")
        replace(temporary, target_path)
    finally:
        temporary.unlink(missing_ok=True)
    return count


def main():
    """Reconstruct the historical three-year input from an explicit source."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    print(rebuild_legacy_input(parser.parse_args().source))


if __name__ == "__main__":
    main()
