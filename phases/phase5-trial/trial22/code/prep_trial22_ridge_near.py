"""Build Phase 5 Trial 22: Ridge learns R_est from R_quiet and R_near.

Run from the project root with: python -B phases/phase5-trial/trial22/code/prep_trial22_ridge_near.py
Training targets and scores use only Phase 4 orbit minutes whose whole orbit is after t0 - 24 h.
"""

import math
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
TRIALS = ROOT / "phases/phase5-trial"
for folder in (ROOT, TRIALS / "trial17/code", TRIALS / "trial20/code", TRIALS / "trial21/code",
               TRIALS / "trial14/code"):
    sys.path.insert(0, str(folder))

from phases.phase5.code.calc_r_near import long_quiet_log_r  # noqa: E402
from calc_paired_selection import final_model_paired, outer_scores_paired  # noqa: E402
from phases.phase5.code.calc_storm_score import (CUTOFF_US, MinuteStats,  # noqa: E402
    quiet_groups, scored_minutes, storm_minimum_us)
from calc_r_selection import RIDGE_ALPHAS, Candidate, StormSet, candidate_list, event_rmse, outer_scores  # noqa: E402
from phases.phase5.code.load_r_estimate_inputs import MINUTE_US, PHASE1, PHASE4, load_inputs  # noqa: E402
from prep_r_estimate import EXPECTED_GROUPS, TrialSpec, check_phase4, selection_summary, write_sqlite  # noqa: E402
from prep_trial20_long_quiet import span_minutes  # noqa: E402

from phases.phase3.code.calc_sme_filter_and_orbit_average import sme_response  # noqa: E402
from phases.phase3.code.prep_quiet_baseline import quiet_density_by_minute  # noqa: E402
from phases.phase4.code.prep_storm_fit import minute_sme  # noqa: E402

NEAR_DAYS = 1.0
NEAR_H_MAX_NT = 100.0
DAY_US = 86_400_000_000
FEATURES = ("d_log_r_near", "near_found", "quiet_age_days", "log_r_quiet")
STATUS = ("retrospective post-storm estimate from R_quiet and R_near (L2 before t0 - 24 h);"
          " scored after t0 - 24 h; not a forecast")
TRIAL22 = TrialSpec("phase5_trial22_ridge_near",
                    Path("phases/phase5-trial/trial22/data/sqlite/swarm_a_phase5_trial22_ridge_near.sqlite"),
                    FEATURES, refit_gain=False)


def ridge_candidates() -> list[Candidate]:
    """Trial 14 candidates for 4 features, plus Ridge on all 4 features at each alpha."""
    base = candidate_list(len(FEATURES))
    every = tuple(range(len(FEATURES)))
    return base + [Candidate("M3", every, alpha, len(base) + i) for i, alpha in enumerate(RIDGE_ALPHAS)]


def near_features(inputs, gain: float) -> tuple[np.ndarray, list[MinuteStats], list[int]]:
    """Output: feature rows, scored-minute stats after the cutoff, and cutoff times per storm."""
    with closing(sqlite3.connect("file::memory:", uri=True)) as db:
        db.execute(f"ATTACH DATABASE 'file:{PHASE1.as_posix()}?mode=ro' AS p1")
        db.execute(f"ATTACH DATABASE 'file:{PHASE4.as_posix()}?mode=ro' AS p4")
        cutoffs = [storm_minimum_us(db, s.storm_id) - CUTOFF_US for s in inputs.storms]
        response = sme_response(minute_sme(db), inputs.tau_hours)
        db.execute("CREATE TEMP TABLE needed_minutes (minute_time_us INTEGER PRIMARY KEY)")
        for end in cutoffs:
            db.executemany("INSERT OR IGNORE INTO needed_minutes VALUES (?)",
                           ((t,) for t in range(end - int(NEAR_DAYS * DAY_US), end, MINUTE_US)))
        quiet_msis = quiet_density_by_minute(db)
        rows, stats = [], []
        for storm, end in zip(inputs.storms, cutoffs):
            m = span_minutes(db, end, response, quiet_msis, NEAR_DAYS)
            log_near, _ = long_quiet_log_r(m["u_rad"], m["pairs"], m["rho_l2"], m["rho_quiet"],
                                           m["h_nt"], gain, NEAR_H_MAX_NT)
            log_quiet = math.log(storm.r_quiet)
            found = math.isfinite(log_near)
            rows.append([(log_near - log_quiet) if found else 0.0, float(found),
                         (end - storm.quiet_period_us[1]) / DAY_US, log_quiet])
            scored = scored_minutes(db, storm.storm_id, end)
            stats.append(MinuteStats.from_minutes(scored["z"], scored["h"]))
    return np.array(rows), stats, cutoffs


def pooled(results) -> float:
    return math.sqrt(float(np.mean([r.rmse ** 2 for r in results])))


def build() -> dict[str, str]:
    """Output: metadata written to the Trial 22 SQLite."""
    inputs = load_inputs()
    check_phase4([MinuteStats.from_minutes(s.log_density_ratio, s.h_orbit_nt) for s in inputs.storms],
                 inputs)
    groups = quiet_groups([s.quiet_period_us for s in inputs.storms])
    if len(np.unique(groups)) != EXPECTED_GROUPS:
        raise ValueError("Expected 20 quiet groups.")
    gain = inputs.gain_per_nt
    x, stats, _ = near_features(inputs, gain)
    log_r_quiet = x[:, 3]
    storms = StormSet(x, log_r_quiet, stats, groups)
    candidates = ridge_candidates()
    results = outer_scores_paired(storms, gain, candidates)
    old_rule = outer_scores(storms, gain, False, candidates)
    model = final_model_paired(storms, gain, candidates)
    y = storms.targets(gain)
    log_r_est = log_r_quiet + np.array([r.y_est for r in results])
    log_r_near = log_r_quiet + x[:, 0]
    log_r_fit = np.log([s.r_fit for s in inputs.storms])
    metadata = {
        "method_version": TRIAL22.method_version,
        "status": STATUS,
        "features": ",".join(FEATURES),
        "r_near_rule": f"[t0 - 48 h, t0 - 24 h); whole orbits with |H| <= {NEAR_H_MAX_NT:g} nT;"
                       " ln R_near = mean ln(L2/quiet) - G*H; d_log_r_near = 0 and near_found = 0 if none",
        "target": "ln R on scored minutes (best constant after t0 - 24 h + 95 min) minus ln R_quiet",
        "selection": "inner leave-one-group-out on ln R MSE; simplest candidate (model rank) within one paired SE",
        "gain_per_nt": repr(gain),
        "tau_hours": repr(inputs.tau_hours),
        "quiet_groups": str(EXPECTED_GROUPS),
        "storms_with_r_near": str(int(x[:, 1].sum())),
        "outer_rmse_log_density_after_cutoff": repr(pooled(results)),
        "outer_rmse_log_r": repr(float(np.sqrt(np.mean((y - (log_r_est - log_r_quiet)) ** 2)))),
        "outer_selection_counts": selection_summary(results),
        "trial14_rule_outer_rmse_after_cutoff": repr(pooled(old_rule)),
        "trial14_rule_selection_counts": selection_summary(old_rule),
        "r_quiet_rmse_after_cutoff": repr(event_rmse(stats, gain, log_r_quiet)),
        "r_near_rmse_after_cutoff": repr(event_rmse(stats, gain, log_r_near)),
        "r_fit_rmse_after_cutoff": repr(event_rmse(stats, gain, log_r_fit)),
        "best_constant_rmse_after_cutoff": repr(event_rmse(stats, gain, log_r_quiet + y)),
        **inputs.sources,
    }
    write_sqlite(TRIAL22, inputs, storms, results, model, metadata)
    return metadata


if __name__ == "__main__":
    os.chdir(ROOT)
    for name, value in build().items():
        if not name.endswith("sha256") and name not in ("status", "r_near_rule", "target"):
            print(f"{name}: {value}")
