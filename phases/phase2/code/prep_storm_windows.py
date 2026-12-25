"""Release the three-year storm windows from the Phase 1 minute clock."""

import argparse
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase1.code.minute_limits import check_minute_use
from phases.phase2.code.calc_symh_storm_events import find_local_minima, merge_minima
from phases.phase2.code.calc_storm_window import (
    FETCH_AFTER_US, FETCH_BEFORE_US, ONSET_LEVEL_NT, PHASE_ORBITS_AFTER, PHASE_ORBITS_BEFORE,
    RECOVERY_HOLD_MINUTES, onset_window, storm_window,
)


METHOD = "phase2_storm_windows_3y"
OUTPUT = Path("phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite")
EVENT_COUNT = 25
# Expected Phase 1 contract; build_storm_windows checks it against the SQLite.
PHASE1 = Path("phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite")
PHASE1_METHOD = "phase1_unified_paired_minutes_3y_v2"
START_US, STOP_US = 1_688_169_600_000_000, 1_782_864_000_000_000
MINUTE_US = 60_000_000


WINDOW_TABLES = ("storm_window", "storm_window_onset")


def create_tables(db):
    """Create one window table per method with the same columns, and the metadata table."""
    for table in WINDOW_TABLES:
        db.execute(f"""
            CREATE TABLE {table} (
                storm_id TEXT PRIMARY KEY NOT NULL,
                start_time_us INTEGER NOT NULL CHECK(start_time_us % {MINUTE_US} = 0),
                end_time_us INTEGER NOT NULL CHECK(end_time_us % {MINUTE_US} = 0),
                CHECK(start_time_us >= {START_US} AND end_time_us <= {STOP_US}
                      AND start_time_us < end_time_us)
            ) WITHOUT ROWID""")
    db.execute("CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL)")


def insert_windows(db):
    """Select magnetic storms and write both window methods for each storm."""
    check_minute_use(("minute_time_us", "sym_h_nt", "usable", "u_rad"), START_US, STOP_US)
    rows = db.execute("""
        SELECT minute_time_us,sym_h_nt,NULL,NULL
        FROM minute.swarm_a_minute_features ORDER BY minute_time_us
    """).fetchall()
    if any(row[1] is None for row in rows):
        raise ValueError("Phase 1 SYM-H has missing minutes.")
    times, symh = [row[0] for row in rows], [row[1] for row in rows]
    _, events = merge_minima(find_local_minima(rows))
    if len(events) != EVENT_COUNT:
        raise ValueError(f"Expected {EVENT_COUNT} storms, found {len(events)}.")
    for event in events:
        t0 = event["t0_time_us"]
        rows = db.execute("""
            SELECT minute_time_us,usable,u_rad FROM minute.swarm_a_minute_features
            WHERE minute_time_us BETWEEN ? AND ? ORDER BY minute_time_us
        """, (t0 - FETCH_BEFORE_US, t0 + FETCH_AFTER_US))
        window = storm_window(rows, t0)
        if window is None:
            raise ValueError(f"No complete minute window for {event['storm_id']}.")
        db.execute("INSERT INTO storm_window VALUES (?,?,?)", (event["storm_id"], *window))
        onset = onset_window(times, symh, t0)
        if onset is None:
            raise ValueError(f"No onset or recovery inside the scope for {event['storm_id']}.")
        unusable = db.execute("""
            SELECT count(*) FROM minute.swarm_a_minute_features
            WHERE minute_time_us>=? AND minute_time_us<? AND usable<>1
        """, onset).fetchone()[0]
        if unusable:
            raise ValueError(f"Onset window has unusable minutes for {event['storm_id']}.")
        db.execute("INSERT INTO storm_window_onset VALUES (?,?,?)", (event["storm_id"], *onset))


def build_storm_windows(output=OUTPUT, phase1=PHASE1):
    """Build the window handoff from the read-only Phase 1 release and replace the old file."""
    output, phase1 = Path(output), Path(phase1)
    if output.resolve() == phase1.resolve():
        raise ValueError("Output would replace its source.")
    source_hash = sha256_file(phase1)
    output.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix=output.stem + ".", suffix=".building", dir=output.parent)
    os.close(handle)
    temporary = Path(name)
    try:
        with closing(sqlite3.connect(temporary, uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("ATTACH DATABASE ? AS minute", (phase1.resolve().as_uri() + "?mode=ro",))
            metadata = dict(db.execute("SELECT name,value FROM minute.feature_metadata"))
            if metadata.get("method_version") != PHASE1_METHOD:
                raise ValueError("Unsupported Phase 1 minute method.")
            clock = db.execute("SELECT count(*),min(minute_time_us),max(minute_time_us) "
                               "FROM minute.swarm_a_minute_features").fetchone()
            if tuple(clock) != ((STOP_US - START_US) // MINUTE_US, START_US, STOP_US - MINUTE_US):
                raise ValueError("Phase 1 minute clock differs from the expected scope.")
            create_tables(db)
            insert_windows(db)
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", (
                ("method_version", METHOD),
                ("phase1_minute_sha256", source_hash),
                ("storm_window_orbits_before_after", f"{PHASE_ORBITS_BEFORE},{PHASE_ORBITS_AFTER}"),
                ("storm_window_onset_level_nt", str(ONSET_LEVEL_NT)),
                ("storm_window_onset_recovery_hold_minutes", str(RECOVERY_HOLD_MINUTES)),
            ))
            if db.execute("PRAGMA main.quick_check(1)").fetchone()[0] != "ok":
                raise ValueError("Phase 2 SQLite integrity check failed.")
            db.commit()
        if sha256_file(phase1) != source_hash:
            raise ValueError("Phase 1 changed during calculation.")
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return {"events": EVENT_COUNT}



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--phase1", type=Path, default=PHASE1)
    args = parser.parse_args()
    print(build_storm_windows(args.output, args.phase1))


if __name__ == "__main__":
    main()
