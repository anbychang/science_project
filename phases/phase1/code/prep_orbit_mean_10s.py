"""Calculate ten-second mean orbital features from Phase 0 POD."""

import argparse
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from math import isfinite, tau
from os import replace
from pathlib import Path

from phases.phase0.code.calculation.pod.calc_pod_itrf_to_gcrf import itrf_states_to_gcrf
from phases.phase1.code.calc_mean_orbit import calculate_mean_orbital_elements

TABLE = "swarm_a_mean_features"
CACHE_METHOD = "orekit_brouwer_lyddane_j2_to_j5_m2_0_v3"
MEAN_FIELDS = (
    "mean_semi_major_axis_m", "mean_eccentricity", "mean_inclination_rad",
    "mean_longitude_rad", "mean_eccentric_longitude_rad", "mean_true_longitude_rad",
    "mean_equinoctial_ex", "mean_equinoctial_ey", "mean_equinoctial_hx",
    "mean_equinoctial_hy", "mean_keplerian_period_s",
    "mean_keplerian_mean_motion_rad_s", "mean_argument_of_perigee_rad",
    "mean_raan_rad", "mean_anomaly_rad", "mean_eccentric_anomaly_rad",
    "mean_true_anomaly_rad", "mean_x_m", "mean_y_m", "mean_z_m",
    "mean_vx_m_s", "mean_vy_m_s", "mean_vz_m_s",
)
RAW = Path("phases/phase0/data/sqlite/swarm_a_raw_2023_2026.sqlite")
BOUNDS = (1688169600000000, 1782864000000000)


def state_from_row(row):
    """Input: one Phase 0 POD row. Output: {time, frame, position_m, velocity_m_s}."""
    return {
        "time": datetime.fromtimestamp(row[0] / 1_000_000, timezone.utc),
        "frame": "ITRF",
        "position_m": row[1:4],
        "velocity_m_s": row[4:7],
    }


def cached_elements(row):
    """Input: raw row with optional cached state and mean fields. Output: matching mean values or None."""
    if len(row) == 7 or tuple(row[1:7]) != tuple(row[7:13]):
        return None
    values = row[13:13 + len(MEAN_FIELDS)]
    if not valid_mean_values(values):
        return None
    return dict(zip(MEAN_FIELDS, values))


def valid_mean_values(values):
    """Input: [23 mean values in MEAN_FIELDS order]. Output: complete finite values with positive a."""
    return (len(values) == len(MEAN_FIELDS)
            and all(isinstance(value, (int, float)) and isfinite(value) for value in values)
            and values[0] > 0)


def validate_mean_payload(output, bounds):
    """Input: attached mean SQLite and UTC bounds. Output: reject invalid mean payload or labels."""
    finite = " AND ".join(
        f"TYPEOF({field}) IN ('real','integer') AND ({field}-{field}) IS 0"
        for field in MEAN_FIELDS
    )
    empty = " AND ".join(f"{field} IS NULL" for field in MEAN_FIELDS)
    phase_turns = "(u_rad-mean_argument_of_perigee_rad-mean_anomaly_rad)/6.283185307179586"
    row = output.execute(f"""
        SELECT time_us FROM mean.swarm_a_mean_features
        WHERE time_us >= ? AND time_us < ? AND NOT COALESCE((
            usable IS NOT NULL AND usable IN (0,1) AND (
                (usable=1 AND mean_frame IS 'GCRF' AND {finite}
                 AND mean_semi_major_axis_m>0 AND u_rad IS NOT NULL
                 AND u_rad>=0 AND u_rad<6.283185307179586
                 AND ABS(({phase_turns})-ROUND({phase_turns}))<=1e-12)
                OR (usable=0 AND mean_frame IS NULL AND u_rad IS NULL AND {empty})
            )
        ),0) ORDER BY time_us LIMIT 1
    """, bounds).fetchone()
    if row is not None:
        raise ValueError(f"Invalid mean features at time_us={row[0]}; rebuild mean first.")


def calculate_batch(rows):
    """Input: [ten-second POD row, ...]. Output: [(POD, mean fields, u, usable), ...]."""
    prepared = [(row, cached_elements(row)) for row in rows]
    missing = [row for row, cached in prepared
               if cached is None and all(isfinite(value) for value in row[1:7])]
    converted = iter(itrf_states_to_gcrf([state_from_row(row) for row in missing])) if missing else iter(())
    results = []
    for row, elements in prepared:
        if elements is None and all(isfinite(value) for value in row[1:7]):
            try:
                elements = calculate_mean_orbital_elements(next(converted))
            except ValueError:
                pass
        if elements is not None and not valid_mean_values([elements[field] for field in MEAN_FIELDS]):
            elements = None
        values = tuple(elements[field] for field in MEAN_FIELDS) if elements else (None,) * len(MEAN_FIELDS)
        u_rad = ((elements["mean_argument_of_perigee_rad"] + elements["mean_anomaly_rad"]) % tau
                 if elements else None)
        results.append((*row[:7], "GCRF" if elements else None,
                        *values, u_rad, int(elements is not None)))
    return results


def source_rows(output, bounds, use_cache):
    """Input: attached SQLite connection, time bounds, cache choice. Output: POD row cursor."""
    raw_fields = "r.time_us, r.x_m, r.y_m, r.z_m, r.vx_m_s, r.vy_m_s, r.vz_m_s"
    if use_cache:
        cached_fields = ", ".join(f"m.{field}" for field in MEAN_FIELDS)
        return output.execute(f"""
            SELECT {raw_fields}, c.x_m, c.y_m, c.z_m,
                   c.vx_m_s, c.vy_m_s, c.vz_m_s, {cached_fields}
            FROM raw.swarm_a_states AS r
            LEFT JOIN cache.swarm_a_states AS c ON c.time_us=r.time_us
            LEFT JOIN cache.swarm_a_mean_orbit_elements_v1 AS m ON m.time_us=r.time_us
            WHERE r.time_us >= ? AND r.time_us < ? ORDER BY r.time_us
        """, bounds)
    return output.execute(f"""
        SELECT {raw_fields} FROM raw.swarm_a_states AS r
        WHERE r.time_us >= ? AND r.time_us < ? ORDER BY r.time_us
    """, bounds)


def check_output_path(target_path, source_paths):
    """Input: output Path and [source Path, ...]. Output: reject input-file replacement."""
    for source in source_paths:
        if target_path.exists() and source.exists() and target_path.samefile(source):
            raise ValueError(f"Output must differ from input: {source}")


def attach_mean_sources(output, raw_path, cache_path):
    """Input: output connection and raw/cache paths. Output: attached read-only sources, cache choice."""
    raw_uri = raw_path.resolve().as_uri() + "?mode=ro"
    output.execute("ATTACH DATABASE ? AS raw", (raw_uri,))
    if cache_path is None or not Path(cache_path).is_file():
        return False
    cache_uri = Path(cache_path).resolve().as_uri() + "?mode=ro"
    try:
        output.execute("ATTACH DATABASE ? AS cache", (cache_uri,))
        method = output.execute(
            "SELECT value FROM cache.metadata WHERE name='mean_orbit_elements_algorithm'"
        ).fetchone()
        if method is not None and method[0] == CACHE_METHOD:
            fields = ", ".join(f"m.{field}" for field in MEAN_FIELDS)
            output.execute(f"SELECT c.time_us,c.x_m,c.y_m,c.z_m,c.vx_m_s,c.vy_m_s,c.vz_m_s,{fields} "
                           "FROM cache.swarm_a_states c JOIN cache.swarm_a_mean_orbit_elements_v1 m "
                           "ON m.time_us=c.time_us LIMIT 0")
    except sqlite3.DatabaseError as error:
        raise ValueError("Unreadable mean cache/schema; rebuild without this cache.") from error
    return method is not None and method[0] == CACHE_METHOD


def write_mean_rows(output, rows):
    """Input: output connection and POD cursor. Output: mean table and written row count."""
    mean_columns = ", ".join(f"{field} REAL" for field in MEAN_FIELDS)
    output.execute(f"""CREATE TABLE {TABLE} (
        time_us INTEGER PRIMARY KEY, pod_frame TEXT NOT NULL DEFAULT 'ITRF',
        x_m REAL, y_m REAL, z_m REAL,
        vx_m_s REAL, vy_m_s REAL, vz_m_s REAL,
        mean_frame TEXT, {mean_columns}, u_rad REAL,
        usable INTEGER NOT NULL CHECK (usable IN (0, 1))
    )""")
    fields = ("time_us", "x_m", "y_m", "z_m", "vx_m_s", "vy_m_s", "vz_m_s",
              "mean_frame", *MEAN_FIELDS, "u_rad", "usable")
    insert = f"INSERT INTO {TABLE} ({', '.join(fields)}) VALUES ({', '.join('?' for _ in fields)})"
    count = 0
    while batch := rows.fetchmany(2000):
        output.executemany(insert, calculate_batch(batch))
        output.commit()
        count += len(batch)
        if count % 100_000 < len(batch):
            print(f"mean rows: {count}", flush=True)
    return count


def build_mean_features(raw_path, target_path, bounds, cache_path=None):
    """Input: Phase 0 SQLite, output, [start_us, stop_us), optional cache. Output: checked SQLite."""
    raw_path = Path(raw_path)
    target_path = Path(target_path)
    if not raw_path.is_file():
        raise FileNotFoundError(raw_path)
    sources = [raw_path] + ([Path(cache_path)] if cache_path is not None else [])
    check_output_path(target_path, sources)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = target_path.with_name(target_path.name + ".building")
    temporary.touch(exist_ok=False)
    try:
        with closing(sqlite3.connect(temporary, uri=True)) as output:
            use_cache = attach_mean_sources(output, raw_path, cache_path)
            source = source_rows(output, bounds, use_cache)
            count = write_mean_rows(output, source)
            expected = output.execute(
                "SELECT count(*) FROM raw.swarm_a_states WHERE time_us >= ? AND time_us < ?",
                bounds,
            ).fetchone()[0]
            if count == 0 or count != expected:
                raise ValueError(f"Incomplete mean features: {count}/{expected}")
            if output.execute("PRAGMA main.quick_check").fetchone()[0] != "ok":
                raise ValueError("Mean features failed SQLite quick_check.")
        replace(temporary, target_path)
    finally:
        temporary.unlink(missing_ok=True)
    return count


def main():
    """Input: --output NEW_MEAN.sqlite. Output: three-year ten-second mean SQLite."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output
    if output.exists():
        raise FileExistsError(output)
    print(build_mean_features(RAW, output, BOUNDS))


if __name__ == "__main__":
    main()
