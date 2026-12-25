"""Refine the shared response time near the coarse-grid minimum."""

import sqlite3
from pathlib import Path

import numpy as np

from calc_phase4_v2_fit import fit_shared_tau
from load_phase4_v2_inputs import load_orbit_phase_inputs, phase_response


COARSE_GRID = Path("phases/phase4-b/data/sqlite/swarm_a_phase4_b_tau_grid.sqlite")
OUTPUT = Path("phases/phase4-b/data/sqlite/swarm_a_phase4_b_tau_fine.sqlite")


def fine_tau_hours() -> np.ndarray:
    """Input: coarse-grid SQLite. Output: 31 tau values, 0.01 h apart, centered on the coarse best."""
    with sqlite3.connect(f"file:{COARSE_GRID.resolve().as_posix()}?mode=ro", uri=True) as database:
        best, = database.execute("""
            SELECT tau_hours FROM shared_tau_grid ORDER BY event_equal_rmse_log_density LIMIT 1
        """).fetchone()
    return (round(best * 100) + np.arange(-15, 16)) / 100


def fit_fine_grid() -> list[tuple[float, float, float]]:
    """Input: Phase 1 and 3 SQLite. Output: [(tau h, G 1/nT, log RMSE), ...]."""
    sme, storms = load_orbit_phase_inputs()
    results = []
    for tau_hours in fine_tau_hours():
        _, gain, rmse = fit_shared_tau(storms, phase_response(sme, storms, float(tau_hours)))
        results.append((float(tau_hours), gain, rmse))
    return results


def main() -> None:
    """Input: Phase 1 and 3 SQLite. Output: replaced SQLite fine shared-tau grid."""
    results = fit_fine_grid()
    OUTPUT.unlink(missing_ok=True)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(OUTPUT) as database:
        database.execute("""CREATE TABLE shared_tau_fine (
            tau_hours REAL PRIMARY KEY,
            gain_per_nt REAL NOT NULL,
            event_equal_rmse_log_density REAL NOT NULL,
            algorithm_version TEXT NOT NULL
        )""")
        database.executemany("INSERT INTO shared_tau_fine VALUES (?,?,?,?)",
                             ((tau, gain, rmse, "shared_tau_fine_v1")
                              for tau, gain, rmse in results))
    best = min(results, key=lambda result: result[2])
    print(f"best shared tau={best[0]:.2f} h, RMSE={best[2]:.9f}, G={best[1]:.9f}")


if __name__ == "__main__":
    main()
