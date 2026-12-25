"""Release one-minute storm densities from the current three-year SQLite chain."""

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
from phases.phase1.code.minute_limits import check_minute_use
from phases.phase3.code.calc_sme_filter_and_orbit_average import filtered_sme


OUTPUT = Path("phases/phase3/data/sqlite/swarm_a_phase3_minute_density_2023_2026.sqlite")
METHOD = "phase3_minute_pod_quiet_3y"
# Expected Phase 1 and Phase 2 contracts; build checks them against the SQLite inputs.
PHASE1 = Path("phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite")
PHASE1_METHOD = "phase1_unified_paired_minutes_3y_v2"
PHASE2 = Path("phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite")
PHASE2_METHOD = "phase2_storm_windows_3y"
START_US, STOP_US = 1_688_169_600_000_000, 1_782_864_000_000_000
MINUTE_US = 60_000_000
EVENT_COUNT = 25
QUIET_AP = 4.0
TAU_HOURS = 4.65
SME_REFERENCE_NT = 65.0
WARMUP_MINUTES = 3 * 1440


def quiet_density_by_minute(db):
    """Evaluate quiet MSIS once per minute using Phase 1 position and solar inputs."""
    check_minute_use(("minute_time_us", "pod_frame", "x_m", "y_m", "z_m", "f107_sfu", "f107a_sfu"),
                     START_US, STOP_US)
    rows = db.execute("""
        SELECT DISTINCT minute_time_us,pod_frame,x_m,y_m,z_m,f107_sfu,f107a_sfu
        FROM event_minutes ORDER BY minute_time_us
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


def load_sme_response(db):
    """Filter the full clock and keep gaps and each segment's warm-up invalid."""
    # The SME filter only runs forward, and every storm window ends before 2026-04-30,
    # so the few-station SME at the end never reaches a storm minute.
    check_minute_use(("minute_time_us", "sme_nt"), START_US, STOP_US, allowed=("sme_few_stations",))
    rows = db.execute("""
        SELECT minute_time_us,sme_nt FROM p1.swarm_a_minute_features ORDER BY minute_time_us
    """)
    sme = np.empty((STOP_US - START_US) // MINUTE_US)
    count = 0
    for time_us, value in rows:
        if count >= len(sme) or time_us != START_US + count * MINUTE_US:
            raise ValueError("Phase 1 minute clock is incomplete.")
        sme[count] = np.nan if value is None else value
        count += 1
    if count != len(sme):
        raise ValueError("Phase 1 minute clock is incomplete.")
    response = np.full_like(sme, np.nan)
    edges = np.flatnonzero(np.diff(np.r_[False, np.isfinite(sme), False]))
    for start, stop in zip(edges[::2], edges[1::2], strict=True):
        if stop - start > WARMUP_MINUTES:
            filtered = filtered_sme(sme[start:stop], TAU_HOURS) - SME_REFERENCE_NT
            response[start + WARMUP_MINUTES:stop] = filtered[WARMUP_MINUTES:]
    return response


def insert_minutes(db, quiet_by_minute, response):
    """Write Phase 1 densities and quiet values inside Phase 2 windows."""
    check_minute_use(("minute_time_us", "rho_l2_kg_m3", "rho_msis_kg_m3", "paired_sample_count"),
                     START_US, STOP_US)
    db.execute("""CREATE TABLE phase3_minute_density (
        storm_id TEXT NOT NULL, minute_time_us INTEGER NOT NULL,
        sme_response_nt REAL, rho_l2_kg_m3 REAL, rho_msis_kg_m3 REAL,
        rho_msis_quiet_kg_m3 REAL, paired_sample_count INTEGER NOT NULL,
        PRIMARY KEY(storm_id,minute_time_us)
    ) WITHOUT ROWID""")
    rows = db.execute("""
        SELECT storm_id,minute_time_us,rho_l2_kg_m3,rho_msis_kg_m3,paired_sample_count
        FROM event_minutes ORDER BY storm_id,minute_time_us
    """)

    def output_rows():
        for storm, time_us, l2, full, count in rows:
            if count not in (0, 1, 2):
                raise ValueError(f"Invalid Phase 1 pair count at {storm}:{time_us}.")
            if count:
                if not all(value is not None and math.isfinite(value) and value > 0
                           for value in (l2, full)):
                    raise ValueError(f"Invalid paired density at {storm}:{time_us}.")
            elif l2 is not None or full is not None:
                raise ValueError(f"Unexpected unpaired density at {storm}:{time_us}.")
            h = response[(time_us - START_US) // MINUTE_US]
            yield (storm, time_us, float(h) if np.isfinite(h) else None, l2, full,
                   quiet_by_minute.get(time_us), count)

    db.executemany("INSERT INTO phase3_minute_density VALUES (?,?,?,?,?,?,?)", output_rows())


def validate_output(db):
    """Check every event window, minute grid and the new SQLite."""
    rows = db.execute("""
        SELECT e.storm_id,e.start_time_us,e.end_time_us,
               count(m.minute_time_us),min(m.minute_time_us),max(m.minute_time_us)
        FROM p2.storm_window e LEFT JOIN phase3_minute_density m USING(storm_id)
        GROUP BY e.storm_id
    """).fetchall()
    if len(rows) != EVENT_COUNT:
        raise ValueError(f"Expected {EVENT_COUNT} Phase 2 events.")
    for storm, start, stop, count, first, last in rows:
        if (start is None or stop is None or start >= stop or
                (count, first, last) != ((stop - start) // MINUTE_US, start, stop - MINUTE_US)):
            raise ValueError(f"Incomplete minute window for {storm}.")
    if db.execute("""
        SELECT 1 FROM phase3_minute_density m LEFT JOIN p2.storm_window e USING(storm_id)
        WHERE e.storm_id IS NULL OR m.minute_time_us % 60000000 <> 0 LIMIT 1
    """).fetchone():
        raise ValueError("Unexpected event or unaligned minute.")
    if db.execute("PRAGMA main.integrity_check").fetchone()[0] != "ok":
        raise ValueError("Phase 3 SQLite failed integrity check.")
    return db.execute("""
        SELECT count(*),count(rho_msis_quiet_kg_m3),count(sme_response_nt)
        FROM phase3_minute_density
    """).fetchone()


def build(output, phase1=PHASE1, phase2=PHASE2):
    """Build and validate a separate three-year product before publication."""
    if output.exists():
        raise FileExistsError(output)
    sources = {"phase1": Path(phase1), "phase2": Path(phase2)}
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
            response = load_sme_response(db)
            quiet = quiet_density_by_minute(db)
            insert_minutes(db, quiet, response)
            db.execute("CREATE TABLE phase3_metadata (name TEXT PRIMARY KEY,value TEXT NOT NULL)")
            metadata = {
                "method_version": METHOD, "quiet_ap": str(QUIET_AP), "msis_version": "2.0",
                "pymsis_version": pymsis.__version__,
                "density_support": "L2/full: Phase 1 minute pairs; quiet: one model value per UTC minute",
                "quiet_position": "Phase 1 representative ITRF POD position converted to WGS84",
                "quiet_solar": "Phase 1 f107_sfu and f107a_sfu at the minute label",
                "sme_tau_hours": str(TAU_HOURS), "sme_reference_nt": str(SME_REFERENCE_NT),
                "sme_warmup_minutes_per_segment": str(WARMUP_MINUTES),
                **{name + "_sha256": digest for name, digest in hashes.items()},
            }
            db.executemany("INSERT INTO phase3_metadata VALUES (?,?)", metadata.items())
            counts = validate_output(db)
            db.commit()
        if any(sha256_file(path) != hashes[name] for name, path in sources.items()):
            raise ValueError("An input changed during the build.")
        # Windows rename and POSIX link both reject an existing destination.
        if os.name == "nt":
            temporary.rename(output)
        else:
            os.link(temporary, output)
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
    minutes, quiet, response = build(args.output, args.phase1, args.phase2)
    print(f"{args.output}: {minutes} rows, {quiet} quiet densities, {response} SME responses")


if __name__ == "__main__":
    main()
