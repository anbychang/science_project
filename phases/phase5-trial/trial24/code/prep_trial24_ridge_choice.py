"""Build Phase 5 Trial 24: Ridge learns how much to trust R_near2 (100 nT) against R_quiet.

Run from the project root with: python -B phases/phase5-trial/trial24/code/prep_trial24_ridge_choice.py
Scores use only Phase 4 orbit minutes whose whole orbit is after the cutoff.
"""

import math
import os
import sqlite3
import sys
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
TRIALS = ROOT / "phases/phase5-trial"
for folder in (ROOT, TRIALS / "trial20/code", TRIALS / "trial14/code", TRIALS / "trial21/code",
               TRIALS / "trial23/code", TRIALS / "trial24/code"):
    sys.path.insert(0, str(folder))

from phases.phase5.code.calc_r_near import long_quiet_log_r  # noqa: E402
from calc_near2 import BLOCK_MINUTES, H_MAX_NT, MIN_COVERAGE, nearest_block_log_r  # noqa: E402
from phases.phase5.code.calc_storm_score import (CUTOFF_US, MinuteStats, paired_summary,  # noqa: E402
    quiet_groups, scored_minutes, storm_minimum_us)
from calc_ridge_choice import FEATURES, block_features, candidate_list, choose, fit, group_errors  # noqa: E402
from phases.phase5.code.load_r_estimate_inputs import MINUTE_US, PHASE1, PHASE4, load_inputs  # noqa: E402
from prep_r_estimate import EXPECTED_GROUPS, check_phase4  # noqa: E402
from prep_trial20_long_quiet import span_minutes  # noqa: E402
from prep_trial21_near_quiet import DAY_US  # noqa: E402

from phases.phase3.code.calc_sme_filter_and_orbit_average import sme_response  # noqa: E402
from phases.phase3.code.prep_quiet_baseline import quiet_density_by_minute  # noqa: E402
from phases.phase4.code.prep_storm_fit import START_US, minute_sme  # noqa: E402

METHOD = "phase5_trial24_ridge_choice"
OUTPUT = Path("phases/phase5-trial/trial24/data/sqlite/swarm_a_phase5_trial24_ridge_choice.sqlite")
STATUS = ("retrospective post-storm estimate from L2 that ends 24 h before the storm minimum;"
          " scored after the cutoff; not a forecast")
SEARCH_LIMIT_DAYS = 60  # safety stop only; every block is far nearer
R_NEAR_DAYS = 1.0  # the plan's R_near, recomputed here only for comparison


def find_block(db, response, cutoff_us, gain):
    """Output: Phase 1 rows of the nearest quiet 3-orbit block and its end in days before the cutoff.
    The scan uses L2, pairs and H; quiet MSIS is checked after it is computed."""
    start = max(START_US, cutoff_us - SEARCH_LIMIT_DAYS * DAY_US)
    rows = db.execute("SELECT minute_time_us,paired_sample_count,rho_l2_kg_m3,f107_sfu"
                      " FROM p1.swarm_a_minute_features WHERE minute_time_us>=? AND minute_time_us<?"
                      " ORDER BY minute_time_us", (start, cutoff_us)).fetchall()
    t = np.array([r[0] for r in rows], dtype=np.int64)
    pairs = np.array([r[1] or 0 for r in rows])
    l2 = np.array([np.nan if r[2] is None else r[2] for r in rows])
    f107 = np.array([np.nan if r[3] is None else r[3] for r in rows])
    h = response[(t - START_US) // MINUTE_US]
    _, before = nearest_block_log_r(pairs, l2, np.ones(len(t)), h, gain)
    if not math.isfinite(before):
        raise ValueError(f"No quiet 3-orbit block within {SEARCH_LIMIT_DAYS} d before {cutoff_us}.")
    end = len(t) - int(before)
    part = slice(end - BLOCK_MINUTES, end)
    last_day = t >= cutoff_us - DAY_US
    return {"time_us": t[part], "pairs": pairs[part], "rho_l2": l2[part], "h_nt": h[part],
            "f107_block": float(np.nanmean(f107[part])), "f107_cutoff": float(np.nanmean(f107[last_day])),
            "age_days": before / 1440}


def write_sqlite(rows_feature, rows_outer, rows_final, metadata) -> None:
    """Write to a temporary file, check it, then replace the output."""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(suffix=".sqlite", dir=OUTPUT.parent)
    os.close(handle)
    feature_columns = ", ".join(f"{name} REAL NOT NULL" for name in FEATURES)
    try:
        with closing(sqlite3.connect(temp_name)) as db:
            db.executescript(f"""
                CREATE TABLE storm_choice_feature (
                    storm_id TEXT PRIMARY KEY NOT NULL, quiet_group INTEGER NOT NULL,
                    log_r_near2 REAL NOT NULL, log_r_quiet_input REAL NOT NULL,
                    log_r_after REAL NOT NULL, block_end_time_us INTEGER NOT NULL,
                    {feature_columns}) WITHOUT ROWID;
                CREATE TABLE storm_choice_outer (
                    storm_id TEXT PRIMARY KEY NOT NULL, outer_group INTEGER NOT NULL,
                    candidate TEXT NOT NULL, log_r_est REAL NOT NULL,
                    rmse_log_density_after_cutoff REAL NOT NULL) WITHOUT ROWID;
                CREATE TABLE final_model (term TEXT PRIMARY KEY NOT NULL, value REAL NOT NULL) WITHOUT ROWID;
                CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
            """)
            db.executemany(f"INSERT INTO storm_choice_feature VALUES ({','.join('?' * (6 + len(FEATURES)))})",
                           rows_feature)
            db.executemany("INSERT INTO storm_choice_outer VALUES (?,?,?,?,?)", rows_outer)
            db.executemany("INSERT INTO final_model VALUES (?,?)", rows_final)
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", metadata.items())
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Trial 24 SQLite integrity check failed.")
        os.replace(temp_name, OUTPUT)
    finally:
        Path(temp_name).unlink(missing_ok=True)


def collect() -> dict:
    """Output: per-storm ln R_near2, ln R_quiet, ln R_after, ln R_near, the features, quiet groups,
    minute stats, block end times and the scored minutes. Shared with Trial 25."""
    inputs = load_inputs()
    check_phase4([MinuteStats.from_minutes(s.log_density_ratio, s.h_orbit_nt) for s in inputs.storms],
                 inputs)
    groups = quiet_groups([s.quiet_period_us for s in inputs.storms])
    if len(np.unique(groups)) != EXPECTED_GROUPS:
        raise ValueError("Expected 20 quiet groups.")
    gain = inputs.gain_per_nt
    with closing(sqlite3.connect("file::memory:", uri=True)) as db:
        db.execute(f"ATTACH DATABASE 'file:{PHASE1.as_posix()}?mode=ro' AS p1")
        db.execute(f"ATTACH DATABASE 'file:{PHASE4.as_posix()}?mode=ro' AS p4")
        cutoffs = [storm_minimum_us(db, s.storm_id) - CUTOFF_US for s in inputs.storms]
        response = sme_response(minute_sme(db), inputs.tau_hours)
        blocks = [find_block(db, response, end, gain) for end in cutoffs]
        db.execute("CREATE TEMP TABLE needed_minutes (minute_time_us INTEGER PRIMARY KEY)")
        for block, end in zip(blocks, cutoffs):
            db.executemany("INSERT OR IGNORE INTO needed_minutes VALUES (?)",
                           [(int(t),) for t in block["time_us"]]
                           + [(t,) for t in range(end - int(R_NEAR_DAYS * DAY_US), end, MINUTE_US)])
        quiet_msis = quiet_density_by_minute(db)
        spans = [span_minutes(db, end, response, quiet_msis, R_NEAR_DAYS) for end in cutoffs]
        scored = [scored_minutes(db, s.storm_id, end) for s, end in zip(inputs.storms, cutoffs)]

    stats = [MinuteStats.from_minutes(m["z"], m["h"]) for m in scored]
    n = len(stats)
    log_r_quiet = np.log([s.r_quiet for s in inputs.storms])
    log_r_after = np.array([s.log_r_fit(gain) for s in stats])
    log_r_near2, log_r_near, x = np.empty(n), np.empty(n), np.empty((n, len(FEATURES)))
    for j, (storm, block, minutes, end) in enumerate(zip(inputs.storms, blocks, spans, cutoffs)):
        quiet = np.array([quiet_msis.get(int(t), np.nan) for t in block["time_us"]])
        b = block_features(block["pairs"], block["rho_l2"], quiet, block["h_nt"], gain)
        if b["coverage"] < MIN_COVERAGE or b["max_abs_h_nt"] > H_MAX_NT:
            raise ValueError(f"{storm.storm_id}: block fails the coverage or |H| rule after quiet MSIS.")
        log_r_near2[j] = b["log_r"]
        d = b["log_r"] - log_r_quiet[j]
        quiet_age = (end - storm.quiet_period_us[1]) / DAY_US
        x[j] = (d, log_r_quiet[j], b["r_std"], block["age_days"], b["mean_abs_h_nt"], b["max_abs_h_nt"],
                b["coverage"], math.log(block["f107_cutoff"] / block["f107_block"]), quiet_age,
                d * block["age_days"])
        found, _ = long_quiet_log_r(minutes["u_rad"], minutes["pairs"], minutes["rho_l2"],
                                    minutes["rho_quiet"], minutes["h_nt"], gain, H_MAX_NT)
        log_r_near[j] = found if math.isfinite(found) else log_r_quiet[j]
    return {"inputs": inputs, "groups": groups, "gain": gain, "stats": stats, "scored": scored,
            "blocks": blocks, "log_r_quiet": log_r_quiet, "log_r_after": log_r_after,
            "log_r_near2": log_r_near2, "log_r_near": log_r_near, "x": x}


def build() -> dict[str, str]:
    """Output: metadata written to the Trial 24 SQLite."""
    data = collect()
    inputs, groups, gain, stats, scored, blocks, x = (
        data[k] for k in ("inputs", "groups", "gain", "stats", "scored", "blocks", "x"))
    log_r_quiet, log_r_after, log_r_near2, log_r_near = (
        data[k] for k in ("log_r_quiet", "log_r_after", "log_r_near2", "log_r_near"))
    n = len(stats)
    base = (log_r_near2 + log_r_quiet) / 2
    y = log_r_after - base

    candidates = candidate_list()
    unique = np.unique(groups)
    outer_rows, chosen_by_group, outer_log_r = [], {}, np.empty(n)
    for group in unique:
        test = groups == group
        inner = group_errors(candidates, x[~test], y[~test], groups[~test])
        chosen = choose(candidates, inner)
        chosen_by_group[group] = chosen
        outer_log_r[test] = base[test] + fit(chosen, x[~test], y[~test])(x[test])
    final = choose(candidates, group_errors(candidates, x, y, groups))

    def storm_mse(log_r):
        return np.array([s.mse(gain, lr) for s, lr in zip(stats, log_r)])

    by_group = lambda values: np.array([values[groups == g].mean() for g in unique])  # noqa: E731
    rms = lambda values: math.sqrt(float(np.mean(values)))  # noqa: E731
    references = {"R_quiet": log_r_quiet, "R_near2": log_r_near2, "R_near (plan, 1 d)": log_r_near,
                  "midpoint (M0)": base}
    mse_ref = {k: storm_mse(v) for k, v in references.items()}
    mse_outer = storm_mse(outer_log_r)
    for j, (storm, group) in enumerate(zip(inputs.storms, groups)):
        outer_rows.append((storm.storm_id, int(group), chosen_by_group[group].label(),
                           float(outer_log_r[j]), math.sqrt(mse_outer[j])))
    lines = [f"{k}: {rms(v):.6f} (ln R vs R_after {rms((references[k] - log_r_after) ** 2):.4f})"
             for k, v in mse_ref.items()]
    for k in ("R_quiet", "R_near2", "R_near (plan, 1 d)"):
        lines.append(f"outer vs {k}: {paired_summary(by_group(mse_outer), by_group(mse_ref[k]))},"
                     f" storms better {int((mse_outer < mse_ref[k]).sum())}/25")

    # final model in original units: target = intercept + sum coef * (x - center) / scale
    final_rows = [("intercept", float(y.mean()))]
    cols = list(final.columns())
    if cols:
        center, scale = x[:, cols].mean(axis=0), x[:, cols].std(axis=0)
        z = (x[:, cols] - center) / scale
        coef = np.linalg.solve(z.T @ z + final.alpha * np.eye(len(cols)), z.T @ (y - y.mean()))
        for c, ce, sc, co in zip(cols, center, scale, coef):
            final_rows += [(f"coef_std:{FEATURES[c]}", float(co)), (f"center:{FEATURES[c]}", float(ce)),
                           (f"scale:{FEATURES[c]}", float(sc))]
    msis = rms([np.mean((m["z"] - m["msis"]) ** 2) for m in scored])
    ceiling = rms(storm_mse(np.log([s.r_fit for s in inputs.storms])))
    outer = rms(mse_outer)
    metadata = {
        "method_version": METHOD,
        "status": STATUS,
        "cutoff": "storm_id SYM-H minimum minus 24 h; L2 only before it",
        "r_near2_rule": f"latest {BLOCK_MINUTES}-minute block before the cutoff, every minute |H| <= {H_MAX_NT:g} nT,"
                        " >= 80% usable minutes; pair-weighted ln(L2/quiet) - G*H; no lookback limit"
                        f" (safety stop {SEARCH_LIMIT_DAYS} d, never reached)",
        "model": "ln R_est = (ln R_near2 + ln R_quiet)/2 + Ridge(standardized features); target ln R_after - midpoint",
        "features": ",".join(FEATURES),
        "selection": "outer leave one quiet group out; inner leave one group out on ln R MSE;"
                     " simplest within one paired SE (feature count, then stronger penalty)",
        "score_minutes": "Phase 4 orbit minutes at or after cutoff + 95 min",
        "gain_per_nt": repr(gain),
        "tau_hours": repr(inputs.tau_hours),
        "scored_minute_count": str(sum(s.count for s in stats)),
        "outer_rmse_log_density_after_cutoff": repr(outer),
        "outer_rmse_log_r": repr(rms((outer_log_r - log_r_after) ** 2)),
        "outer_selection_counts": "; ".join(f"{c.label()}: {k}" for c, k in Counter(chosen_by_group.values()).most_common()),
        "msis_rmse_after_cutoff": repr(msis),
        "r_fit_rmse_after_cutoff": repr(ceiling),
        "gap_closed_msis_to_r_fit": repr((msis - outer) / (msis - ceiling)),
        "final_model": final.label(),
        "reference_scores": "; ".join(lines),
        "block_age_days_median_max": f"{np.median(x[:, 3]):.2f}, {x[:, 3].max():.2f}",
        **inputs.sources,
    }
    feature_rows = [(s.storm_id, int(g), float(log_r_near2[j]), float(log_r_quiet[j]), float(log_r_after[j]),
                     int(blocks[j]["time_us"][-1]) + MINUTE_US, *map(float, x[j]))
                    for j, (s, g) in enumerate(zip(inputs.storms, groups))]
    write_sqlite(feature_rows, outer_rows, final_rows, metadata)
    return metadata


if __name__ == "__main__":
    os.chdir(ROOT)
    for name, value in build().items():
        if name == "reference_scores":
            print(name + ":\n  " + value.replace("; ", "\n  "))
        elif not name.endswith("sha256") and name not in ("status", "r_near2_rule", "model"):
            print(f"{name}: {value}")
