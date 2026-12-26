"""Build the Phase 4 B density at the fixed shared tau of Phase 4 (4.75 h)."""

import math
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import numpy as np

from calc_phase4_b_fit import fit_shared_tau
from load_phase4_b_inputs import load_storm_orbit_inputs, storm_response
from phases.phase4.code.prep_storm_fit import TAU_HOURS


OUTPUT = Path("phases/phase4-b/data/sqlite/swarm_a_phase4_b_shared_tau.sqlite")
TAU_GRID = Path("phases/phase4-b/data/sqlite/swarm_a_phase4_b_tau_grid.sqlite")
ALGORITHM_VERSION = "phase4_b_shared_tau"
EXPECTED_STORMS = 25
EXPECTED_MINUTES = 214_912


def selected_tau_hours() -> tuple[float, float]:
    """Input: completed tau-grid SQLite. Output: (Phase 4 tau h, its grid log RMSE)."""
    with closing(sqlite3.connect(f"file:{TAU_GRID.resolve().as_posix()}?mode=ro", uri=True)) as database:
        count = database.execute("SELECT count(*) FROM shared_tau_grid").fetchone()[0]
        row = database.execute("""
            SELECT event_equal_rmse_log_density FROM shared_tau_grid WHERE abs(tau_hours-?)<1e-9
        """, (TAU_HOURS,)).fetchone()
    if count != 61 or row is None:
        raise ValueError("The tau grid must have 61 values, including the Phase 4 tau.")
    return float(TAU_HOURS), float(row[0])


def fitted_density() -> tuple[list[dict], list[dict], float, float]:
    """Input: Phase 1, 3 and 4 SQLite and selected tau. Output: minute/event rows, tau, G."""
    tau_hours, selected_rmse = selected_tau_hours()
    sme, storms = load_storm_orbit_inputs()
    responses = storm_response(sme, storms, tau_hours)
    r_values, gain, rmse = fit_shared_tau(storms, responses)
    if not math.isclose(rmse, selected_rmse, abs_tol=1e-12):
        raise ValueError("Phase 4 B minute fit does not reproduce the grid score at the Phase 4 tau.")
    minute_rows = []
    event_rows = []
    for storm, response, fitted_r in zip(storms, responses, r_values, strict=True):
        storm_id = storm.storm_id
        density = {"time_us": storm.valid_time_us, "rho_l2": storm.rho_l2_orbit_kg_m3,
                   "rho_quiet": storm.rho_msis_quiet_orbit_kg_m3}
        r_fit = float(fitted_r)
        predicted = density["rho_quiet"] * r_fit * np.exp(
            gain * response
        )
        residual = np.log(density["rho_l2"] / predicted)
        if not np.isfinite(predicted).all() or r_fit <= 0:
            raise ValueError(f"Invalid Phase 4 B fit for {storm_id}")
        event_rows.append({"storm_id": storm_id, "r_fit": r_fit,
                           "minute_count": len(predicted),
                           "rmse": float(np.sqrt(np.mean(residual * residual)))})
        minute_rows.extend({"storm_id": storm_id, "time_us": int(time_us),
                            "h_orbit_nt": float(h_value), "rho_l2": float(rho_l2),
                            "rho_quiet": float(rho_quiet), "rho_4b": float(rho_4b),
                            "residual": float(error), "r_fit": r_fit}
                           for time_us, h_value, rho_l2, rho_quiet, rho_4b, error in zip(
                               density["time_us"], response,
                               density["rho_l2"],
                               density["rho_quiet"], predicted, residual,
                               strict=True))
    if len(event_rows) != EXPECTED_STORMS or len(minute_rows) != EXPECTED_MINUTES:
        raise ValueError("Phase 4 B event or minute count changed.")
    return minute_rows, event_rows, tau_hours, gain


def main() -> None:
    """Input: Phase 1, 3 and 4 SQLite and the tau grid. Output: replaced Phase 4 B SQLite."""
    minute_rows, event_rows, tau_hours, gain = fitted_density()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary_name = tempfile.mkstemp(suffix=".building", dir=OUTPUT.parent)
    os.close(handle)
    temporary = Path(temporary_name)
    try:
        with closing(sqlite3.connect(temporary)) as database:
            database.executescript("""
                CREATE TABLE phase4_b_minute (
                    storm_id TEXT NOT NULL, time_us INTEGER NOT NULL,
                    h_orbit_nt REAL NOT NULL, rho_l2_orbit_kg_m3 REAL NOT NULL,
                    rho_msis_quiet_orbit_kg_m3 REAL NOT NULL,
                    rho_phase4_b_orbit_kg_m3 REAL NOT NULL,
                    residual_log_density REAL NOT NULL, r_fit REAL NOT NULL,
                    tau_hours REAL NOT NULL, gain_per_nt REAL NOT NULL,
                    algorithm_version TEXT NOT NULL, PRIMARY KEY (storm_id,time_us)
                );
                CREATE TABLE phase4_b_events (
                    storm_id TEXT PRIMARY KEY, r_fit REAL NOT NULL,
                    valid_minutes INTEGER NOT NULL,
                    rmse_log_density REAL NOT NULL, tau_hours REAL NOT NULL,
                    gain_per_nt REAL NOT NULL, algorithm_version TEXT NOT NULL
                );
                CREATE TABLE phase4_b_metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL);
            """)
            database.executemany("INSERT INTO phase4_b_minute VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                                 ((row["storm_id"], row["time_us"], row["h_orbit_nt"],
                                   row["rho_l2"], row["rho_quiet"], row["rho_4b"],
                                   row["residual"], row["r_fit"], tau_hours, gain,
                                   ALGORITHM_VERSION) for row in minute_rows))
            database.executemany("INSERT INTO phase4_b_events VALUES (?,?,?,?,?,?,?)",
                                 ((row["storm_id"], row["r_fit"], row["minute_count"],
                                   row["rmse"], tau_hours, gain, ALGORITHM_VERSION)
                                  for row in event_rows))
            database.executemany("INSERT INTO phase4_b_metadata VALUES (?,?)", (
                ("selection", "shared tau fixed at the Phase 4 value; 0..15 h step 0.25 h grid is a sensitivity check only; Phase 4 one-orbit means ending at each minute"),
                ("source", "Phase 1 minute, Phase 3 quiet-baseline and Phase 4 one-orbit SQLite"),
                ("status", "retrospective in-sample; not a forecast"),
            ))
            database.commit()
            if database.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Phase 4 B SQLite integrity check failed.")
        os.replace(temporary, OUTPUT)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Phase 4 B: {len(minute_rows)} minutes, {len(event_rows)} storms, tau={tau_hours:.2f} h")


if __name__ == "__main__":
    main()
