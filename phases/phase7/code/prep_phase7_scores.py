"""Score the Phase 7 storms with frozen Phase 4-6 parameters.

Run from the project root: .\\.orekitvenv\\Scripts\\python.exe -B -m phases.phase7.code.prep_phase7_scores
Step 1 runs the same code on the three-year Phase 1 table and must reproduce Phase 5 log_r_ridge and
Phase 6 storm_decay for the 25 storms; otherwise it stops. Step 2 scores the Phase 7 segments.
"""

import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np

from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase1.code.minute_limits import LIMITS
from phases.phase5.code.save_sqlite import write_sqlite
from phases.phase6.code.calc_decay import decay_diff
from phases.phase7.code.calc_phase7_storms import quiet_msis, segment_results
from phases.phase7.code.load_phase7_inputs import (PHASE4, PHASE5, PHASE6_BEFF, frozen_parameters, read_clock,
                                                   read_only)
from phases.phase7.code.prep_phase7_minutes import OUTPUT as MINUTES

METHOD = "phase7_storm_scores"
PHASE1 = Path("phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite")
PHASE5_ORBIT_R = Path("phases/phase5/data/sqlite/swarm_a_phase5_orbit_r_2023_2026.sqlite")
PHASE6_DECAY = Path("phases/phase6/data/sqlite/swarm_a_phase6_storm_decay_2023_2026.sqlite")
OUTPUT = Path("phases/phase7/data/sqlite/swarm_a_phase7_storm_scores_2014_2023.sqlite")
THREE_YEARS = (1_688_169_600_000_000, 1_782_864_000_000_000)
QUIET_CHECK_MINUTES = 2000
SCHEMA = """
CREATE TABLE storm_score (storm_id TEXT PRIMARY KEY NOT NULL, segment_id INTEGER NOT NULL,
    t0_time_us INTEGER NOT NULL, symh_min_nt REAL NOT NULL, window_start_time_us INTEGER,
    window_end_time_us INTEGER, log_r_near2 REAL, log_r_ridge REAL, orbit_count INTEGER,
    observed_delta_a_m REAL, m0_error_m REAL, ridge_error_m REAL, scored INTEGER NOT NULL,
    reason TEXT) WITHOUT ROWID;
CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
"""


def three_year_check(frozen) -> str:
    """Reproduce Phase 5 log_r_ridge and Phase 6 storm errors on the three-year table, or stop."""
    m = read_clock(PHASE1, *THREE_YEARS)
    sme_stop = next(limit.start_us for limit in LIMITS if limit.name == "sme_few_stations")
    m["sme"][m["time_us"] >= sme_stop] = np.nan  # as Phase 3-5
    with closing(read_only(PHASE5_ORBIT_R)) as db:
        q = np.array(db.execute("SELECT time_us,rho_msis_quiet_kg_m3 FROM minute_quiet_msis").fetchall())
    quiet = np.full(len(m["time_us"]), np.nan)
    quiet[((q[:, 0] - THREE_YEARS[0]) // 60_000_000).astype(int)] = q[:, 1]
    sample = np.linspace(0, len(q) - 1, QUIET_CHECK_MINUTES).astype(int)
    index = ((q[sample, 0] - THREE_YEARS[0]) // 60_000_000).astype(int)
    part = {k: (v[index] if isinstance(v, np.ndarray) and len(v) == len(m["time_us"]) else v) for k, v in m.items()}
    quiet_error = np.nanmax(np.abs(quiet_msis(part) / q[sample, 1] - 1))
    if not quiet_error <= 1e-12:
        raise ValueError(f"Quiet MSIS differs from Phase 5 by {quiet_error:.3g}.")
    results = {r["storm_id"]: r for r in segment_results(m, frozen, quiet)}
    with closing(read_only(PHASE5)) as p5, closing(read_only(PHASE6_DECAY)) as p6:
        ridge = dict(p5.execute("SELECT storm_id,log_r_ridge FROM storm_history_test"))
        decay = {s: (n, m0, rd) for s, n, m0, rd in
                 p6.execute("SELECT storm_id,orbit_count,m0_error_m,ridge_error_m FROM storm_decay")}
    if set(results) != set(ridge) or set(ridge) != set(decay):
        raise ValueError("The three-year storms differ from Phase 5 and Phase 6.")
    r_error = max(abs(results[s]["log_r_ridge"] - v) for s, v in ridge.items())
    a_error = max(max(abs(results[s]["m0_error_m"] - m0), abs(results[s]["ridge_error_m"] - rd))
                  for s, (_, m0, rd) in decay.items())
    counts = all(results[s]["orbit_count"] == n for s, (n, _, _) in decay.items())
    if not (r_error <= 1e-9 and a_error <= 1e-6 and counts):
        raise ValueError(f"Three-year check failed: ln R {r_error:.3g}, decay {a_error:.3g} m, counts {counts}.")
    return (f"25 storms reproduced: max |ln R_ridge diff| {r_error:.3g}, max |decay error diff| {a_error:.3g} m;"
            f" quiet MSIS max relative diff {quiet_error:.3g} on {QUIET_CHECK_MINUTES} minutes")


def build() -> dict[str, str]:
    frozen = frozen_parameters()
    check = three_year_check(frozen)
    print(check, flush=True)
    with closing(read_only(MINUTES)) as db:
        segments = db.execute("SELECT segment_id,start_time_us,stop_time_us FROM segment ORDER BY segment_id").fetchall()
    rows = []
    for segment_id, start, stop in segments:
        for r in segment_results(read_clock(MINUTES, start, stop), frozen):
            scored = int("reason" not in r)
            rows.append((r["storm_id"], segment_id, r["t0_time_us"], r["symh_min_nt"], r.get("window_start_time_us"),
                         r.get("window_end_time_us"), r.get("log_r_near2"), r.get("log_r_ridge"), r.get("orbit_count"),
                         r.get("observed_delta_a_m"), r.get("m0_error_m"), r.get("ridge_error_m"), scored,
                         r.get("reason")))
        print(f"segment {segment_id + 1}/{len(segments)} scored", flush=True)
    ids = [r[0] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("A storm appears in two segments.")
    scored = [r for r in rows if r[12]]
    m0, ridge = np.array([r[10] for r in scored]), np.array([r[11] for r in scored])
    diff, low, high = decay_diff(m0, ridge)
    metadata = {
        "method_version": METHOD,
        "score": "decay_diff = 1 - mean|ridge total-decay error| / mean|m0 error|, scored storms equal weight;"
                 " 95% from 10,000 storm resamples, seed 0; Ridge is better only if the interval excludes 0",
        "decay_diff": repr(diff), "decay_diff_95": f"{low!r},{high!r}",
        "decay_mae_m": f"m0 {np.abs(m0).mean():.3f}, ridge {np.abs(ridge).mean():.3f}",
        "ridge_closer_storms": f"{int((np.abs(ridge) < np.abs(m0)).sum())}/{len(scored)}",
        "storms": f"{len(scored)} scored of {len(rows)}",
        "three_year_check": check,
        "frozen": f"G {frozen.gain_per_nt!r} 1/nT, tau {frozen.tau_hours} h, Kalman q {frozen.kalman_q_per_day}"
                  f" per day r {frozen.kalman_r}, B_eff {frozen.b_eff_m2_kg!r} m2/kg, Ridge alpha 100 rebuilt"
                  " from the Phase 5 pseudo samples",
        "kalman_start": "each segment start (45 d or more before the storm window); Phase 5 starts at 2023-07-01",
        "status": "external retrospective comparison on storms before 2023-07-01; not a forecast",
        **{f"{name}_sha256": sha256_file(path) for name, path in
           (("minutes", MINUTES), ("phase4", PHASE4), ("phase5", PHASE5), ("phase6_beff", PHASE6_BEFF))},
    }
    write_sqlite(OUTPUT, SCHEMA, {"storm_score": rows, "analysis_metadata": metadata.items()})
    return metadata


if __name__ == "__main__":
    for name, value in build().items():
        if not name.endswith("sha256"):
            print(f"{name}: {value}")
