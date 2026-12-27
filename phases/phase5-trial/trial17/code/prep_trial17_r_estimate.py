"""Build Phase 5 Trial 17: test whether weak storms push their G mismatch into R."""

import math
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "trial14/code"))

from calc_paired_selection import final_model_paired, outer_scores_paired  # noqa: E402
from phases.phase5.code.calc_storm_score import MinuteStats, quiet_groups  # noqa: E402
from calc_r_selection import StormSet, candidate_list, event_rmse, outer_scores  # noqa: E402
from phases.phase5.code.load_r_estimate_inputs import load_inputs  # noqa: E402
from prep_r_estimate import (EXPECTED_GROUPS, STATUS, TrialSpec, check_phase4,  # noqa: E402
                             selection_summary, write_sqlite)

FEATURES = ("mean_h_nt", "log_var_h")
TRIAL17 = TrialSpec("phase5_trial17_r_estimate_gain_leverage",
                    Path("phases/phase5-trial/trial17/data/sqlite/swarm_a_phase5_trial17_r_estimate.sqlite"),
                    FEATURES, refit_gain=False)


def rank_correlation(a: np.ndarray, b: np.ndarray) -> float:
    """Input: two arrays. Output: Spearman rank correlation (no ties expected)."""
    return float(np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1])


def gain_diagnostic(stats: list[MinuteStats], gain: float, log_r_quiet: np.ndarray,
                    symh_min: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict[str, str]]:
    """Per-storm own G and the part of ln R_fit that comes from using the shared G instead."""
    own_gain = np.array([s.cov_zh / s.var_h for s in stats])
    mismatch = np.array([(g - gain) * s.mean_h for g, s in zip(own_gain, stats)])
    y = np.array([s.log_r_fit(gain) for s in stats]) - log_r_quiet
    strength = -symh_min
    strong, weak = strength >= np.percentile(strength, 67), strength <= np.percentile(strength, 33)
    summary = {
        "diag_own_gain_range_per_nt": f"{own_gain.min():.6g} to {own_gain.max():.6g}",
        "diag_rank_corr_own_gain_vs_strength": f"{rank_correlation(own_gain, strength):.4f}",
        "diag_rank_corr_abs_mismatch_vs_strength": f"{rank_correlation(np.abs(mismatch), strength):.4f}",
        "diag_rms_log_r_ratio_shared_gain": f"{math.sqrt(np.mean(y ** 2)):.6f}",
        "diag_rms_log_r_ratio_own_gain": f"{math.sqrt(np.mean((y - mismatch) ** 2)):.6f}",
        "diag_rms_mismatch": f"{math.sqrt(np.mean(mismatch ** 2)):.6f}",
        "diag_corr_log_r_ratio_vs_mismatch": f"{np.corrcoef(y, mismatch)[0, 1]:.4f}",
        "diag_mean_abs_mismatch_strong_third": f"{np.abs(mismatch[strong]).mean():.6f}",
        "diag_mean_abs_mismatch_weak_third": f"{np.abs(mismatch[weak]).mean():.6f}",
    }
    return own_gain, mismatch, summary


def write_diagnostic(output: Path, storm_ids: list[str], own_gain, mismatch) -> None:
    """Add the per-storm G diagnostic table to the trial SQLite."""
    with closing(sqlite3.connect(output)) as db:
        db.execute("CREATE TABLE storm_gain_diagnostic (storm_id TEXT PRIMARY KEY NOT NULL,"
                   " own_gain_per_nt REAL NOT NULL, gain_mismatch_log_r REAL NOT NULL) WITHOUT ROWID")
        db.executemany("INSERT INTO storm_gain_diagnostic VALUES (?,?,?)",
                       zip(storm_ids, map(float, own_gain), map(float, mismatch)))
        db.commit()
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Trial 17 SQLite integrity check failed.")


def build() -> dict[str, str]:
    """Output: metadata written to the Trial 17 SQLite."""
    inputs = load_inputs()
    stats = [MinuteStats.from_minutes(s.log_density_ratio, s.h_orbit_nt) for s in inputs.storms]
    check_phase4(stats, inputs)
    groups = quiet_groups([s.quiet_period_us for s in inputs.storms])
    if len(np.unique(groups)) != EXPECTED_GROUPS:
        raise ValueError("Expected 20 quiet groups.")
    x = np.array([[s.mean_h, math.log(s.var_h)] for s in stats])
    log_r_quiet = np.log([s.r_quiet for s in inputs.storms])
    storms = StormSet(x, log_r_quiet, stats, groups)
    gain = inputs.gain_per_nt
    candidates = candidate_list(len(FEATURES))
    results = outer_scores_paired(storms, gain, candidates)
    old_rule = outer_scores(storms, gain, False, candidates)
    model = final_model_paired(storms, gain, candidates)
    symh_min = np.array([np.nanmin(s.window_weather["sym_h_nt"]) for s in inputs.storms])
    own_gain, mismatch, diagnostic = gain_diagnostic(stats, gain, log_r_quiet, symh_min)
    log_r_fit = np.log([s.r_fit for s in inputs.storms])
    log_r_est = log_r_quiet + np.array([r.y_est for r in results])
    metadata = {
        "method_version": TRIAL17.method_version,
        "status": STATUS,
        "features": ",".join(FEATURES),
        "feature_source": "Phase 4 one-orbit H minutes of each storm window (SME only)",
        "gain": "fixed at Phase 4 gain_per_nt",
        "gain_per_nt": repr(gain),
        "tau_hours": repr(inputs.tau_hours),
        "quiet_groups": str(EXPECTED_GROUPS),
        "selection": "inner leave-one-group-out on ln R MSE; simplest candidate within one paired SE",
        "outer_rmse_log_density": repr(math.sqrt(float(np.mean([r.rmse ** 2 for r in results])))),
        "outer_rmse_log_r": repr(float(np.sqrt(np.mean((log_r_est - log_r_fit) ** 2)))),
        "outer_selection_counts": selection_summary(results),
        "trial14_rule_outer_rmse_log_density": repr(
            math.sqrt(float(np.mean([r.rmse ** 2 for r in old_rule])))),
        "trial14_rule_selection_counts": selection_summary(old_rule),
        "r_quiet_rmse_log_density": repr(event_rmse(stats, gain, log_r_quiet)),
        "r_quiet_rmse_log_r": repr(float(np.sqrt(np.mean((log_r_quiet - log_r_fit) ** 2)))),
        "r_fit_rmse_log_density": repr(event_rmse(stats, gain, log_r_fit)),
        **diagnostic,
        **inputs.sources,
    }
    write_sqlite(TRIAL17, inputs, storms, results, model, metadata)
    write_diagnostic(TRIAL17.output, [s.storm_id for s in inputs.storms], own_gain, mismatch)
    return metadata


if __name__ == "__main__":
    for name, value in build().items():
        print(f"{name}: {value}")
