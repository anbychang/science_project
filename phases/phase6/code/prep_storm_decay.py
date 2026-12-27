"""Build Phase 6 steps 2 and 3: turn the M0 and Phase 5 Ridge densities into decay with the fixed B_eff,
and score both by the total-decay diff (orbit-mean total decay error, Ridge against M0).

Run from the project root with: python -B phases/phase6/code/prep_storm_decay.py
Needs the step 1 SQLite. M0 is the full MSIS; Ridge is quiet MSIS * R_est * exp(G * H).
"""

import os
import sys
from contextlib import closing
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from phases.phase5.code.save_sqlite import write_sqlite  # noqa: E402
from phases.phase6.code.calc_decay import (block_starts, blocks, complete_orbits,  # noqa: E402
                                           cumulative_kernel, decay_diff, orbit_scores)
from phases.phase6.code.load_phase6_inputs import (START_US, MINUTE_US, minute_index, read_only,  # noqa: E402
                                                   read_phase1, read_storms, sha256_file, sources)

METHOD = "phase6_storm_decay"
BEFF = Path("phases/phase6/data/sqlite/swarm_a_phase6_beff_2023_2026.sqlite")
OUTPUT = Path("phases/phase6/data/sqlite/swarm_a_phase6_storm_decay_2023_2026.sqlite")
MODELS = ("m0", "ridge")
SCHEMA = """
CREATE TABLE storm_decay_minute (storm_id TEXT NOT NULL, minute_time_us INTEGER NOT NULL,
    block_index INTEGER NOT NULL, observed_delta_a_m REAL NOT NULL, predicted_m0_delta_a_m REAL NOT NULL,
    predicted_ridge_delta_a_m REAL NOT NULL, PRIMARY KEY (storm_id, minute_time_us)) WITHOUT ROWID;
CREATE TABLE storm_decay (storm_id TEXT PRIMARY KEY NOT NULL, orbit_count INTEGER NOT NULL,
    observed_delta_a_m REAL NOT NULL, m0_error_m REAL NOT NULL, ridge_error_m REAL NOT NULL) WITHOUT ROWID;
CREATE TABLE orbit_score (storm_id TEXT NOT NULL, orbit_end_time_us INTEGER NOT NULL,
    previous_orbit_end_time_us INTEGER NOT NULL, pod_mean_a_m REAL NOT NULL, observed_delta_a_m REAL NOT NULL,
    m0_error_m REAL NOT NULL, ridge_error_m REAL NOT NULL, PRIMARY KEY (storm_id, orbit_end_time_us)) WITHOUT ROWID;
CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
"""


def time_us(minute) -> int:
    return int(START_US + int(minute) * MINUTE_US)


def build() -> dict[str, str]:
    with closing(read_only(BEFF)) as db:
        b_eff = float(dict(db.execute("SELECT name,value FROM analysis_metadata"))["b_eff_m2_kg"])
    inputs = read_storms()
    gain = inputs["gain_per_nt"]
    p1 = read_phase1(("minute_time_us", "usable", "mean_semi_major_axis_m", "u_rad"))
    n = len(p1)
    if n != minute_index(p1[-1, 0]) + 1:
        raise ValueError("Phase 1 minute clock is not complete.")
    pod_ok = (p1[:, 1] == 1) & np.isfinite(p1[:, 2]) & np.isfinite(p1[:, 3])
    a_full, u_full = p1[:, 2], p1[:, 3]

    minute_rows, decay_rows, orbit_rows = [], [], []
    for storm_id, s in inputs["storms"].items():
        keep = pod_ok[s["minute"]]
        m = s["minute"][keep]
        a = a_full[m]
        block = blocks(m)
        density = {"m0": s["rho_msis"][keep],
                   "ridge": s["rho_quiet"][keep] * np.exp(s["log_r_ridge"] + gain * s["h_nt"][keep])}
        predicted = {k: -b_eff * cumulative_kernel(v, a, block) for k, v in density.items()}
        observed = a - a[block_starts(block)]
        minute_rows += [(storm_id, time_us(m[j]), int(block[j]), float(observed[j]),
                         float(predicted["m0"][j]), float(predicted["ridge"][j])) for j in range(len(m))]
        lo, hi = minute_index(s["window"])
        w = np.arange(lo, hi)
        w = w[pod_ok[w]]
        scores = orbit_scores(complete_orbits(w, u_full[w], a_full[w]), m, block, predicted)
        if not scores:
            raise ValueError(f"No orbit score for {storm_id}.")
        orbit_rows += [(storm_id, time_us(e1), time_us(e0), a1, d, p["m0"] - d, p["ridge"] - d)
                       for e0, e1, a1, d, p in scores]
        # Adjacent-orbit changes add up to the total decay from the first to the last orbit mean.
        decay_rows.append((storm_id, len(scores), float(sum(d for *_, d, _ in scores)),
                           *(float(sum(p[k] - d for *_, d, p in scores)) for k in MODELS)))

    error = {k: np.array([r[3 + i] for r in decay_rows]) for i, k in enumerate(MODELS)}
    diff, low, high = decay_diff(error["m0"], error["ridge"])
    metadata = {
        "method_version": METHOD,
        "status": "retrospective description with one fixed B_eff; not a forecast",
        "models": "m0: Phase 4 one-orbit full MSIS; ridge: Phase 4 one-orbit quiet MSIS * exp(Phase 5 log_r_ridge"
                  " + G * h_orbit_nt)",
        "minutes": "Phase 4 storm_orbit_minute keys with a usable Phase 1 POD a; a new block after a missing minute",
        "orbits": "complete orbits from one u = 0 crossing to the next inside the Phase 2 window, no missing"
                  " minute, phase-weighted mean a; used when two adjacent orbits end in the same model block",
        "score": "total decay = sum of adjacent orbit-mean changes; decay_diff = 1 - mean|ridge error| /"
                 " mean|m0 error| over the 25 storms; 95% interval from 10,000 storm resamples, seed 0",
        "b_eff_m2_kg": repr(b_eff),
        "gain_per_nt": repr(gain),
        "storm_count": str(len(decay_rows)),
        "minute_count": str(len(minute_rows)),
        "orbit_count": str(len(orbit_rows)),
        "decay_diff": f"{diff:.4f}",
        "decay_diff_95": f"{low:.4f} to {high:.4f}",
        "decay_mae_m": "; ".join(f"{k}: {np.abs(error[k]).mean():.3f}" for k in MODELS),
        "beff_sha256": sha256_file(BEFF),
        **sources(),
    }
    write_sqlite(OUTPUT, SCHEMA, {"storm_decay_minute": minute_rows, "storm_decay": decay_rows,
                                  "orbit_score": orbit_rows,
                                  "analysis_metadata": metadata.items()})
    return metadata


if __name__ == "__main__":
    os.chdir(ROOT)
    for name, value in build().items():
        if not name.endswith("sha256"):
            print(f"{name}: {value}")
