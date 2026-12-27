"""Build Phase 5 Trial 23: R_near2 from the quiet 3-orbit block nearest before the cutoff.

Run from the project root with: python -B phases/phase5-trial/trial23/code/prep_trial23_near2.py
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
               TRIALS / "trial23/code"):
    sys.path.insert(0, str(folder))

from phases.phase5.code.calc_r_near import long_quiet_log_r  # noqa: E402
from calc_near2 import BLOCK_MINUTES, H_MAX_NT, R_QUIET, Lookback, choose, nearest_block_log_r  # noqa: E402
from phases.phase5.code.calc_storm_score import (CUTOFF_US, MinuteStats, paired_summary,  # noqa: E402
    quiet_groups, scored_minutes, storm_minimum_us)
from phases.phase5.code.load_r_estimate_inputs import MINUTE_US, PHASE1, PHASE4, load_inputs  # noqa: E402
from prep_r_estimate import EXPECTED_GROUPS, check_phase4  # noqa: E402
from prep_trial20_long_quiet import span_minutes  # noqa: E402
from prep_trial21_near_quiet import DAY_US  # noqa: E402

from phases.phase3.code.calc_sme_filter_and_orbit_average import sme_response  # noqa: E402
from phases.phase3.code.prep_quiet_baseline import quiet_density_by_minute  # noqa: E402
from phases.phase4.code.prep_storm_fit import minute_sme  # noqa: E402

METHOD = "phase5_trial23_near2"
OUTPUT = Path("phases/phase5-trial/trial23/data/sqlite/swarm_a_phase5_trial23_near2.sqlite")
STATUS = ("retrospective post-storm estimate from L2 that ends 24 h before the storm minimum;"
          " scored after the cutoff; not a forecast")
CANDIDATES = [R_QUIET, Lookback(2.0), Lookback(7.0)]
R_NEAR_DAYS = 1.0  # the plan's R_near, recomputed here only for comparison


def write_sqlite(rows_estimate, rows_outer, metadata) -> None:
    """Write to a temporary file, check it, then replace the output."""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(suffix=".sqlite", dir=OUTPUT.parent)
    os.close(handle)
    try:
        with closing(sqlite3.connect(temp_name)) as db:
            db.executescript("""
                CREATE TABLE storm_near2 (
                    storm_id TEXT NOT NULL, lookback_days REAL NOT NULL, log_r_est REAL NOT NULL,
                    block_found INTEGER NOT NULL, block_end_minutes_before_cutoff REAL,
                    rmse_log_density_after_cutoff REAL NOT NULL,
                    PRIMARY KEY(storm_id, lookback_days)) WITHOUT ROWID;
                CREATE TABLE storm_near2_outer (
                    storm_id TEXT PRIMARY KEY NOT NULL, outer_group INTEGER NOT NULL,
                    cutoff_time_us INTEGER NOT NULL, scored_minutes INTEGER NOT NULL,
                    lookback_days REAL NOT NULL, rmse_log_density_after_cutoff REAL NOT NULL) WITHOUT ROWID;
                CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
            """)
            db.executemany("INSERT INTO storm_near2 VALUES (?,?,?,?,?,?)", rows_estimate)
            db.executemany("INSERT INTO storm_near2_outer VALUES (?,?,?,?,?,?)", rows_outer)
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", metadata.items())
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Trial 23 SQLite integrity check failed.")
        os.replace(temp_name, OUTPUT)
    finally:
        Path(temp_name).unlink(missing_ok=True)


def build() -> dict[str, str]:
    """Output: metadata written to the Trial 23 SQLite."""
    inputs = load_inputs()
    check_phase4([MinuteStats.from_minutes(s.log_density_ratio, s.h_orbit_nt) for s in inputs.storms],
                 inputs)
    groups = quiet_groups([s.quiet_period_us for s in inputs.storms])
    if len(np.unique(groups)) != EXPECTED_GROUPS:
        raise ValueError("Expected 20 quiet groups.")
    gain = inputs.gain_per_nt
    longest = max(c.days for c in CANDIDATES)
    with closing(sqlite3.connect("file::memory:", uri=True)) as db:
        db.execute(f"ATTACH DATABASE 'file:{PHASE1.as_posix()}?mode=ro' AS p1")
        db.execute(f"ATTACH DATABASE 'file:{PHASE4.as_posix()}?mode=ro' AS p4")
        cutoffs = [storm_minimum_us(db, s.storm_id) - CUTOFF_US for s in inputs.storms]
        response = sme_response(minute_sme(db), inputs.tau_hours)
        db.execute("CREATE TEMP TABLE needed_minutes (minute_time_us INTEGER PRIMARY KEY)")
        for end in cutoffs:
            db.executemany("INSERT OR IGNORE INTO needed_minutes VALUES (?)",
                           ((t,) for t in range(end - int(longest * DAY_US), end, MINUTE_US)))
        quiet_msis = quiet_density_by_minute(db)
        spans = [span_minutes(db, end, response, quiet_msis, longest) for end in cutoffs]
        scored = [scored_minutes(db, s.storm_id, end) for s, end in zip(inputs.storms, cutoffs)]

    stats = [MinuteStats.from_minutes(m["z"], m["h"]) for m in scored]
    n = len(stats)
    log_r = np.empty((len(CANDIDATES), n))
    before = np.full((len(CANDIDATES), n), np.nan)
    log_r_near = np.empty(n)
    for j, (storm, minutes, end) in enumerate(zip(inputs.storms, spans, cutoffs)):
        fallback = math.log(storm.r_quiet)
        for i, c in enumerate(CANDIDATES):
            log_r[i, j] = fallback
            if c != R_QUIET:
                keep = minutes["time_us"] >= end - int(c.days * DAY_US)
                value, minutes_before = nearest_block_log_r(
                    minutes["pairs"][keep], minutes["rho_l2"][keep], minutes["rho_quiet"][keep],
                    minutes["h_nt"][keep], gain)
                if math.isfinite(value):
                    log_r[i, j], before[i, j] = value, minutes_before
        keep = minutes["time_us"] >= end - int(R_NEAR_DAYS * DAY_US)
        found, _ = long_quiet_log_r(minutes["u_rad"][keep], minutes["pairs"][keep],
                                    minutes["rho_l2"][keep], minutes["rho_quiet"][keep],
                                    minutes["h_nt"][keep], gain, H_MAX_NT)
        log_r_near[j] = found if math.isfinite(found) else fallback

    mse = np.array([[stats[j].mse(gain, log_r[i, j]) for j in range(n)] for i in range(len(CANDIDATES))])
    mse_near = np.array([stats[j].mse(gain, log_r_near[j]) for j in range(n)])
    unique = np.unique(groups)
    by_group = lambda values: np.array([values[groups == g].mean() for g in unique])  # noqa: E731
    group_mse = np.column_stack([mse[:, groups == g].mean(axis=1) for g in unique])

    outer_rows, chosen_by_group, outer_mse = [], {}, np.empty(n)
    for k, group in enumerate(unique):
        chosen = choose(CANDIDATES, np.delete(group_mse, k, axis=1))
        chosen_by_group[group] = chosen
        i = CANDIDATES.index(chosen)
        for j in np.flatnonzero(groups == group):
            outer_mse[j] = mse[i, j]
            outer_rows.append((inputs.storms[j].storm_id, int(group), cutoffs[j], stats[j].count,
                               chosen.days, math.sqrt(mse[i, j])))
    final = choose(CANDIDATES, group_mse)
    log_r_fit = np.log([s.r_fit for s in inputs.storms])
    log_r_after = np.array([s.log_r_fit(gain) for s in stats])
    rms = lambda values: math.sqrt(float(np.mean(values)))  # noqa: E731
    msis = rms([np.mean((m["z"] - m["msis"]) ** 2) for m in scored])
    ceiling_full = rms([s.mse(gain, lr) for s, lr in zip(stats, log_r_fit)])
    outer = rms(outer_mse)
    near_found = log_r_near != np.log([s.r_quiet for s in inputs.storms])

    def describe(label, storm_mse, values, found):
        return (f"{label}: {rms(storm_mse):.6f} (ln R vs R_after {rms((values - log_r_after) ** 2):.4f};"
                f" vs R_quiet {paired_summary(by_group(storm_mse), group_mse[0])};"
                f" vs R_near {paired_summary(by_group(storm_mse), by_group(mse_near))};"
                f" storms with a block {int(found.sum())}/25)")

    lines = [describe(c.label(), mse[i], log_r[i], np.isfinite(before[i])) for i, c in enumerate(CANDIDATES)]
    lines.append(describe("R_near (plan, 1 d)", mse_near, log_r_near, near_found))
    lines.append(f"outer (selected): {outer:.6f} (vs R_quiet {paired_summary(by_group(outer_mse), group_mse[0])};"
                 f" vs R_near {paired_summary(by_group(outer_mse), by_group(mse_near))})")
    metadata = {
        "method_version": METHOD,
        "status": STATUS,
        "cutoff": "storm_id SYM-H minimum minus 24 h; L2 only before it",
        "block_rule": f"latest {BLOCK_MINUTES}-minute block ending at or before the cutoff and starting"
                      f" within the lookback; every minute |H| <= {H_MAX_NT:g} nT; >= 80% minutes with L2,"
                      " quiet MSIS and H; pair-weighted ln(L2/quiet) - G*H; fallback R_quiet",
        "score_minutes": "Phase 4 orbit minutes at or after cutoff + 95 min",
        "selection": "leave one quiet group out; on training groups, simplest lookback within one paired SE"
                     " of the best (group-mean storm MSE); R_quiet is simplest",
        "gain_per_nt": repr(gain),
        "tau_hours": repr(inputs.tau_hours),
        "scored_minute_count": str(sum(s.count for s in stats)),
        "outer_rmse_log_density_after_cutoff": repr(outer),
        "outer_selection_counts": "; ".join(
            f"{c.label()}: {k}" for c, k in Counter(chosen_by_group.values()).most_common()),
        "msis_rmse_after_cutoff": repr(msis),
        "r_quiet_rmse_after_cutoff": repr(math.sqrt(mse[0].mean())),
        "r_near_rmse_after_cutoff": repr(rms(mse_near)),
        "r_fit_rmse_after_cutoff": repr(ceiling_full),
        "gap_closed_msis_to_r_fit": repr((msis - outer) / (msis - ceiling_full)),
        "final_model": final.label(),
        "candidate_scores": "; ".join(lines),
        **inputs.sources,
    }
    estimate_rows = [(inputs.storms[j].storm_id, c.days, float(log_r[i, j]), int(np.isfinite(before[i, j])),
                      None if not np.isfinite(before[i, j]) else float(before[i, j]), math.sqrt(mse[i, j]))
                     for i, c in enumerate(CANDIDATES) for j in range(n)]
    write_sqlite(estimate_rows, outer_rows, metadata)
    return metadata


if __name__ == "__main__":
    os.chdir(ROOT)
    for name, value in build().items():
        if name == "candidate_scores":
            print(name + ":\n  " + value.replace("; R", "\n  R").replace("; outer", "\n  outer"))
        elif not name.endswith("sha256") and name not in ("status", "block_rule"):
            print(f"{name}: {value}")
