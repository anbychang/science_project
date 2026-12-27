"""Build Phase 5 Trial 21: relaxed quiet orbits that end 24 h before the storm minimum.

Run from the project root with: python -B phases/phase5-trial/trial21/code/prep_trial21_near_quiet.py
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
for folder in (ROOT, TRIALS / "trial20/code", TRIALS / "trial14/code", TRIALS / "trial21/code"):
    sys.path.insert(0, str(folder))

from calc_long_quiet import R_QUIET, Span, choose  # noqa: E402
from phases.phase5.code.calc_r_near import long_quiet_log_r  # noqa: E402
from phases.phase5.code.calc_storm_score import (CUTOFF_US, MinuteStats,  # noqa: E402
    quiet_groups, scored_minutes, storm_minimum_us)
from phases.phase5.code.load_r_estimate_inputs import MINUTE_US, PHASE1, PHASE4, load_inputs  # noqa: E402
from prep_r_estimate import EXPECTED_GROUPS, check_phase4  # noqa: E402
from prep_trial20_long_quiet import span_minutes  # noqa: E402

from phases.phase3.code.calc_sme_filter_and_orbit_average import sme_response  # noqa: E402
from phases.phase3.code.prep_quiet_baseline import quiet_density_by_minute  # noqa: E402
from phases.phase4.code.prep_storm_fit import minute_sme  # noqa: E402

METHOD = "phase5_trial21_near_quiet"
OUTPUT = Path("phases/phase5-trial/trial21/data/sqlite/swarm_a_phase5_trial21_near_quiet.sqlite")
STATUS = ("retrospective post-storm estimate from L2 that ends 24 h before the storm minimum;"
          " scored after the cutoff; not a forecast")
DAYS = (0.5, 1.0, 2.0, 3.0)
H_MAX_NT = (25.0, 50.0, 100.0)
DAY_US = 86_400_000_000


def candidate_list() -> list[Span]:
    return [R_QUIET] + [Span(d, h) for d in DAYS for h in H_MAX_NT]


def write_sqlite(rows_estimate, rows_outer, metadata) -> None:
    """Write to a temporary file, check it, then replace the output."""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(suffix=".sqlite", dir=OUTPUT.parent)
    os.close(handle)
    try:
        with closing(sqlite3.connect(temp_name)) as db:
            db.executescript("""
                CREATE TABLE storm_near_quiet (
                    storm_id TEXT NOT NULL, span_days REAL NOT NULL, h_max_nt REAL NOT NULL,
                    log_r_est REAL NOT NULL, independent_orbits INTEGER NOT NULL,
                    rmse_log_density_after_cutoff REAL NOT NULL,
                    PRIMARY KEY(storm_id, span_days, h_max_nt)) WITHOUT ROWID;
                CREATE TABLE storm_near_quiet_outer (
                    storm_id TEXT PRIMARY KEY NOT NULL, outer_group INTEGER NOT NULL,
                    cutoff_time_us INTEGER NOT NULL, scored_minutes INTEGER NOT NULL,
                    span_days REAL NOT NULL, h_max_nt REAL NOT NULL,
                    rmse_log_density_after_cutoff REAL NOT NULL) WITHOUT ROWID;
                CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
            """)
            db.executemany("INSERT INTO storm_near_quiet VALUES (?,?,?,?,?,?)", rows_estimate)
            db.executemany("INSERT INTO storm_near_quiet_outer VALUES (?,?,?,?,?,?,?)", rows_outer)
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", metadata.items())
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Trial 21 SQLite integrity check failed.")
        os.replace(temp_name, OUTPUT)
    finally:
        Path(temp_name).unlink(missing_ok=True)


def build() -> dict[str, str]:
    """Output: metadata written to the Trial 21 SQLite."""
    inputs = load_inputs()
    check_phase4([MinuteStats.from_minutes(s.log_density_ratio, s.h_orbit_nt) for s in inputs.storms],
                 inputs)
    groups = quiet_groups([s.quiet_period_us for s in inputs.storms])
    if len(np.unique(groups)) != EXPECTED_GROUPS:
        raise ValueError("Expected 20 quiet groups.")
    gain = inputs.gain_per_nt
    candidates = candidate_list()
    with closing(sqlite3.connect("file::memory:", uri=True)) as db:
        db.execute(f"ATTACH DATABASE 'file:{PHASE1.as_posix()}?mode=ro' AS p1")
        db.execute(f"ATTACH DATABASE 'file:{PHASE4.as_posix()}?mode=ro' AS p4")
        cutoffs = [storm_minimum_us(db, s.storm_id) - CUTOFF_US for s in inputs.storms]
        response = sme_response(minute_sme(db), inputs.tau_hours)
        db.execute("CREATE TEMP TABLE needed_minutes (minute_time_us INTEGER PRIMARY KEY)")
        for end in cutoffs:
            db.executemany("INSERT OR IGNORE INTO needed_minutes VALUES (?)",
                           ((t,) for t in range(end - int(max(DAYS) * DAY_US), end, MINUTE_US)))
        quiet_msis = quiet_density_by_minute(db)
        spans = [span_minutes(db, end, response, quiet_msis, max(DAYS)) for end in cutoffs]
        scored = [scored_minutes(db, s.storm_id, end) for s, end in zip(inputs.storms, cutoffs)]

    stats = [MinuteStats.from_minutes(m["z"], m["h"]) for m in scored]
    log_r = np.empty((len(candidates), len(stats)))
    orbits = np.zeros_like(log_r, dtype=int)
    for j, (storm, minutes, end) in enumerate(zip(inputs.storms, spans, cutoffs)):
        for i, span in enumerate(candidates):
            value, count = math.log(storm.r_quiet), 0
            if span != R_QUIET:
                keep = minutes["time_us"] >= end - int(span.days * DAY_US)
                found, n = long_quiet_log_r(
                    minutes["u_rad"][keep], minutes["pairs"][keep], minutes["rho_l2"][keep],
                    minutes["rho_quiet"][keep], minutes["h_nt"][keep], gain, span.h_max_nt)
                if math.isfinite(found):  # no passing orbit: keep the Phase 3 R_quiet
                    value, count = found, n
            log_r[i, j], orbits[i, j] = value, count
    mse = np.array([[stats[j].mse(gain, log_r[i, j]) for j in range(len(stats))]
                    for i in range(len(candidates))])
    unique = np.unique(groups)
    group_mse = np.column_stack([mse[:, groups == g].mean(axis=1) for g in unique])

    outer_rows, chosen_by_group = [], {}
    for k, group in enumerate(unique):
        chosen = choose(candidates, np.delete(group_mse, k, axis=1))
        chosen_by_group[group] = chosen
        i = candidates.index(chosen)
        for j in np.flatnonzero(groups == group):
            outer_rows.append((inputs.storms[j].storm_id, int(group), cutoffs[j], stats[j].count,
                               chosen.days, chosen.h_max_nt, math.sqrt(mse[i, j])))
    final = choose(candidates, group_mse)
    log_r_fit = np.log([s.r_fit for s in inputs.storms])
    rms = lambda values: math.sqrt(float(np.mean(values)))  # noqa: E731
    msis = rms([np.mean((m["z"] - m["msis"]) ** 2) for m in scored])
    ceiling_full = rms([s.mse(gain, lr) for s, lr in zip(stats, log_r_fit)])
    ceiling_after = rms([s.mse(gain, s.log_r_fit(gain)) for s in stats])
    outer = rms([r[6] ** 2 for r in outer_rows])
    per_candidate = "; ".join(
        f"{c.label()}: {math.sqrt(mse[i].mean()):.6f} (ln R vs R_fit {math.sqrt(np.mean((log_r[i] - log_r_fit) ** 2)):.4f},"
        f" groups better than R_quiet {int((group_mse[i] < group_mse[0]).sum())}/20,"
        f" storms with no orbit {int((orbits[i] == 0).sum()) if c != R_QUIET else 0},"
        f" median orbits {int(np.median(orbits[i]))})"
        for i, c in enumerate(candidates))
    metadata = {
        "method_version": METHOD,
        "status": STATUS,
        "cutoff": "storm_id SYM-H minimum minus 24 h; L2 only before it",
        "span_rule": "minutes in [cutoff - days, cutoff); one-orbit means (Phase 4 rule) whose every"
                     " minute has |H| <= h_max; ln R = mean of ln(L2/quiet) - G*H; fallback R_quiet",
        "score_minutes": "Phase 4 orbit minutes at or after cutoff + 95 min",
        "selection": "leave one quiet group out; on training groups, simplest span within one paired SE"
                     " of the best (group-mean storm MSE); R_quiet is simplest",
        "gain_per_nt": repr(gain),
        "tau_hours": repr(inputs.tau_hours),
        "scored_minute_count": str(sum(s.count for s in stats)),
        "outer_rmse_log_density_after_cutoff": repr(outer),
        "outer_selection_counts": "; ".join(
            f"{c.label()}: {n}" for c, n in Counter(chosen_by_group.values()).most_common()),
        "msis_rmse_after_cutoff": repr(msis),
        "r_quiet_rmse_after_cutoff": repr(math.sqrt(mse[0].mean())),
        "r_fit_rmse_after_cutoff": repr(ceiling_full),
        "best_constant_r_rmse_after_cutoff": repr(ceiling_after),
        "gap_closed_msis_to_r_fit": repr((msis - outer) / (msis - ceiling_full)),
        "final_model": final.label(),
        "candidate_scores": per_candidate,
        **inputs.sources,
    }
    estimate_rows = [(inputs.storms[j].storm_id, c.days, c.h_max_nt, float(log_r[i, j]),
                      int(orbits[i, j]), math.sqrt(mse[i, j]))
                     for i, c in enumerate(candidates) for j in range(len(stats))]
    write_sqlite(estimate_rows, outer_rows, metadata)
    return metadata


if __name__ == "__main__":
    os.chdir(ROOT)
    for name, value in build().items():
        if name == "candidate_scores":
            print(name + ":\n  " + value.replace("; ", "\n  "))
        elif not name.endswith("sha256") and name not in ("status", "span_rule"):
            print(f"{name}: {value}")
