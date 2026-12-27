"""Build the Phase 7 minute table: Phase 0 and Phase 1 code, run on each Phase 7 data segment.

Run from the project root (heavy: Orekit and MSIS for 1,008 days):
.\\.orekitvenv\\Scripts\\python.exe -B -m phases.phase7.code.prep_phase7_minutes
Finished segments stay in data/sqlite/segments/ until the merge, so a stopped run can resume.
"""

import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from phases.phase0.code.data.database.prep_driver_database import write_driver_database
from phases.phase0.code.data.database.prep_raw_database import write_sqlite_database
from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase1.code.prep_analysis_minutes import build_environment, build_features
from phases.phase1.code.prep_orbit_weather_minutes import build_minute_features
from phases.phase7.code.calc_phase7_segments import segments, utc_us
from phases.phase7.code.down_phase7_sources import OUTPUT as RAW_FOLDER, phase7_storms

SQLITE = Path("phases/phase7/data/sqlite")
RAW = SQLITE / "swarm_a_phase7_raw_2014_2023.sqlite"
WORK = SQLITE / "segments"
OUTPUT = SQLITE / "swarm_a_phase7_minutes_2014_2023.sqlite"
GEOMAGNETIC = RAW_FOLDER / "geomagnetic"
MEAN_SOURCE = Path("../science_project_3y_12y/phases/phase1/data/sqlite/swarm_a_mean_features_2014_2026.sqlite")
METHOD = "phase7_segment_minutes"


def segment_bounds() -> list[tuple[int, int]]:
    """Output: [start_us, stop_us) of each Phase 7 data segment, from the copied SYM-H."""
    return [(utc_us(first), utc_us(stop)) for first, stop in segments(phase7_storms(RAW_FOLDER))]


def build_raw(bounds: list[tuple[int, int]]) -> None:
    """Build one Phase 0 raw SQLite over the whole span; days outside the segments have no POD or L2."""
    write_sqlite_database(RAW, RAW_FOLDER / "swarm_a_pod" / "manifest_swarm_a_pod.json",
                          RAW_FOLDER / "space_weather" / "SW-All.csv", GEOMAGNETIC / "manifest_geomagnetic.json",
                          (bounds[0][0], bounds[-1][1]), RAW_FOLDER / "swarm_density_pod" / "manifest_dnsapod.json")


def copy_mean(target: Path, bounds: tuple[int, int]) -> None:
    """Copy the ten-second mean orbit rows of [start, stop) from the twelve-year mean SQLite, only at
    the Phase 7 POD times (the last 20 s of a segment sit in a POD file that was not copied).
    Those rows equal the three-year Phase 1 mean rows, and Phase 1 checks them against Phase 0 POD."""
    with closing(sqlite3.connect(target.resolve().as_uri(), uri=True)) as db:
        db.execute("ATTACH DATABASE ? AS source", (MEAN_SOURCE.resolve().as_uri() + "?mode=ro",))
        db.execute("ATTACH DATABASE ? AS raw", (RAW.resolve().as_uri() + "?mode=ro",))
        (schema,) = db.execute("SELECT sql FROM source.sqlite_master WHERE name='swarm_a_mean_features'").fetchone()
        db.execute(schema)
        db.execute("INSERT INTO swarm_a_mean_features SELECT m.* FROM source.swarm_a_mean_features m"
                   " JOIN raw.swarm_a_states r USING(time_us)"
                   " WHERE m.time_us>=? AND m.time_us<? ORDER BY m.time_us", bounds)
        db.commit()


def build_segment(index: int, bounds: tuple[int, int], work: Path = WORK) -> Path:
    """Run Phase 0 drivers and the Phase 1 builds for one segment. Output: segment minute SQLite."""
    target = work / f"segment_{index:02d}.sqlite"
    if target.exists():
        return target
    with tempfile.TemporaryDirectory(prefix=".phase7_segment_", dir=work) as folder:
        folder = Path(folder)
        drivers, mean = folder / "drivers.sqlite", folder / "mean.sqlite"
        base, environment = folder / "orbit_weather.sqlite", folder / "environment.sqlite"
        write_driver_database(drivers, RAW_FOLDER / "sme" / "manifest_sme.json",
                              GEOMAGNETIC / "gfz_ap_2014-07-01_2026-06-30.json",
                              RAW_FOLDER / "space_weather" / "SW-All.csv", bounds)
        copy_mean(mean, bounds)
        build_minute_features(mean, RAW, base, bounds)
        build_environment(environment, RAW, drivers, bounds)
        build_features(target, base, environment, bounds)
    return target


def merge(parts: list[Path], bounds: list[tuple[int, int]]) -> None:
    """Copy every segment table into one SQLite with a segment table; replace OUTPUT when checked."""
    handle, name = tempfile.mkstemp(prefix=OUTPUT.stem + ".", suffix=".building", dir=SQLITE)
    os.close(handle)
    temporary = Path(name)
    try:
        with closing(sqlite3.connect(temporary.resolve().as_uri(), uri=True)) as db:
            db.execute("ATTACH DATABASE ? AS part", (parts[0].resolve().as_uri() + "?mode=ro",))
            schema = db.execute("SELECT sql FROM part.sqlite_master WHERE name='swarm_a_minute_features'").fetchone()
            phase1_metadata = dict(db.execute("SELECT name,value FROM part.feature_metadata"))
            db.execute("DETACH DATABASE part")
            db.execute(schema[0])
            db.execute("CREATE TABLE segment (segment_id INTEGER PRIMARY KEY, start_time_us INTEGER NOT NULL,"
                       " stop_time_us INTEGER NOT NULL)")
            db.execute("CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL)")
            for index, (part, (start, stop)) in enumerate(zip(parts, bounds)):
                db.execute("ATTACH DATABASE ? AS part", (part.resolve().as_uri() + "?mode=ro",))
                db.execute("INSERT INTO swarm_a_minute_features SELECT * FROM part.swarm_a_minute_features")
                db.execute("INSERT INTO segment VALUES (?,?,?)", (index, start, stop))
                db.commit()
                db.execute("DETACH DATABASE part")
            expected = sum((stop - start) // 60_000_000 for start, stop in bounds)
            if db.execute("SELECT count(*) FROM swarm_a_minute_features").fetchone()[0] != expected:
                raise ValueError("Merged minute count differs from the segment clocks.")
            metadata = {"method_version": METHOD, "phase1_method_version": phase1_metadata.get("method_version", ""),
                        "segments": str(len(bounds)), "minutes": str(expected), "raw_sha256": sha256_file(RAW),
                        "source": "science_project_3y_12y phase0 raw files, copied with SHA-256 manifests"}
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", metadata.items())
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Merged SQLite integrity failed.")
        os.replace(temporary, OUTPUT)
    finally:
        temporary.unlink(missing_ok=True)


def main() -> None:
    bounds = segment_bounds()
    WORK.mkdir(parents=True, exist_ok=True)
    if not RAW.exists():
        print(build_raw(bounds) or "raw done", flush=True)
    parts = []
    for index, segment in enumerate(bounds):
        parts.append(build_segment(index, segment))
        print(f"segment {index + 1}/{len(bounds)} done", flush=True)
    merge(parts, bounds)
    for part in parts:
        part.unlink()
    WORK.rmdir()
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
