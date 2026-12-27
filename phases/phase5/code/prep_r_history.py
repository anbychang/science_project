"""Build Phase 5 step 2: learn R from pseudo cutoffs away from storms, test once on the 25 storms.

Run from the project root with: python -B phases/phase5/code/prep_r_history.py
Needs the step 1 SQLite. Pseudo cutoffs near any storm are left out, so the storms stay unseen.
"""

import itertools
import math
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from phases.phase3.code.calc_sme_filter_and_orbit_average import sme_response  # noqa: E402
from phases.phase4.code.prep_storm_fit import START_US, STOP_US, minute_sme  # noqa: E402
from phases.phase5.code.calc_r_history import DAY, FEATURES, H_QUIET_NT, ORBIT_STEP, History, kalman_levels  # noqa: E402
from phases.phase5.code.calc_r_near import long_quiet_log_r  # noqa: E402
from phases.phase5.code.calc_storm_score import (CUTOFF_US, MinuteStats, quiet_groups,  # noqa: E402
                                                 scored_minutes, storm_minimum_us)
from phases.phase5.code.load_minutes import read_minutes  # noqa: E402
from phases.phase5.code.load_r_estimate_inputs import MINUTE_US, PHASE1, PHASE4, load_inputs, sha256_file  # noqa: E402
from phases.phase5.code.save_sqlite import write_sqlite  # noqa: E402

METHOD = "phase5_r_history"
ORBIT_R = Path("phases/phase5/data/sqlite/swarm_a_phase5_orbit_r_2023_2026.sqlite")
OUTPUT = Path("phases/phase5/data/sqlite/swarm_a_phase5_r_history_2023_2026.sqlite")
STATUS = ("retrospective; models learn from pseudo cutoffs away from the storms and are tested once"
          " on the 25 storm cutoffs; not a forecast")
PSEUDO_STEP_MIN = 6 * 60
SCORE_MARGIN_MIN = 95
HISTORY_DAYS = 31  # the 27-day mean plus margin
EXCLUDE_DAYS = 2  # extra gap between pseudo windows and storm windows
CV_GAP_DAYS = 27  # longest feature window; added to the answer span around each held-out month
MONTH_US = 30.4375 * 86_400_000_000
Q_GRID = (0.0005, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05)
R_GRID = (0.001, 0.003, 0.01, 0.03)
RIDGE_ALPHAS = (0.1, 1.0, 10.0, 100.0)
GB = dict(max_iter=300, learning_rate=0.05, max_depth=3, min_samples_leaf=30, random_state=0)
METHODS = ("R_near2", "Kalman", "Ridge", "gradient boosting")
COLUMNS = ("near2", "kalman", "ridge", "boosting")
SCHEMA = f"""
CREATE TABLE pseudo_sample (cutoff_time_us INTEGER PRIMARY KEY NOT NULL, month INTEGER NOT NULL,
    target_log_r REAL NOT NULL, {", ".join(f"{name} REAL" for name in FEATURES)}) WITHOUT ROWID;
CREATE TABLE storm_history_test (storm_id TEXT PRIMARY KEY NOT NULL, quiet_group INTEGER NOT NULL,
    log_r_after REAL NOT NULL, log_r_quiet REAL NOT NULL, log_r_near REAL NOT NULL,
    {", ".join(f"log_r_{c} REAL NOT NULL" for c in COLUMNS)},
    rmse_near REAL NOT NULL, {", ".join(f"rmse_{c} REAL NOT NULL" for c in COLUMNS)}) WITHOUT ROWID;
CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
"""


def paired_25(mse, base_mse) -> str:
    """Output: storms better, mean storm MSE difference and its SE; every storm weighs the same."""
    difference = mse - base_mse
    se = difference.std(ddof=1) / math.sqrt(len(difference))
    return f"storms better {int((difference < 0).sum())}/{len(difference)}, mean {difference.mean():+.4f}, SE {se:.4f}"


def rms(values) -> float:
    """Root mean square; raises on NaN so missing values never drop out silently."""
    values = np.asarray(values, dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("NaN in an error that should be complete.")
    return math.sqrt(float(np.mean(np.square(values))))


def read_history(inputs) -> tuple[History, dict]:
    """Output: History on the full minute clock, and the Phase 1 arrays it came from."""
    n = (STOP_US - START_US) // MINUTE_US
    with closing(sqlite3.connect("file::memory:", uri=True)) as db:
        db.execute(f"ATTACH DATABASE 'file:{PHASE1.as_posix()}?mode=ro' AS p1")
        db.execute(f"ATTACH DATABASE 'file:{ORBIT_R.as_posix()}?mode=ro' AS o")
        if float(db.execute("SELECT value FROM o.analysis_metadata WHERE name='gain_per_nt'").fetchone()[0]) \
                != inputs.gain_per_nt:
            raise ValueError("Step 1 used another G.")
        m = read_minutes(db)
        m["sme"] = minute_sme(db)
        quiet, log_r, quiet_orbit = np.full(n, np.nan), np.full(n, np.nan), np.zeros(n, bool)
        q = np.array(db.execute("SELECT time_us,rho_msis_quiet_kg_m3 FROM o.minute_quiet_msis").fetchall())
        r = np.array(db.execute("SELECT time_us,log_r_orbit,quiet_orbit_100nt FROM o.minute_orbit_r").fetchall())
    quiet[((q[:, 0] - START_US) // MINUTE_US).astype(int)] = q[:, 1]
    i = ((r[:, 0] - START_US) // MINUTE_US).astype(int)
    log_r[i], quiet_orbit[i] = r[:, 1], r[:, 2] == 1
    m["h"], m["quiet"] = sme_response(m["sme"], inputs.tau_hours), quiet
    return History(m["pairs"], m["rho_l2"], quiet, m["h"], log_r, quiet_orbit, m["f107"], m["sme"],
                   inputs.gain_per_nt), m


def ridge_fit(x, y, alpha):
    """Standardized ridge with an unpenalized intercept; missing features become the median."""
    center = np.nanmedian(x, axis=0)
    z0 = np.where(np.isfinite(x), x, center)
    mu, sd = z0.mean(axis=0), z0.std(axis=0)
    sd[sd == 0] = 1
    z = (z0 - mu) / sd
    coef = np.linalg.solve(z.T @ z + alpha * np.eye(z.shape[1]), z.T @ (y - y.mean()))
    return lambda nx: y.mean() + ((np.where(np.isfinite(nx), nx, center) - mu) / sd) @ coef


def boosting_fit(x, y):
    return HistGradientBoostingRegressor(**GB).fit(x, y).predict


def month_cv(fit, x, y, months, cuts, gap) -> float:
    """Output: RMSE when each month is predicted by a model trained on the other months.
    Training samples within `gap` minutes of the held-out month are dropped, so no answer minute is shared."""
    error = np.empty(len(y))
    for m in np.unique(months):
        test = months == m
        train = (cuts < cuts[test].min() - gap) | (cuts > cuts[test].max() + gap)
        error[test] = fit(x[train], y[train])(x[test]) - y[test]
    return rms(error)


def build() -> dict[str, str]:
    inputs = load_inputs()
    gain, storms = inputs.gain_per_nt, inputs.storms
    history, m = read_history(inputs)

    # storm cutoffs, score windows, R_after and the plan's R_near
    with closing(sqlite3.connect("file::memory:", uri=True)) as db:
        db.execute(f"ATTACH DATABASE 'file:{PHASE1.as_posix()}?mode=ro' AS p1")
        db.execute(f"ATTACH DATABASE 'file:{PHASE4.as_posix()}?mode=ro' AS p4")
        storm_cut = np.array([(storm_minimum_us(db, s.storm_id) - CUTOFF_US - START_US) // MINUTE_US
                              for s in storms], dtype=np.int64)
        storm_end = np.array([(db.execute("SELECT max(minute_time_us) FROM p4.storm_orbit_minute"
                                          " WHERE storm_id=?", (s.storm_id,)).fetchone()[0] - START_US)
                              // MINUTE_US + 1 for s in storms], dtype=np.int64)
        scored = [scored_minutes(db, s.storm_id, START_US + int(c) * MINUTE_US) for s, c in zip(storms, storm_cut)]
    stats = [MinuteStats.from_minutes(x["z"], x["h"]) for x in scored]
    log_r_after = np.array([s.log_r_fit(gain) for s in stats])
    check = np.array([history.target(c + SCORE_MARGIN_MIN, e) for c, e in zip(storm_cut, storm_end)]) - log_r_after
    if not np.all(np.abs(check) <= 1e-6):
        raise ValueError("Step 1 orbit ln R does not reproduce the storm R_after.")
    log_r_near = np.array([long_quiet_log_r(*(m[k][c - DAY:c] for k in ("u", "pairs", "rho_l2", "quiet", "h")),
                                            gain, H_QUIET_NT)[0] for c in storm_cut])
    log_r_quiet = np.log([s.r_quiet for s in storms])
    log_r_near = np.where(np.isfinite(log_r_near), log_r_near, log_r_quiet)

    # pseudo cutoffs: at least one score span plus 2 days from every storm cutoff
    span = int(np.median(storm_end - storm_cut))
    cuts = np.arange(HISTORY_DAYS * DAY, history.n - span, PSEUDO_STEP_MIN, dtype=np.int64)
    cuts = cuts[np.all(np.abs(cuts[:, None] - storm_cut) >= span + EXCLUDE_DAYS * DAY, axis=1)]
    target = np.array([history.target(c + SCORE_MARGIN_MIN, c + span) for c in cuts])
    keep = np.isfinite(target) & np.isfinite([history.near2(c)[0] for c in cuts])
    cuts, target = cuts[keep], target[keep]
    months = ((START_US + cuts * MINUTE_US) // MONTH_US).astype(int)
    gap = span + CV_GAP_DAYS * DAY

    # Kalman filter: q and r chosen on the pseudo samples only
    obs = np.flatnonzero(np.isfinite(history.quiet_r))
    obs = obs[obs % ORBIT_STEP == 0]
    q_best, r_best = min(itertools.product(Q_GRID, R_GRID),
                         key=lambda qr: rms(kalman_levels(obs, history.log_r[obs], *qr, cuts) - target))
    level, level_storm = (kalman_levels(obs, history.log_r[obs], q_best, r_best, c) for c in (cuts, storm_cut))

    x = np.array([history.features(c, lv) for c, lv in zip(cuts, level)])
    xs = np.array([history.features(c, lv) for c, lv in zip(storm_cut, level_storm)])
    y = target - x[:, 0]
    ridge_cv = {a: month_cv(lambda tx, ty, a=a: ridge_fit(tx, ty, a), x, y, months, cuts, gap) for a in RIDGE_ALPHAS}
    alpha = min(ridge_cv, key=ridge_cv.get)
    pseudo = {"R_near2": rms(y), "Kalman": rms(level - target), f"Ridge alpha={alpha:g}": ridge_cv[alpha],
              "gradient boosting": month_cv(boosting_fit, x, y, months, cuts, gap)}

    est = {"R_quiet": log_r_quiet, "R_near (plan, 1 d)": log_r_near, "R_near2": xs[:, 0], "Kalman": level_storm,
           "Ridge": xs[:, 0] + ridge_fit(x, y, alpha)(xs), "gradient boosting": xs[:, 0] + boosting_fit(x, y)(xs)}
    mse = {k: np.array([s.mse(gain, v) for s, v in zip(stats, lr)]) for k, lr in est.items()}
    groups = quiet_groups([s.quiet_period_us for s in storms])
    lines = [f"{k}: {math.sqrt(v.mean()):.6f} (ln R vs R_after {rms(est[k] - log_r_after):.4f})" for k, v in mse.items()]
    lines += [f"{k} vs {ref}: {paired_25(mse[k], mse[ref])}"
              for k in METHODS[1:] for ref in ("R_near2", "R_near (plan, 1 d)")]
    metadata = {
        "method_version": METHOD,
        "status": STATUS,
        "pseudo_samples": f"{len(cuts)} cutoffs every {PSEUDO_STEP_MIN // 60} h, at least {EXCLUDE_DAYS} d plus one"
                          f" score span from every storm cutoff; {len(np.unique(months))} months",
        "target": f"mean per-minute orbit ln R in [cutoff + {SCORE_MARGIN_MIN} min, cutoff + {span} min)"
                  " (the storm score span); for storms it equals R_after",
        "features": ",".join(FEATURES),
        "kalman": f"local level; q {q_best:g} per day, r {r_best:g}; one quiet orbit every {ORBIT_STEP} min"
                  f" ({len(obs)} observations); chosen on pseudo samples",
        "cv": f"leave one month out; training samples within {span} min + {CV_GAP_DAYS} d of the held-out month"
              " are dropped; Kalman q and r are chosen on all pseudo samples",
        "pseudo_rmse_log_r": "; ".join(f"{k}: {v:.4f}" for k, v in pseudo.items()),
        "ridge_alpha_cv": "; ".join(f"{a:g}: {v:.4f}" for a, v in ridge_cv.items()),
        "gain_per_nt": repr(gain),
        "msis_rmse_after_cutoff": repr(rms([rms(s["z"] - s["msis"]) for s in scored])),
        "best_constant_r_rmse_after_cutoff": repr(math.sqrt(np.mean([s.mse(gain, s.log_r_fit(gain)) for s in stats]))),
        "storm_scores": "; ".join(lines),
        "orbit_r_sha256": sha256_file(ORBIT_R),
        **inputs.sources,
    }
    write_sqlite(OUTPUT, SCHEMA, {
        "pseudo_sample": [(int(START_US + c * MINUTE_US), int(mo), float(t),
                           *(float(v) if np.isfinite(v) else None for v in row))
                          for c, mo, t, row in zip(cuts, months, target, x)],
        "storm_history_test": [(s.storm_id, int(groups[j]), float(log_r_after[j]), float(log_r_quiet[j]),
                                float(log_r_near[j]), *(float(est[k][j]) for k in METHODS),
                                math.sqrt(mse["R_near (plan, 1 d)"][j]), *(math.sqrt(mse[k][j]) for k in METHODS)) for j, s in enumerate(storms)],
        "analysis_metadata": metadata.items(),
    })
    return metadata


if __name__ == "__main__":
    os.chdir(ROOT)
    for name, value in build().items():
        if name in ("storm_scores", "pseudo_rmse_log_r"):
            print(name + ":\n  " + value.replace("; ", "\n  "))
        elif not name.endswith("sha256") and name != "status":
            print(f"{name}: {value}")
