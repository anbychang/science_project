"""Score the Phase 7 storms with frozen Phase 4-6 parameters.

Run from the project root: .\\.orekitvenv\\Scripts\\python.exe -B -m phases.phase7.code.prep_phase7_scores
Step 1 runs the same code on the three-year Phase 1 table and must reproduce Phase 5 log_r_est and
Phase 6 storm_decay for the 25 storms; otherwise it stops. Step 2 finds the Phase 7 storms in the Phase 1
table with the Phase 2 rule and scores them: set 2023h1 [2023-01-01, 2023-07-01) and set 2026 from 2026-07-01.
"""

import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

import numpy as np

from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase1.code.minute_limits import LIMITS
from phases.phase5.code.save_sqlite import write_sqlite
from phases.phase6.code.calc_decay import decay_diff
from phases.phase7.code.calc_phase7_segments import segments, storm_events, utc_us
from phases.phase7.code.calc_phase7_storms import quiet_msis, segment_results
from phases.phase7.code.load_phase7_inputs import (PHASE1, PHASE4, PHASE5, PHASE6_BEFF, frozen_parameters, read_clock,
                                                   read_only)

METHOD = "phase7_storm_scores"
PHASE5_ORBIT_R = Path("phases/phase5/data/sqlite/swarm_a_phase5_orbit_r_2023_2026.sqlite")
PHASE6_DECAY = Path("phases/phase6/data/sqlite/swarm_a_phase6_storm_decay_2023_2026.sqlite")
OUTPUT = Path("phases/phase7/data/sqlite/swarm_a_phase7_storm_scores.sqlite")
STORM_SETS = {"2023h1": (date(2023, 1, 1), date(2023, 7, 1)), "2026": (date(2026, 7, 1), None)}  # None: Phase 1 end
THREE_YEARS = (1_688_169_600_000_000, 1_782_864_000_000_000)
QUIET_CHECK_MINUTES = 2000
SCHEMA = """
CREATE TABLE storm_score (storm_id TEXT PRIMARY KEY NOT NULL, storm_set TEXT NOT NULL, segment_id INTEGER NOT NULL,
    t0_time_us INTEGER NOT NULL, symh_min_nt REAL NOT NULL, window_start_time_us INTEGER,
    window_end_time_us INTEGER, log_r_near REAL, log_r_est REAL, orbit_count INTEGER,
    observed_delta_a_m REAL, m0_error_m REAL, ridge_error_m REAL, scored INTEGER NOT NULL,
    reason TEXT) WITHOUT ROWID;
CREATE TABLE orbit_score (storm_id TEXT NOT NULL, orbit_end_time_us INTEGER NOT NULL,
    previous_orbit_end_time_us INTEGER NOT NULL, pod_mean_a_m REAL NOT NULL, observed_delta_a_m REAL NOT NULL,
    m0_error_m REAL NOT NULL, ridge_error_m REAL NOT NULL, PRIMARY KEY (storm_id, orbit_end_time_us)) WITHOUT ROWID;
CREATE TABLE storm_minute (storm_id TEXT NOT NULL, minute_time_us INTEGER NOT NULL, sym_h_nt REAL,
    rho_l2_orbit_kg_m3 REAL, rho_m0_orbit_kg_m3 REAL, rho_ridge_orbit_kg_m3 REAL,
    PRIMARY KEY (storm_id, minute_time_us)) WITHOUT ROWID;
CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
"""


def three_year_check(frozen) -> str:
    """Reproduce Phase 5 log_r_est and Phase 6 storm errors on the three-year table, or stop."""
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
        ridge = dict(p5.execute("SELECT storm_id,log_r_est FROM storm_history_test"))
        decay = {s: (n, m0, rd) for s, n, m0, rd in
                 p6.execute("SELECT storm_id,orbit_count,m0_error_m,ridge_error_m FROM storm_decay")}
    if set(results) != set(ridge) or set(ridge) != set(decay):
        raise ValueError("The three-year storms differ from Phase 5 and Phase 6.")
    r_error = max(abs(results[s]["log_r_est"] - v) for s, v in ridge.items())
    a_error = max(max(abs(results[s]["m0_error_m"] - m0), abs(results[s]["ridge_error_m"] - rd))
                  for s, (_, m0, rd) in decay.items())
    counts = all(results[s]["orbit_count"] == n for s, (n, _, _) in decay.items())
    if not (r_error <= 1e-9 and a_error <= 1e-6 and counts):
        raise ValueError(f"Three-year check failed: ln R {r_error:.3g}, decay {a_error:.3g} m, counts {counts}.")
    return (f"25 storms reproduced: max |ln R_est diff| {r_error:.3g}, max |decay error diff| {a_error:.3g} m;"
            f" quiet MSIS max relative diff {quiet_error:.3g} on {QUIET_CHECK_MINUTES} minutes")


def storm_set_segments() -> list[tuple[str, int, int, int]]:
    """Output: [(storm set, first storm t0_us allowed, segment start_us, stop_us)] from Phase 1 SYM-H.
    Each segment runs 45 d before to 2 d after its storm windows, clipped to the Phase 1 table."""
    found = []
    with closing(read_only(PHASE1)) as db:
        first_us, stop_us = db.execute("SELECT min(minute_time_us), max(minute_time_us) + 60000000"
                                       " FROM swarm_a_minute_features").fetchone()
        for name, (first, stop) in STORM_SETS.items():
            start, end = utc_us(first), stop_us if stop is None else utc_us(stop)
            sym_h = dict(db.execute("SELECT minute_time_us,sym_h_nt FROM swarm_a_minute_features"
                                    " WHERE minute_time_us>=? AND minute_time_us<?", (start, end)))
            found += [(name, start, max(utc_us(a), first_us), min(utc_us(b), stop_us))
                      for a, b in segments(storm_events(sym_h, start, end))]
    return found


def build() -> dict[str, str]:
    frozen = frozen_parameters()
    check = three_year_check(frozen)
    print(check, flush=True)
    found = storm_set_segments()
    rows, orbit_rows, minute_rows = [], [], []
    finite = lambda v: v if np.isfinite(v) else None  # noqa: E731
    for segment_id, (storm_set, set_start, start, stop) in enumerate(found):
        for r in segment_results(read_clock(PHASE1, start, stop), frozen):
            if r["t0_time_us"] < set_start:
                continue  # a storm before the set start, inside the segment's 45-day lead-in
            scored = int("reason" not in r)
            rows.append((r["storm_id"], storm_set, segment_id, r["t0_time_us"], r["symh_min_nt"],
                         r.get("window_start_time_us"), r.get("window_end_time_us"), r.get("log_r_near"),
                         r.get("log_r_est"), r.get("orbit_count"), r.get("observed_delta_a_m"),
                         r.get("m0_error_m"), r.get("ridge_error_m"), scored, r.get("reason")))
            orbit_rows += [(r["storm_id"], e1, e0, *rest) for e0, e1, *rest in r.get("orbits", [])]
            minute_rows += [(r["storm_id"], t, *(finite(v) for v in values)) for t, *values in r.get("window_minutes", [])]
        print(f"segment {segment_id + 1}/{len(found)} scored", flush=True)
    ids = [r[0] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("A storm appears in two segments.")
    scored = [r for r in rows if r[13]]
    m0, ridge = np.array([r[11] for r in scored]), np.array([r[12] for r in scored])
    diff, low, high = decay_diff(m0, ridge)
    metadata = {
        "method_version": METHOD,
        "score": "decay_diff = 1 - mean|ridge total-decay error| / mean|m0 error|, scored storms equal weight;"
                 " 95% from 10,000 storm resamples, seed 0; Ridge is better only if the interval excludes 0",
        "decay_diff": repr(diff), "decay_diff_95": f"{low!r},{high!r}",
        "decay_mae_m": f"m0 {np.abs(m0).mean():.3f}, ridge {np.abs(ridge).mean():.3f}",
        "ridge_closer_storms": f"{int((np.abs(ridge) < np.abs(m0)).sum())}/{len(scored)}",
        "storms": "; ".join(f"{name}: {sum(r[1] == name and r[13] for r in rows)} scored of"
                            f" {sum(r[1] == name for r in rows)}" for name in STORM_SETS),
        "per_storm": "; ".join(f"{r[0]} ({r[1]}) SYM-H {r[4]:.0f} nT: " + (
            f"m0 error {r[11]:.1f} m, ridge error {r[12]:.1f} m" if r[13] else f"not scored ({r[14]})") for r in rows),
        "three_year_check": check,
        "frozen": f"G {frozen.gain_per_nt!r} 1/nT, tau {frozen.tau_hours} h, Kalman q {frozen.kalman_q_per_day}"
                  f" per day r {frozen.kalman_r}, B_eff {frozen.b_eff_m2_kg!r} m2/kg, Ridge alpha 100 rebuilt"
                  " from the Phase 5 pseudo samples",
        "kalman_start": "each segment start (45 d or more before the storm window); Phase 5 starts at 2023-07-01",
        "status": "external retrospective comparison on storms outside the three years; not a forecast."
                  " decay_diff uses every scored storm of both sets",
        **{f"{name}_sha256": sha256_file(path) for name, path in
           (("phase1", PHASE1), ("phase4", PHASE4), ("phase5", PHASE5), ("phase6_beff", PHASE6_BEFF))},
    }
    write_sqlite(OUTPUT, SCHEMA, {"storm_score": rows, "orbit_score": orbit_rows, "storm_minute": minute_rows,
                                  "analysis_metadata": metadata.items()})
    return metadata


if __name__ == "__main__":
    for name, value in build().items():
        if not name.endswith("sha256"):
            print(f"{name}: {value}")
