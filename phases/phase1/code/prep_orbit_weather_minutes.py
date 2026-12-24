"""Build one-minute features from ten-second mean orbit and Phase 0 data."""

import shutil
import sqlite3
import sys
from contextlib import closing
from os import replace
from pathlib import Path

from phases.phase1.code.prep_orbit_mean_10s import (
    MEAN_FIELDS,
    PERIODS,
    build_mean_features,
    check_output_path,
    validate_mean_payload,
)

TABLE = "swarm_a_minute_features"
MINUTE_US = 60_000_000
WEATHER_SLOT_US = 10_800_000_000
DAY_US = 86_400_000_000
POD_FIELDS = ("pod_frame", "x_m", "y_m", "z_m", "vx_m_s", "vy_m_s", "vz_m_s",
              "mean_frame", *MEAN_FIELDS, "u_rad", "usable")
WEATHER_FIELDS = ("f107_sfu", "f107a_sfu", "f107a_last81_sfu", "ap_daily",
                  "ap_now", "ap_3h", "ap_6h", "ap_9h", "ap_12_to_33h_avg",
                  "ap_36_to_57h_avg")
DENSITY_FIELDS = ("latitude_deg", "longitude_deg", "altitude_m",
                  "rho_l2_kg_m3", "rho_l2_orbitmean_kg_m3")


def create_table(output):
    """Input: output SQLite connection. Output: empty 51-column minute table."""
    pod_types = ", ".join(
        f"{field} {'TEXT' if field.endswith('_frame') else 'INTEGER' if field == 'usable' else 'REAL'}"
        for field in POD_FIELDS
    )
    weather_types = ", ".join(f"{field} REAL" for field in WEATHER_FIELDS)
    density_types = ", ".join(f"{field} REAL" for field in DENSITY_FIELDS)
    output.execute(f"""CREATE TABLE {TABLE} (
        minute_time_us INTEGER PRIMARY KEY, {pod_types},
        sym_h_nt REAL, ae_nt REAL, {weather_types}, {density_types}
    )""")


def minute_query():
    """Input: attached mean/raw tables. Output: SELECT SQL using :start_us and :stop_us."""
    pod_values = ", ".join("COALESCE(p.usable,0)" if field == "usable" else f"p.{field}"
                           for field in POD_FIELDS)
    weather_values = ", ".join(f"w.{field}" for field in WEATHER_FIELDS)
    density_values = ", ".join(f"d.{field}" for field in DENSITY_FIELDS)
    return f"""WITH RECURSIVE minutes(minute_time_us) AS (
            SELECT :start_us UNION ALL SELECT minute_time_us+{MINUTE_US}
            FROM minutes WHERE minute_time_us+{MINUTE_US}<:stop_us
        ), chosen AS (
            SELECT (time_us / {MINUTE_US}) * {MINUTE_US} AS minute_time_us,
                   COALESCE(MIN(CASE WHEN usable=1 THEN time_us END), MIN(time_us)) AS time_us
            FROM mean.swarm_a_mean_features
            WHERE time_us >= :start_us AND time_us < :stop_us
            GROUP BY minute_time_us
        ), density_choice AS (
            SELECT t.minute_time_us, d.time_us,
                   ROW_NUMBER() OVER (
                       PARTITION BY t.minute_time_us
                       ORDER BY ABS(d.time_us-COALESCE(c.time_us,t.minute_time_us)), d.time_us
                   ) AS rank
            FROM minutes AS t
            LEFT JOIN chosen AS c ON c.minute_time_us=t.minute_time_us
            LEFT JOIN raw.swarm_a_density AS d
              ON d.time_us >= t.minute_time_us AND d.time_us < t.minute_time_us + {MINUTE_US}
        )
        SELECT t.minute_time_us, {pod_values}, g.sym_h_nt, g.ae_nt,
               {weather_values}, {density_values}
        FROM minutes AS t
        LEFT JOIN chosen AS c ON c.minute_time_us=t.minute_time_us
        LEFT JOIN mean.swarm_a_mean_features AS p ON p.time_us = c.time_us
        LEFT JOIN raw.geomagnetic AS g ON g.time_us = t.minute_time_us
        LEFT JOIN raw.space_weather AS w
          ON w.time_us = (t.minute_time_us / {WEATHER_SLOT_US}) * {WEATHER_SLOT_US}
        LEFT JOIN density_choice AS dc ON dc.minute_time_us = t.minute_time_us AND dc.rank = 1
        LEFT JOIN raw.swarm_a_density AS d ON d.time_us = dc.time_us
    """


def daily_bounds(bounds):
    """Input: UTC minute-aligned [start,stop). Output: daily {start_us,stop_us} query parameters."""
    start_us, stop_us = bounds
    if start_us >= stop_us or start_us % MINUTE_US or stop_us % MINUTE_US:
        raise ValueError("Bounds must be increasing UTC minute boundaries.")
    for start in range(start_us, stop_us, DAY_US):
        yield {"start_us": start, "stop_us": min(start+DAY_US, stop_us)}


def insert_minutes(output, bounds):
    """Input: attached mean/raw SQLite and UTC bounds. Output: one row per UTC minute."""
    query = f"INSERT INTO {TABLE} " + minute_query()
    count = 0
    for parameters in daily_bounds(bounds):
        output.execute(query, parameters)
        count += output.execute("SELECT changes()").fetchone()[0]
        output.commit()
        if count % 100_000 < 1440:
            print(f"minute rows: {count}", flush=True)
    return count


def validate_minute_pair(output, bounds):
    """Input: attached mean/raw plus built minutes. Output: full key, count and payload check."""
    count = output.execute(f"SELECT count(*) FROM {TABLE}").fetchone()[0]
    expected = (bounds[1]-bounds[0]) // MINUTE_US
    if count != expected:
        raise ValueError(f"Incomplete minute features: {count}/{expected}")
    fields = ("minute_time_us", *POD_FIELDS, "sym_h_nt", "ae_nt", *WEATHER_FIELDS, *DENSITY_FIELDS)
    actual = f"SELECT {', '.join(fields)} FROM {TABLE} "
    actual += "WHERE minute_time_us>=:start_us AND minute_time_us<:stop_us"
    query = "SELECT * FROM (" + minute_query() + ") EXCEPT " + actual + " LIMIT 1"
    for parameters in daily_bounds(bounds):
        if output.execute(query, parameters).fetchone() is not None:
            raise ValueError(f"Minute payload differs from its sources near {parameters['start_us']}.")
    if output.execute("PRAGMA main.quick_check(1)").fetchone()[0] != "ok":
        raise ValueError("Minute features failed SQLite quick_check.")


def validate_mean_source(output, bounds):
    """Input: attached mean/raw SQLite and UTC bounds. Output: reject incomplete or different POD."""
    if output.execute("PRAGMA mean.quick_check(1)").fetchone()[0] != "ok":
        raise ValueError("Mean features failed SQLite quick_check.")
    raw_count = output.execute(
        "SELECT count(*) FROM raw.swarm_a_states WHERE time_us >= ? AND time_us < ?", bounds
    ).fetchone()[0]
    mean_count = output.execute(
        "SELECT count(*) FROM mean.swarm_a_mean_features WHERE time_us >= ? AND time_us < ?",
        bounds,
    ).fetchone()[0]
    state_fields = ("x_m", "y_m", "z_m", "vx_m_s", "vy_m_s", "vz_m_s")
    different = " OR ".join(f"r.{field} IS NOT m.{field}" for field in state_fields)
    mismatch = output.execute(f"""
        SELECT r.time_us FROM raw.swarm_a_states AS r
        LEFT JOIN mean.swarm_a_mean_features AS m ON m.time_us=r.time_us
        WHERE r.time_us >= ? AND r.time_us < ?
          AND (m.time_us IS NULL OR m.pod_frame IS NOT 'ITRF' OR {different})
        ORDER BY r.time_us LIMIT 1
    """, bounds).fetchone()
    if raw_count != mean_count or mismatch is not None:
        raise ValueError("Mean features do not match Phase 0 POD; rebuild mean features first.")
    validate_mean_payload(output, bounds)


def build_minute_features(mean_path, raw_path, target_path, bounds):
    """Input: mean/raw SQLite paths, output path, time bounds. Output: checked row count."""
    mean_path, raw_path, target_path = map(Path, (mean_path, raw_path, target_path))
    for source in (mean_path, raw_path):
        if not source.is_file():
            raise FileNotFoundError(source)
    check_output_path(target_path, [mean_path, raw_path])
    target_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = target_path.with_name(target_path.name + ".building")
    temporary.touch(exist_ok=False)
    try:
        with closing(sqlite3.connect(temporary, uri=True)) as output:
            for name, source in (("mean", mean_path), ("raw", raw_path)):
                uri = source.resolve().as_uri() + "?mode=ro"
                output.execute(f"ATTACH DATABASE ? AS {name}", (uri,))
            validate_mean_source(output, bounds)
            create_table(output)
            count = insert_minutes(output, bounds)
            validate_minute_pair(output, bounds)
            output.commit()
        replace(temporary, target_path)
    finally:
        temporary.unlink(missing_ok=True)
    return count


def publish_features(raw_path, mean_path, minute_path, bounds, recompute=False):
    """Input: raw, formal pair paths, UTC bounds, recompute choice. Output: validated offline pair."""
    raw_path, mean_path, minute_path = map(Path, (raw_path, mean_path, minute_path))
    check_output_path(mean_path, [raw_path, minute_path])
    check_output_path(minute_path, [raw_path, mean_path])
    stages = [path.with_name(path.name+".pending") for path in (mean_path, minute_path)]
    for stage in stages:
        check_output_path(stage, [raw_path, mean_path, minute_path])
        for pending in (stage, stage.with_name(stage.name+".building"),
                        stage.with_name(stage.name+".building-journal")):
            if pending.exists():
                raise FileExistsError(f"Pending build: {pending}. Confirm no builder is running; "
                                      "keep pair offline, remove only this stale build, then retry.")
    try:
        if mean_path.is_file() and not recompute:
            stages[0].parent.mkdir(parents=True, exist_ok=True)
            with mean_path.open("rb") as source, stages[0].open("xb") as target:
                shutil.copyfileobj(source, target, 1024*1024)
        else:
            build_mean_features(raw_path, stages[0], bounds)
        count = build_minute_features(stages[0], raw_path, stages[1], bounds)
        try:
            replace(stages[0], mean_path)
            replace(stages[1], minute_path)
        except OSError as error:
            raise RuntimeError("Pair publication incomplete. Stop reading both files; "
                               "rerun this paired command and validation before reuse.") from error
    finally:
        for stage in stages:
            stage.unlink(missing_ok=True)
    return count


def main():
    """Publish a three-year mean and minute pair."""
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in PERIODS or (len(sys.argv) == 3 and sys.argv[2] != "--recompute"):
        raise ValueError("Usage: python -m phases.phase1.code.prep_orbit_weather_minutes 3y [--recompute]")
    if Path(sys.executable).resolve().parent.parent != Path(".orekitvenv").resolve():
        raise RuntimeError("Use .orekitvenv/Scripts/python.exe for Phase 1 delivery.")
    span, start_us, stop_us = PERIODS[sys.argv[1]]
    mean = Path(f"phases/phase1/data/sqlite/swarm_a_mean_features_{span}.sqlite")
    raw = Path(f"phases/phase0/data/sqlite/swarm_a_raw_{span}.sqlite")
    target = Path(f"phases/phase1/data/sqlite/swarm_a_minute_features_{span}.sqlite")
    print(publish_features(raw, mean, target, (start_us, stop_us), "--recompute" in sys.argv))


if __name__ == "__main__":
    main()
