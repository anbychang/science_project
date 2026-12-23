"""Release the three-year storm windows from the Phase 1 minute clock."""

import argparse
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase1.code.prep_analysis_inputs import (
    MINUTE_US, OUTPUT as MINUTE, START_US, STOP_US, UNIFIED_METHOD,
)
from phases.phase2.code.calc_storm_phase import storm_window
from phases.phase2.code.prep_22_storm_event import find_local_minima, merge_minima
from phases.phase2.code.prep_23_t0_phase_window import FETCH_BEFORE_US, FETCH_AFTER_US


METHOD = "phase2_storm_windows_3y"
OUTPUT = Path("phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite")
EVENT_COUNT = 25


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
    rows = db.execute("""
        SELECT minute_time_us,sym_h_nt,NULL,NULL
        FROM minute.swarm_a_minute_features ORDER BY minute_time_us
    """)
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
        start, stop = window
        db.execute("INSERT INTO storm_window VALUES (?,?,?)", (event["storm_id"], start, stop))


def build_analysis(output=OUTPUT):
    """Build the window handoff from the read-only Phase 1 release."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    source_hash = sha256_file(MINUTE)
    output.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix=output.stem + ".", suffix=".building", dir=output.parent)
    os.close(handle)
    temporary = Path(name)
    try:
        with closing(sqlite3.connect(temporary, uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("ATTACH DATABASE ? AS minute", (MINUTE.resolve().as_uri() + "?mode=ro",))
            metadata = dict(db.execute("SELECT name,value FROM minute.feature_metadata"))
            if metadata.get("method_version") != UNIFIED_METHOD:
                raise ValueError("Unsupported Phase 1 minute method.")
            create_tables(db)
            insert_windows(db)
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", (
                ("method_version", METHOD),
                ("phase1_minute_sha256", source_hash),
            ))
            if db.execute("PRAGMA main.quick_check(1)").fetchone()[0] != "ok":
                raise ValueError("Phase 2 SQLite integrity check failed.")
            db.commit()
        if sha256_file(MINUTE) != source_hash:
            raise ValueError("Phase 1 changed during calculation.")
        if os.name == "nt":
            temporary.rename(output)
        else:
            os.link(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return {"events": EVENT_COUNT}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    print(build_analysis(parser.parse_args().output))


if __name__ == "__main__":
    main()
