"""Find each storm's quiet period and its density multiplier, and the quiet density of every storm minute."""

import argparse
import math
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import numpy as np
import pymsis
from astropy import units as u
from astropy.coordinates import EarthLocation

from phases.phase0.code.calculation.density.calc_msis_density import calculate_msis_density
from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase1.code.minute_limits import LIMITS, check_minute_use
from phases.phase2.code.calc_symh_storm_events import find_local_minima, merge_minima
from phases.phase3.code.calc_quiet_period import (
    MIN_OBSERVED_FRACTION, MIN_RUN_MINUTES, NEAR_ZERO_NT, QUIET_SME_MAX_NT, SME_REFERENCE_NT,
    TAU_GRID_HOURS, WARMUP_MINUTES, density_multiplier, quiet_minutes, quiet_runs, run_before,
)


OUTPUT = Path("phases/phase3/data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite")
METHOD = "phase3_quiet_baseline_3y"
# Expected Phase 1 and Phase 2 contracts; build checks them against the SQLite inputs.
PHASE1 = Path("phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite")
PHASE1_METHOD = "phase1_unified_paired_minutes_3y_v2"
PHASE2 = Path("phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite")
PHASE2_METHOD = "phase2_storm_windows_3y"
START_US, STOP_US = 1_688_169_600_000_000, 1_782_864_000_000_000
MINUTE_US = 60_000_000
EVENT_COUNT = 25
QUIET_AP = 4.0
# SME from 2026-04-30 uses few stations, so the quiet search stops there.
SME_SEARCH_STOP_US = next(limit.start_us for limit in LIMITS if limit.name == "sme_few_stations")


def quiet_density_by_minute(db):
    """Evaluate quiet MSIS once for each minute in needed_minutes from Phase 1 position and solar inputs."""
    check_minute_use(("minute_time_us", "pod_frame", "x_m", "y_m", "z_m", "f107_sfu", "f107a_sfu"),
                     START_US, STOP_US)
    rows = db.execute("""
        SELECT p.minute_time_us,p.pod_frame,p.x_m,p.y_m,p.z_m,p.f107_sfu,p.f107a_sfu
        FROM needed_minutes n JOIN p1.swarm_a_minute_features p USING(minute_time_us)
        ORDER BY p.minute_time_us
    """).fetchall()
    if not rows or any(t % MINUTE_US or not START_US <= t < STOP_US for t, *_ in rows):
        raise ValueError("Phase 2 minute labels are empty or out of scope.")

    valid = []
    for time_us, frame, x, y, z, f107, f107a in rows:
        if frame is None or any(value is None or not math.isfinite(value)
                                for value in (x, y, z, f107, f107a)):
            continue
        if frame != "ITRF":
            raise ValueError(f"Expected an ITRF position at minute {time_us}: {frame}")
        if f107 > 0 and f107a > 0:
            valid.append((time_us, x, y, z, f107, f107a))
    if not valid:
        return {}

    xyz = np.array([row[1:4] for row in valid])
    longitude, latitude, altitude = EarthLocation.from_geocentric(
        *xyz.T, unit=u.m,
    ).to_geodetic("WGS84")
    samples, drivers = [], []
    for row, lon, lat, height in zip(
        valid, longitude.deg, latitude.deg, altitude.to_value(u.m), strict=True,
    ):
        if not math.isfinite(height) or height <= 0:
            continue
        time_us, _, _, _, f107, f107a = row
        samples.append({"time_us": time_us, "longitude_deg": lon,
                        "latitude_deg": lat, "altitude_m": height})
        drivers.append({"f107_sfu": f107, "f107a_sfu": f107a,
                        "ap_values": [QUIET_AP] * 7})
    densities = calculate_msis_density(samples, drivers)
    return {sample["time_us"]: density
            for sample, density in zip(samples, densities, strict=True)}


def quiet_period_by_storm(db):
    """Pick for each storm the quiet run that ends closest before its first strong SYM-H minimum."""
    # ap_now is the observed ap of the current 3-hour slot, which is what this rule needs.
    # Phase 1 marks the ap columns only because MSIS used other ap values.
    check_minute_use(("minute_time_us", "sme_nt", "ap_now", "sym_h_nt"), START_US, STOP_US,
                     allowed=("ap_not_msis_input", "sme_few_stations"))
    rows = db.execute("""
        SELECT minute_time_us,sme_nt,ap_now,sym_h_nt FROM p1.swarm_a_minute_features
        ORDER BY minute_time_us
    """).fetchall()
    clock = np.array([row[0] for row in rows], dtype=np.int64)
    if (len(clock) != (STOP_US - START_US) // MINUTE_US or clock[0] != START_US
            or np.any(np.diff(clock) != MINUTE_US)):
        raise ValueError("Phase 1 minute clock is incomplete.")
    sme = np.array([np.nan if row[1] is None else row[1] for row in rows])
    ap = np.array([np.nan if row[2] is None else row[2] for row in rows])
    sme[clock >= SME_SEARCH_STOP_US] = np.nan
    runs = quiet_runs(quiet_minutes(sme, ap))

    minima, _ = merge_minima(find_local_minima((row[0], row[3], None, None) for row in rows))
    storms = [storm for (storm,) in db.execute("SELECT storm_id FROM p2.storm_window ORDER BY storm_id")]
    first_minimum = {}
    for minimum in minima:
        storm, time_us = minimum.get("storm_id"), minimum["minimum_time_us"]
        if storm in storms:
            first_minimum[storm] = min(first_minimum.get(storm, time_us), time_us)
    if sorted(first_minimum) != storms:
        raise ValueError("Phase 2 storms differ from the storms of the Phase 1 SYM-H minima.")

    periods = {}
    for storm in storms:
        run = run_before(runs, (first_minimum[storm] - START_US) // MINUTE_US)
        if run is None:
            raise ValueError(f"No quiet period before {storm}.")
        periods[storm] = tuple(START_US + index * MINUTE_US for index in run)
    return periods


def create_needed_minutes(db, periods):
    """List every storm minute and quiet-period minute that needs a quiet density."""
    db.execute("CREATE TEMP TABLE needed_minutes (minute_time_us INTEGER PRIMARY KEY)")
    db.execute("INSERT INTO needed_minutes SELECT DISTINCT minute_time_us FROM event_minutes")
    for start, stop in set(periods.values()):
        db.executemany("INSERT OR IGNORE INTO needed_minutes VALUES (?)",
                       ((time_us,) for time_us in range(start, stop, MINUTE_US)))


def insert_quiet_density(db, quiet_by_minute):
    """Write the quiet density of every Phase 2 storm minute."""
    db.execute("""CREATE TABLE quiet_density (
        storm_id TEXT NOT NULL, minute_time_us INTEGER NOT NULL,
        rho_msis_quiet_kg_m3 REAL CHECK(rho_msis_quiet_kg_m3 > 0),
        PRIMARY KEY(storm_id,minute_time_us)
    ) WITHOUT ROWID""")
    rows = db.execute("SELECT storm_id,minute_time_us FROM event_minutes ORDER BY storm_id,minute_time_us")
    db.executemany("INSERT INTO quiet_density VALUES (?,?,?)",
                   ((storm, time_us, quiet_by_minute.get(time_us)) for storm, time_us in rows))


def insert_quiet_r(db, periods, quiet_by_minute):
    """Write each storm's quiet period and the median observed/quiet density ratio inside it."""
    check_minute_use(("minute_time_us", "rho_l2_kg_m3"), START_US, STOP_US)
    db.execute(f"""CREATE TABLE quiet_r (
        storm_id TEXT PRIMARY KEY NOT NULL,
        quiet_start_time_us INTEGER NOT NULL, quiet_end_time_us INTEGER NOT NULL,
        quiet_minute_count INTEGER NOT NULL,
        density_multiplier REAL CHECK(density_multiplier > 0),
        CHECK(quiet_end_time_us - quiet_start_time_us >= {MIN_RUN_MINUTES * MINUTE_US})
    ) WITHOUT ROWID""")
    for storm, (start, stop) in periods.items():
        rows = db.execute("""
            SELECT minute_time_us,rho_l2_kg_m3 FROM p1.swarm_a_minute_features
            WHERE minute_time_us>=? AND minute_time_us<? ORDER BY minute_time_us
        """, (start, stop)).fetchall()
        observed = [np.nan if l2 is None else l2 for _, l2 in rows]
        quiet = [quiet_by_minute.get(time_us, np.nan) for time_us, _ in rows]
        multiplier, count = density_multiplier(observed, quiet, (stop - start) // MINUTE_US)
        db.execute("INSERT INTO quiet_r VALUES (?,?,?,?,?)", (storm, start, stop, count, multiplier))


def validate_output(db):
    """Check every event window, minute grid, the 25 quiet periods and the new SQLite."""
    rows = db.execute("""
        SELECT e.storm_id,e.start_time_us,e.end_time_us,
               count(m.minute_time_us),min(m.minute_time_us),max(m.minute_time_us)
        FROM p2.storm_window e LEFT JOIN quiet_density m USING(storm_id)
        GROUP BY e.storm_id
    """).fetchall()
    if len(rows) != EVENT_COUNT:
        raise ValueError(f"Expected {EVENT_COUNT} Phase 2 events.")
    for storm, start, stop, count, first, last in rows:
        if (start is None or stop is None or start >= stop or
                (count, first, last) != ((stop - start) // MINUTE_US, start, stop - MINUTE_US)):
            raise ValueError(f"Incomplete minute window for {storm}.")
    if db.execute("""
        SELECT 1 FROM quiet_density m LEFT JOIN p2.storm_window e USING(storm_id)
        WHERE e.storm_id IS NULL OR m.minute_time_us % 60000000 <> 0 LIMIT 1
    """).fetchone():
        raise ValueError("Unexpected event or unaligned minute.")
    if db.execute("SELECT count(*) FROM quiet_r JOIN p2.storm_window USING(storm_id)").fetchone()[0] != EVENT_COUNT:
        raise ValueError("Every Phase 2 storm needs one quiet period.")
    if db.execute("PRAGMA main.integrity_check").fetchone()[0] != "ok":
        raise ValueError("Phase 3 SQLite failed integrity check.")
    return db.execute("""
        SELECT (SELECT count(*) FROM quiet_density),
               (SELECT count(rho_msis_quiet_kg_m3) FROM quiet_density),
               (SELECT count(density_multiplier) FROM quiet_r)
    """).fetchone()


def build(output, phase1=PHASE1, phase2=PHASE2):
    """Replace the output with a validated three-year product."""
    sources = {"phase1": Path(phase1), "phase2": Path(phase2)}
    if any(Path(output).resolve() == path.resolve() for path in sources.values()):
        raise ValueError("Output would replace its source.")
    hashes = {name: sha256_file(path) for name, path in sources.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix=output.stem + ".", suffix=".building", dir=output.parent)
    os.close(handle)
    temporary = Path(name)
    try:
        with closing(sqlite3.connect(temporary, uri=True)) as db:
            for alias, path in (("p1", sources["phase1"]), ("p2", sources["phase2"])):
                db.execute(f"ATTACH DATABASE ? AS {alias}", (path.resolve().as_uri() + "?mode=ro",))
            p1 = dict(db.execute("SELECT name,value FROM p1.feature_metadata"))
            p2 = dict(db.execute("SELECT name,value FROM p2.analysis_metadata"))
            if (p1.get("method_version") != PHASE1_METHOD or
                    p2.get("method_version") != PHASE2_METHOD or
                    p2.get("phase1_minute_sha256") != hashes["phase1"]):
                raise ValueError("Input release or source fingerprint differs from the Phase 1/2 contract.")
            create_event_minutes_view(db)
            periods = quiet_period_by_storm(db)
            create_needed_minutes(db, periods)
            quiet = quiet_density_by_minute(db)
            insert_quiet_density(db, quiet)
            insert_quiet_r(db, periods, quiet)
            db.execute("CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY,value TEXT NOT NULL)")
            metadata = {
                "method_version": METHOD, "quiet_ap": str(QUIET_AP), "msis_version": "2.0",
                "pymsis_version": pymsis.__version__,
                "quiet_position": "Phase 1 representative ITRF POD position converted to WGS84",
                "quiet_solar": "Phase 1 f107_sfu and f107a_sfu at the minute label",
                "quiet_period_ap": "Phase 1 ap_now (observed ap of the current 3-hour slot)",
                "quiet_period_sme_max_nt": str(QUIET_SME_MAX_NT),
                "sme_reference_nt": str(SME_REFERENCE_NT),
                "quiet_period_near_zero_nt": str(NEAR_ZERO_NT),
                "quiet_period_tau_hours": f"{TAU_GRID_HOURS[0]:g} to {TAU_GRID_HOURS[-1]:g} step 0.25",
                "sme_warmup_minutes": str(WARMUP_MINUTES),
                "quiet_period_min_minutes": str(MIN_RUN_MINUTES),
                "quiet_period_min_observed_fraction": str(MIN_OBSERVED_FRACTION),
                "quiet_period_anchor": "first SYM-H < -100 nT minimum of the storm (Phase 2 rules)",
                "sme_search_stop_time_us": str(SME_SEARCH_STOP_US),
                **{name + "_sha256": digest for name, digest in hashes.items()},
            }
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", metadata.items())
            counts = validate_output(db)
            db.commit()
        if any(sha256_file(path) != hashes[name] for name, path in sources.items()):
            raise ValueError("An input changed during the build.")
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return counts


def create_event_minutes_view(db):
    """Join the Phase 1 clock to inclusive-start, exclusive-end Phase 2 windows."""
    db.execute("""
        CREATE TEMP VIEW event_minutes AS
        SELECT e.storm_id,p.*
        FROM p2.storm_window e CROSS JOIN p1.swarm_a_minute_features p
        WHERE p.minute_time_us>=e.start_time_us AND p.minute_time_us<e.end_time_us
    """)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--phase1", type=Path, default=PHASE1)
    parser.add_argument("--phase2", type=Path, default=PHASE2)
    args = parser.parse_args()
    minutes, quiet, multipliers = build(args.output, args.phase1, args.phase2)
    print(f"{args.output}: {minutes} storm minutes, {quiet} quiet densities, {multipliers} quiet R")


if __name__ == "__main__":
    main()
