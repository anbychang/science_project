"""Refit event offsets and one gain for every shared response time from 0 to 15 h, 0.25 h apart."""

import sqlite3
from pathlib import Path

import numpy as np

from calc_phase4_v2_fit import fit_shared_tau
from load_phase4_v2_inputs import load_storm_orbit_inputs, storm_response


OUTPUT = Path("phases/phase4-b/data/sqlite/swarm_a_phase4_b_tau_grid.sqlite")


def fit_shared_tau_grid() -> list[tuple[float, float, float]]:
    """Input: Phase 1, 3 and 4 SQLite. Output: [(tau h, G 1/nT, log RMSE), ...]."""
    sme, storms = load_storm_orbit_inputs()
    results = []
    for tau_hours in np.arange(61) / 4:
        _, gain, rmse = fit_shared_tau(storms, storm_response(sme, storms, float(tau_hours)))
        results.append((float(tau_hours), gain, rmse))
    return results


def main() -> None:
    """Input: Phase 1, 3 and 4 SQLite. Output: replaced SQLite grid and best fit."""
    results = fit_shared_tau_grid()
    OUTPUT.unlink(missing_ok=True)
    best = min(results, key=lambda result: result[2])
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(OUTPUT) as database:
        database.executescript("""
            CREATE TABLE shared_tau_grid (
                tau_hours REAL PRIMARY KEY,
                gain_per_nt REAL NOT NULL,
                event_equal_rmse_log_density REAL NOT NULL,
                algorithm_version TEXT NOT NULL
            );
        """)
        database.executemany("INSERT INTO shared_tau_grid VALUES (?,?,?,?)",
                             ((tau, gain, rmse, "shared_tau_grid_v1")
                              for tau, gain, rmse in results))
    print(f"best shared tau={best[0]:.1f} h, RMSE={best[2]:.6f}, G={best[1]:.9f}")


if __name__ == "__main__":
    main()
