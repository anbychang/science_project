"""Build Phase 5 Trial 19: redo the Phase 5 V2 Ridge features in the new Phase 5 framework."""

import math
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np

TRIALS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TRIALS / "trial17/code"))
sys.path.insert(0, str(TRIALS / "trial14/code"))

from calc_paired_selection import final_model_paired, outer_scores_paired  # noqa: E402
from calc_r_features import valid_mean  # noqa: E402
from phases.phase5.code.calc_storm_score import MinuteStats, quiet_groups  # noqa: E402
from calc_r_selection import RIDGE_ALPHAS, Candidate, OuterResult, StormSet, candidate_list, event_rmse, fit, outer_scores  # noqa: E402
from phases.phase5.code.load_r_estimate_inputs import MINUTE_US, PHASE1, load_inputs  # noqa: E402
from prep_r_estimate import (EXPECTED_GROUPS, STATUS, TrialSpec, check_phase4,  # noqa: E402
                             selection_summary, write_sqlite)

FEATURES = ("log_r_quiet", "prequiet_sme_mean_nt", "quiet_f107a_last81_sfu")
PREQUIET_US = 24 * 3600 * 1_000_000
TRIAL19 = TrialSpec("phase5_trial19_v2_ridge_features",
                    Path("phases/phase5-trial/trial19/data/sqlite/swarm_a_phase5_trial19_ridge.sqlite"),
                    FEATURES, refit_gain=False)
V2_RIDGE = Candidate("M3", (0, 1, 2), 1.0, order=-1)


def ridge_candidates() -> list[Candidate]:
    """Trial 14 candidates for 3 features, plus Ridge on all 3 features at each alpha."""
    base = candidate_list(len(FEATURES))
    return base + [Candidate("M3", (0, 1, 2), alpha, len(base) + i)
                   for i, alpha in enumerate(RIDGE_ALPHAS)]


def prequiet_sme_mean(db: sqlite3.Connection, quiet_start_us: int) -> float:
    """Input: quiet start UTC us. Output: mean Phase 1 SME nT in the 24 h before it."""
    rows = db.execute("SELECT sme_nt FROM swarm_a_minute_features WHERE minute_time_us >= ?"
                      " AND minute_time_us < ? ORDER BY minute_time_us",
                      (quiet_start_us - PREQUIET_US, quiet_start_us)).fetchall()
    if len(rows) != PREQUIET_US // MINUTE_US:
        raise ValueError(f"Phase 1 minutes before {quiet_start_us} are not complete.")
    return valid_mean(np.array([np.nan if v is None else v for (v,) in rows], float),
                      "prequiet_sme_mean_nt")


def fixed_model_scores(storms: StormSet, gain: float, candidate: Candidate) -> list[OuterResult]:
    """The V2 model without any selection: fit on 19 groups, score the held-out group."""
    y = storms.targets(gain)
    results = []
    for group in np.unique(storms.groups):
        test, train = storms.groups == group, storms.groups != group
        model = fit(candidate, storms.x[train], y[train])
        for row, y_est in zip(np.flatnonzero(test), model.predict(storms.x[test])):
            rmse = math.sqrt(storms.stats[row].mse(gain, storms.log_r_quiet[row] + y_est))
            results.append(OuterResult(int(row), int(group), candidate, gain, float(y_est), rmse))
    return sorted(results, key=lambda r: r.row)


def pooled(results) -> float:
    return math.sqrt(float(np.mean([r.rmse ** 2 for r in results])))


def log_r_rmse(results, storms: StormSet, gain: float) -> float:
    y = storms.targets(gain)
    return math.sqrt(float(np.mean([(y[r.row] - r.y_est) ** 2 for r in results])))


def build() -> dict[str, str]:
    """Output: metadata written to the Trial 19 SQLite."""
    inputs = load_inputs()
    stats = [MinuteStats.from_minutes(s.log_density_ratio, s.h_orbit_nt) for s in inputs.storms]
    check_phase4(stats, inputs)
    groups = quiet_groups([s.quiet_period_us for s in inputs.storms])
    if len(np.unique(groups)) != EXPECTED_GROUPS:
        raise ValueError("Expected 20 quiet groups.")
    log_r_quiet = np.log([s.r_quiet for s in inputs.storms])
    with closing(sqlite3.connect(f"file:{PHASE1.as_posix()}?mode=ro", uri=True)) as db:
        sme = [prequiet_sme_mean(db, s.quiet_period_us[0]) for s in inputs.storms]
    f107 = [valid_mean(s.quiet_weather["f107a_last81_sfu"], "quiet_f107a_last81_sfu")
            for s in inputs.storms]
    x = np.column_stack([log_r_quiet, sme, f107])
    storms = StormSet(x, log_r_quiet, stats, groups)
    gain = inputs.gain_per_nt
    candidates = ridge_candidates()
    results = outer_scores_paired(storms, gain, candidates)
    old_rule = outer_scores(storms, gain, False, candidates)
    v2_fixed = fixed_model_scores(storms, gain, V2_RIDGE)
    model = final_model_paired(storms, gain, candidates)
    log_r_fit = np.log([s.r_fit for s in inputs.storms])
    metadata = {
        "method_version": TRIAL19.method_version,
        "status": STATUS,
        "features": ",".join(FEATURES),
        "feature_source": "R_quiet (Phase 3); SME mean in the 24 h before the quiet period and "
                          "f107a_last81 mean in the quiet period (Phase 1); chosen by Phase 5 V2",
        "gain_per_nt": repr(gain),
        "tau_hours": repr(inputs.tau_hours),
        "quiet_groups": str(EXPECTED_GROUPS),
        "selection": "inner leave-one-group-out on ln R MSE; simplest candidate within one paired SE",
        "outer_rmse_log_density": repr(pooled(results)),
        "outer_rmse_log_r": repr(log_r_rmse(results, storms, gain)),
        "outer_selection_counts": selection_summary(results),
        "trial14_rule_outer_rmse_log_density": repr(pooled(old_rule)),
        "trial14_rule_selection_counts": selection_summary(old_rule),
        "v2_fixed_ridge_outer_rmse_log_density": repr(pooled(v2_fixed)),
        "v2_fixed_ridge_outer_rmse_log_r": repr(log_r_rmse(v2_fixed, storms, gain)),
        "r_quiet_rmse_log_density": repr(event_rmse(stats, gain, log_r_quiet)),
        "r_quiet_rmse_log_r": repr(float(np.sqrt(np.mean((log_r_quiet - log_r_fit) ** 2)))),
        "r_fit_rmse_log_density": repr(event_rmse(stats, gain, log_r_fit)),
        **inputs.sources,
    }
    write_sqlite(TRIAL19, inputs, storms, results, model, metadata)
    return metadata


if __name__ == "__main__":
    for name, value in build().items():
        if not name.endswith("sha256") and name not in ("status", "feature_source"):
            print(f"{name}: {value}")
