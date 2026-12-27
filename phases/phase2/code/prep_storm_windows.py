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
from phases.phase2.code.calc_storm_window import FETCH_AFTER_US, FETCH_BEFORE_US, storm_window


METHOD = "phase2_storm_windows_3y"
OUTPUT = Path("phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite")
EVENT_COUNT = 25
# Expected Phase 1 contract; build_storm_windows checks it against the SQLite.
PHASE1 = Path("phases/phase1/data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite")
PHASE1_METHOD = "phase1_unified_paired_minutes_3y_v2"
START_US, STOP_US = 1_688_169_600_000_000, 1_782_864_000_000_000  # three years; Phase 1 holds more
MINUTE_US = 60_000_000


def create_tables(db):
    db.executescript(f"""
        CREATE TABLE storm_window (
            storm_id TEXT PRIMARY KEY NOT NULL,
            start_time_us INTEGER NOT NULL CHECK(start_time_us % {MINUTE_US} = 0),
            end_time_us INTEGER NOT NULL CHECK(end_time_us % {MINUTE_US} = 0),
            CHECK(start_time_us >= {START_US} AND end_time_us <= {STOP_US}
                  AND start_time_us < end_time_us)
        ) WITHOUT ROWID;
        CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL);
    """)


def insert_windows(db):
    """Select magnetic storms and write their complete orbital minute windows."""
    check_minute_use(("minute_time_us", "sym_h_nt", "usable", "u_rad"), START_US, STOP_US)
    rows = db.execute("""
        SELECT minute_time_us,sym_h_nt,NULL,NULL
        FROM minute.swarm_a_minute_features WHERE minute_time_us >= ? AND minute_time_us < ?
        ORDER BY minute_time_us
    """, (START_US, STOP_US))
    _, events = merge_minima(find_local_minima(rows))
    if len(events) != EVENT_COUNT:
        raise ValueError(f"Expected {EVENT_COUNT} storms, found {len(events)}.")
    for event in events:
        t0 = event["t0_time_us"]
        rows = db.execute("""
            SELECT minute_time_us,usable,u_rad FROM minute.swarm_a_minute_features
            WHERE minute_time_us BETWEEN ? AND ? AND minute_time_us >= ? AND minute_time_us < ?
            ORDER BY minute_time_us
        """, (t0 - FETCH_BEFORE_US, t0 + FETCH_AFTER_US, START_US, STOP_US))
        window = storm_window(rows, t0)
        if window is None:
            raise ValueError(f"No complete minute window for {event['storm_id']}.")
        db.execute("INSERT INTO storm_window VALUES (?,?,?)", (event["storm_id"], *window))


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
                               "FROM minute.swarm_a_minute_features WHERE minute_time_us >= ? AND minute_time_us < ?",
                               (START_US, STOP_US)).fetchone()
            if tuple(clock) != ((STOP_US - START_US) // MINUTE_US, START_US, STOP_US - MINUTE_US):
                raise ValueError("Phase 1 minute clock differs from the expected scope.")
            create_tables(db)
            insert_windows(db)
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", (
                ("method_version", METHOD),
                ("phase1_minute_sha256", source_hash),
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
