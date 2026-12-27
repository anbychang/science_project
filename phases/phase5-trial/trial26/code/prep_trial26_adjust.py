"""Build Phase 5 Trial 26: adjust R_near2 toward or away from R_quiet, with no limit on size.

Run from the project root with: python -B phases/phase5-trial/trial26/code/prep_trial26_adjust.py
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
               TRIALS / "trial23/code", TRIALS / "trial24/code", TRIALS / "trial26/code"):
    sys.path.insert(0, str(folder))

from calc_adjust import EXTRA_SCALE, adjust_list, choose, fit, group_errors, subset  # noqa: E402
from phases.phase5.code.calc_storm_score import paired_summary  # noqa: E402
from calc_ridge_choice import FEATURES  # noqa: E402
from prep_trial24_ridge_choice import collect  # noqa: E402

METHOD = "phase5_trial26_adjust"
OUTPUT = Path("phases/phase5-trial/trial26/data/sqlite/swarm_a_phase5_trial26_adjust.sqlite")
STATUS = ("retrospective post-storm estimate from L2 that ends 24 h before the storm minimum;"
          " scored after the cutoff; not a forecast")


def write_sqlite(rows_outer, rows_candidate, metadata) -> None:
    """Write to a temporary file, check it, then replace the output."""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(suffix=".sqlite", dir=OUTPUT.parent)
    os.close(handle)
    try:
        with closing(sqlite3.connect(temp_name)) as db:
            db.executescript("""
                CREATE TABLE storm_adjust_outer (
                    storm_id TEXT PRIMARY KEY NOT NULL, outer_group INTEGER NOT NULL,
                    block_age_days REAL NOT NULL, d_log_r REAL NOT NULL, candidate TEXT NOT NULL,
                    correction_log_r REAL NOT NULL, log_r_est REAL NOT NULL,
                    rmse_log_density_after_cutoff REAL NOT NULL) WITHOUT ROWID;
                CREATE TABLE adjust_candidate_score (
                    candidate TEXT PRIMARY KEY NOT NULL, loo_group_rmse_log_r REAL NOT NULL,
                    fit_all_coefficients TEXT NOT NULL) WITHOUT ROWID;
                CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
            """)
            db.executemany("INSERT INTO storm_adjust_outer VALUES (?,?,?,?,?,?,?,?)", rows_outer)
            db.executemany("INSERT INTO adjust_candidate_score VALUES (?,?,?)", rows_candidate)
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", metadata.items())
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Trial 26 SQLite integrity check failed.")
        os.replace(temp_name, OUTPUT)
    finally:
        Path(temp_name).unlink(missing_ok=True)


def build() -> dict[str, str]:
    """Output: metadata written to the Trial 26 SQLite."""
    data = collect()
    inputs, groups, gain, stats, scored, x = (data[k] for k in ("inputs", "groups", "gain", "stats", "scored", "x"))
    log_r_near2, log_r_after = data["log_r_near2"], data["log_r_after"]
    d = log_r_near2 - data["log_r_quiet"]
    age = x[:, FEATURES.index("block_age_days")]
    extras = {k: x[:, FEATURES.index(k)] for k in EXTRA_SCALE}
    y = log_r_after - log_r_near2
    n = len(stats)
    adjusts = adjust_list()
    unique = np.unique(groups)

    correction, chosen_by_group = np.empty(n), {}
    for group in unique:
        test = groups == group
        chosen = choose(adjusts, group_errors(adjusts, d[~test], age[~test], subset(extras, ~test),
                                              y[~test], groups[~test]))
        chosen_by_group[group] = chosen
        model = fit(chosen, d[~test], age[~test], subset(extras, ~test), y[~test])
        correction[test] = model(d[test], age[test], subset(extras, test))
    outer_log_r = log_r_near2 + correction
    all_errors = group_errors(adjusts, d, age, extras, y, groups)
    final = choose(adjusts, all_errors)

    def storm_mse(log_r):
        return np.array([s.mse(gain, lr) for s, lr in zip(stats, log_r)])

    def coefficients(adjust):
        if adjust.terms() == 0:
            return "none"
        model = fit(adjust, d, age, extras, y)
        unit = model(np.ones(1), np.full(1, 1e9), {k: np.zeros(1) for k in extras})[0]  # age term at full size
        text = f"v_age {unit:+.3f}"
        if adjust.extra:
            v_extra = model(np.ones(1), np.zeros(1), {k: np.full(1, EXTRA_SCALE[k]) for k in extras})[0]
            text += f", v_{adjust.extra} {v_extra:+.3f} per {EXTRA_SCALE[adjust.extra]:g}"
        return text

    by_group = lambda values: np.array([values[groups == g].mean() for g in unique])  # noqa: E731
    rms = lambda values: math.sqrt(float(np.mean(values)))  # noqa: E731
    references = {"R_quiet": data["log_r_quiet"], "R_near2": log_r_near2, "R_near (plan, 1 d)": data["log_r_near"]}
    mse_ref = {k: storm_mse(v) for k, v in references.items()}
    mse_outer = storm_mse(outer_log_r)
    lines = [f"{k}: {rms(v):.6f} (ln R vs R_after {rms((references[k] - log_r_after) ** 2):.4f})"
             for k, v in mse_ref.items()]
    for k in references:
        lines.append(f"outer vs {k}: {paired_summary(by_group(mse_outer), by_group(mse_ref[k]))},"
                     f" storms better {int((mse_outer < mse_ref[k]).sum())}/25")
    floor = rms([s.mse(gain, s.log_r_fit(gain)) for s in stats])
    msis = rms([np.mean((m["z"] - m["msis"]) ** 2) for m in scored])
    ceiling = rms(storm_mse(np.log([s.r_fit for s in inputs.storms])))
    outer = rms(mse_outer)
    metadata = {
        "method_version": METHOD,
        "status": STATUS,
        "model": "ln R_est = ln R_near2 + d*(v_age*(1 - exp(-age/scale)) + v_extra*extra/fixed scale);"
                 " d = ln R_near2 - ln R_quiet; no intercept; ridge alpha 0, 0.1 or 1 on v",
        "selection": "outer leave one quiet group out; inner leave one group out on ln R MSE;"
                     " simplest within one paired SE (terms, then stronger penalty)",
        "score_minutes": "Phase 4 orbit minutes at or after cutoff + 95 min",
        "gain_per_nt": repr(gain),
        "scored_minute_count": str(sum(s.count for s in stats)),
        "outer_rmse_log_density_after_cutoff": repr(outer),
        "outer_rmse_log_r": repr(rms((outer_log_r - log_r_after) ** 2)),
        "outer_selection_counts": "; ".join(f"{a.label()}: {k}" for a, k in Counter(chosen_by_group.values()).most_common()),
        "msis_rmse_after_cutoff": repr(msis),
        "best_constant_r_rmse_after_cutoff": repr(floor),
        "r_fit_rmse_after_cutoff": repr(ceiling),
        "gap_closed_msis_to_r_fit": repr((msis - outer) / (msis - ceiling)),
        "final_model": f"{final.label()} ({coefficients(final)})",
        "reference_scores": "; ".join(lines),
        **inputs.sources,
    }
    outer_rows = [(s.storm_id, int(g), float(age[j]), float(d[j]), chosen_by_group[g].label(),
                   float(correction[j]), float(outer_log_r[j]), math.sqrt(mse_outer[j]))
                  for j, (s, g) in enumerate(zip(inputs.storms, groups))]
    candidate_rows = [(a.label(), math.sqrt(all_errors[i].mean()), coefficients(a)) for i, a in enumerate(adjusts)]
    write_sqlite(outer_rows, candidate_rows, metadata)
    return metadata


if __name__ == "__main__":
    os.chdir(ROOT)
    for name, value in build().items():
        if name == "reference_scores":
            print(name + ":\n  " + value.replace("; ", "\n  "))
        elif not name.endswith("sha256") and name not in ("status", "model"):
            print(f"{name}: {value}")
