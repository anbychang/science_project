"""Save the orbit-phase SME response of every storm minute for 41 response times."""

import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import numpy as np

from load_orbit_phase_inputs import load_orbit_phase_inputs, phase_response
from phases.phase3.code.calc_sme_filter_and_orbit_average import sme_response


OUTPUT = Path(
    "phases/phase4-a/data/sqlite/swarm_a_phase3_h_tau_phase.sqlite"
)
TAU_STEPS = 41


def insert_event(database: sqlite3.Connection, event: dict) -> None:
    """Input: Phase 3 connection and prepared event. Output: inserted keyed rows."""
    support = event["support"]
    response_names = list(event["columns"])
    field_count = 9 + len(response_names)
    statement = ("INSERT INTO phase3_h_tau_minute VALUES ("
                 + ",".join("?" for _ in range(field_count)) + ")")
    rows = (
        (event["storm_id"], int(event["time_us"][index]),
         float(event["u_rel_rad"][index]), int(event["pair_count"][index]),
         int(support["expected"][index]), int(support["paired"][index]),
         float(support["coverage"][index]), int(support["valid"][index]),
         *(float(event["columns"][name][index])
           if np.isfinite(event["columns"][name][index]) else None
           for name in response_names),
         "phase3_h_tau_phase_v1")
        for index in range(len(event["time_us"]))
    )
    database.executemany(statement, rows)


def save_results(events: list[dict]) -> None:
    """Input: [prepared event with 41 response columns]. Output: SQLite and QC table."""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary_name = tempfile.mkstemp(
        prefix="h_tau_phase_3y.", suffix=".building", dir=OUTPUT.parent
    )
    os.close(handle)
    temporary = Path(temporary_name)
    qc_rows = []
    try:
        with closing(sqlite3.connect(temporary)) as database:
            response_names = list(events[0]["columns"])
            response_fields = ",".join(f"{name} REAL" for name in response_names)
            database.execute(f"""
                CREATE TABLE phase3_h_tau_minute (
                    storm_id TEXT NOT NULL,
                    time_us INTEGER NOT NULL,
                    u_rel_rad REAL NOT NULL,
                    paired_sample_count INTEGER NOT NULL,
                    phase_expected_sample_count INTEGER NOT NULL,
                    phase_paired_sample_count INTEGER NOT NULL,
                    phase_paired_coverage REAL NOT NULL,
                    phase_is_valid_80pct INTEGER NOT NULL,
                    {response_fields},
                    algorithm_version TEXT NOT NULL,
                    PRIMARY KEY (storm_id,time_us)
                )
            """)
            database.execute("CREATE TABLE phase3_h_tau_metadata "
                             "(name TEXT PRIMARY KEY,value TEXT NOT NULL)")
            database.execute("""
                CREATE TABLE phase3_h_tau_phase_qc (
                    storm_id TEXT PRIMARY KEY,
                    minute_rows INTEGER NOT NULL,
                    valid_phase_rows INTEGER NOT NULL,
                    invalid_edge_or_coverage_rows INTEGER NOT NULL,
                    minimum_paired_coverage REAL NOT NULL,
                    median_paired_coverage REAL NOT NULL
                )
            """)
            database.executemany("INSERT INTO phase3_h_tau_metadata VALUES (?,?)", (
                ("sme_reference_nt", "65"),
                ("tau_grid_hours", "index / 4, index=0..40"),
                ("phase_window", "u +/- pi, paired native samples, centered"),
                ("source", "Phase 1 minute SQLite and Phase 3 quiet-baseline SQLite"),
            ))
            for event in events:
                with database:
                    insert_event(database, event)
                support = event["support"]
                qc_rows.append({
                    "storm_id": event["storm_id"],
                    "minute_rows": len(event["time_us"]),
                    "valid_phase_rows": int(np.count_nonzero(support["valid"])),
                    "invalid_edge_or_coverage_rows": int(np.count_nonzero(
                        ~support["valid"])),
                    "minimum_paired_coverage": float(np.min(support["coverage"])),
                    "median_paired_coverage": float(np.median(support["coverage"])),
                })
            total_rows = database.execute(
                "SELECT count(*) FROM phase3_h_tau_minute").fetchone()[0]
            if total_rows != sum(row["minute_rows"] for row in qc_rows):
                raise ValueError("Phase 3 response output lost minute keys.")
            database.executemany(
                "INSERT INTO phase3_h_tau_phase_qc VALUES (?,?,?,?,?,?)",
                ((row["storm_id"], row["minute_rows"], row["valid_phase_rows"],
                  row["invalid_edge_or_coverage_rows"], row["minimum_paired_coverage"],
                  row["median_paired_coverage"])
                 for row in qc_rows),
            )
            if database.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Phase 3 response SQLite integrity check failed.")
        os.replace(temporary, OUTPUT)
    finally:
        temporary.unlink(missing_ok=True)


def main() -> None:
    """Input: Phase 1 and Phase 3 SQLite. Output: orbit-phase response SQLite and QC table."""
    sme, storms = load_orbit_phase_inputs()
    events = [{"storm_id": storm.storm_id, "time_us": storm.time_us,
               "u_rel_rad": storm.u_rel_rad, "pair_count": storm.pair_count,
               "support": storm.support, "columns": {}} for storm in storms]
    for tau_index in range(TAU_STEPS):
        tau_hours = tau_index / 4
        phase_means = phase_response(sme, storms, tau_hours, valid_only=False)
        response = sme_response(sme, tau_hours) if tau_index in (0, 16, 40) else None
        for event, storm, phase_mean in zip(events, storms, phase_means, strict=True):
            event["columns"][f"h_phase_tau_{tau_index:02d}_nt"] = phase_mean
            if response is not None:
                event["columns"][f"h_raw_tau_{tau_index:02d}_nt"] = response[storm.minute_index]
    save_results(events)
    print(f"Saved {sum(len(event['time_us']) for event in events)} minute anchors")

if __name__ == "__main__":
    main()
