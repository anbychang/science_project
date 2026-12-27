"""Build Phase 5 Trial 25: learn one weight between R_near2 and R_quiet, maybe by block age.

Run from the project root with: python -B phases/phase5-trial/trial25/code/prep_trial25_weight.py
Uses the Trial 24 data steps; scores use Phase 4 orbit minutes after the cutoff.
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
               TRIALS / "trial23/code", TRIALS / "trial24/code", TRIALS / "trial25/code"):
    sys.path.insert(0, str(folder))

from phases.phase5.code.calc_storm_score import paired_summary  # noqa: E402
from calc_weight import choose, fit, group_errors, rule_list  # noqa: E402
from prep_trial24_ridge_choice import collect  # noqa: E402

METHOD = "phase5_trial25_weight"
OUTPUT = Path("phases/phase5-trial/trial25/data/sqlite/swarm_a_phase5_trial25_weight.sqlite")
STATUS = ("retrospective post-storm estimate from L2 that ends 24 h before the storm minimum;"
          " scored after the cutoff; not a forecast")
AGE_COLUMN = 3  # block_age_days in the Trial 24 features


def write_sqlite(rows_outer, rows_rule, metadata) -> None:
    """Write to a temporary file, check it, then replace the output."""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(suffix=".sqlite", dir=OUTPUT.parent)
    os.close(handle)
    try:
        with closing(sqlite3.connect(temp_name)) as db:
            db.executescript("""
                CREATE TABLE storm_weight_outer (
                    storm_id TEXT PRIMARY KEY NOT NULL, outer_group INTEGER NOT NULL,
                    block_age_days REAL NOT NULL, rule TEXT NOT NULL, weight_near2 REAL NOT NULL,
                    log_r_est REAL NOT NULL, rmse_log_density_after_cutoff REAL NOT NULL) WITHOUT ROWID;
                CREATE TABLE weight_rule_score (
                    rule TEXT PRIMARY KEY NOT NULL, loo_group_rmse_log_r REAL NOT NULL,
                    fit_all_weights TEXT NOT NULL) WITHOUT ROWID;
                CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
            """)
            db.executemany("INSERT INTO storm_weight_outer VALUES (?,?,?,?,?,?,?)", rows_outer)
            db.executemany("INSERT INTO weight_rule_score VALUES (?,?,?)", rows_rule)
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", metadata.items())
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Trial 25 SQLite integrity check failed.")
        os.replace(temp_name, OUTPUT)
    finally:
        Path(temp_name).unlink(missing_ok=True)


def build() -> dict[str, str]:
    """Output: metadata written to the Trial 25 SQLite."""
    data = collect()
    inputs, groups, gain, stats, scored = (data[k] for k in ("inputs", "groups", "gain", "stats", "scored"))
    log_r_quiet, log_r_after = data["log_r_quiet"], data["log_r_after"]
    d = data["log_r_near2"] - log_r_quiet
    age = data["x"][:, AGE_COLUMN]
    y = log_r_after - log_r_quiet
    n = len(stats)
    rules = rule_list()
    unique = np.unique(groups)

    outer_w, chosen_by_group = np.empty(n), {}
    for group in unique:
        test = groups == group
        chosen = choose(rules, group_errors(rules, d[~test], age[~test], y[~test], groups[~test]))
        chosen_by_group[group] = chosen
        outer_w[test] = fit(chosen, d[~test], age[~test], y[~test])(d[test], age[test])
    outer_log_r = log_r_quiet + outer_w * d
    all_errors = group_errors(rules, d, age, y, groups)
    final = choose(rules, all_errors)

    def storm_mse(log_r):
        return np.array([s.mse(gain, lr) for s, lr in zip(stats, log_r)])

    by_group = lambda values: np.array([values[groups == g].mean() for g in unique])  # noqa: E731
    rms = lambda values: math.sqrt(float(np.mean(values)))  # noqa: E731
    references = {"R_quiet": log_r_quiet, "R_near2": data["log_r_near2"], "R_near (plan, 1 d)": data["log_r_near"]}
    mse_ref = {k: storm_mse(v) for k, v in references.items()}
    mse_outer = storm_mse(outer_log_r)
    lines = [f"{k}: {rms(v):.6f}" for k, v in mse_ref.items()]
    for k in references:
        lines.append(f"outer vs {k}: {paired_summary(by_group(mse_outer), by_group(mse_ref[k]))},"
                     f" storms better {int((mse_outer < mse_ref[k]).sum())}/25")

    def weights_text(rule):
        if rule.kind == "step":
            w = fit(rule, d, age, y)(np.ones(2), np.array([0.0, rule.threshold_days + 1]))
            return f"w near {w[0]:.3f}, w far {w[1]:.3f}"
        if rule.kind == "linear":
            w = fit(rule, d, age, y)(np.ones(3), np.array([0.0, 1.0, 5.0]))
            return f"w at 0, 1, 5 d: {w[0]:.3f}, {w[1]:.3f}, {w[2]:.3f}"
        return f"w {fit(rule, d, age, y)(np.ones(1), np.zeros(1))[0]:.3f}"

    rule_rows = [(r.label(), math.sqrt(all_errors[i].mean()), weights_text(r)) for i, r in enumerate(rules)]
    msis = rms([np.mean((m["z"] - m["msis"]) ** 2) for m in scored])
    ceiling = rms(storm_mse(np.log([s.r_fit for s in inputs.storms])))
    outer = rms(mse_outer)
    metadata = {
        "method_version": METHOD,
        "status": STATUS,
        "model": "ln R_est = ln R_quiet + w * (ln R_near2 - ln R_quiet); w fixed, constant, step by block age,"
                 " or linear in block age; least squares on ln R_after, clipped to [0, 1]",
        "selection": "outer leave one quiet group out; inner leave one group out on ln R MSE;"
                     " simplest within one paired SE (fixed < constant < linear < step)",
        "score_minutes": "Phase 4 orbit minutes at or after cutoff + 95 min",
        "gain_per_nt": repr(gain),
        "scored_minute_count": str(sum(s.count for s in stats)),
        "outer_rmse_log_density_after_cutoff": repr(outer),
        "outer_rmse_log_r": repr(rms((outer_log_r - log_r_after) ** 2)),
        "outer_selection_counts": "; ".join(f"{r.label()}: {k}" for r, k in Counter(chosen_by_group.values()).most_common()),
        "msis_rmse_after_cutoff": repr(msis),
        "r_fit_rmse_after_cutoff": repr(ceiling),
        "gap_closed_msis_to_r_fit": repr((msis - outer) / (msis - ceiling)),
        "final_model": f"{final.label()} ({weights_text(final)})",
        "reference_scores": "; ".join(lines),
        **inputs.sources,
    }
    outer_rows = [(s.storm_id, int(g), float(age[j]), chosen_by_group[g].label(), float(outer_w[j]),
                   float(outer_log_r[j]), math.sqrt(mse_outer[j]))
                  for j, (s, g) in enumerate(zip(inputs.storms, groups))]
    write_sqlite(outer_rows, rule_rows, metadata)
    return metadata


if __name__ == "__main__":
    os.chdir(ROOT)
    for name, value in build().items():
        if name == "reference_scores":
            print(name + ":\n  " + value.replace("; ", "\n  "))
        elif not name.endswith("sha256") and name not in ("status", "model"):
            print(f"{name}: {value}")
