"""Build Phase 5 Trial 20: a longer quiet span before the Phase 3 quiet end, chosen by group CV.

Run from the project root with: python -B phases/phase5-trial/trial20/code/prep_trial20_long_quiet.py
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
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TRIALS / "trial20/code"))
sys.path.insert(0, str(TRIALS / "trial14/code"))

from calc_long_quiet import R_QUIET, Span, choose  # noqa: E402
from phases.phase5.code.calc_r_near import long_quiet_log_r  # noqa: E402
from phases.phase5.code.calc_storm_score import MinuteStats, quiet_groups  # noqa: E402
from phases.phase5.code.load_r_estimate_inputs import MINUTE_US, PHASE1, load_inputs  # noqa: E402
from prep_r_estimate import EXPECTED_GROUPS, check_phase4  # noqa: E402

from phases.phase3.code.calc_sme_filter_and_orbit_average import sme_response  # noqa: E402
from phases.phase3.code.prep_quiet_baseline import quiet_density_by_minute  # noqa: E402
from phases.phase4.code.prep_storm_fit import START_US, minute_sme  # noqa: E402

METHOD = "phase5_trial20_long_quiet"
OUTPUT = Path("phases/phase5-trial/trial20/data/sqlite/swarm_a_phase5_trial20_long_quiet.sqlite")
STATUS = "retrospective post-storm estimate from pre-storm L2 that ends at the Phase 3 quiet end; not a forecast"
DAYS = (1.0, 2.0, 3.0, 5.0)
H_MAX_NT = (25.0, 50.0, 100.0)
DAY_US = 86_400_000_000


def candidate_list() -> list[Span]:
    return [R_QUIET] + [Span(d, h) for d in DAYS for h in H_MAX_NT]


def span_minutes(db: sqlite3.Connection, end_us: int, response: np.ndarray,
                 quiet_msis: dict[int, float], days: float = max(DAYS)) -> dict[str, np.ndarray]:
    """Output: Phase 1 minutes in [end - days, end) with unwrapped u, pairs, L2, quiet MSIS and H."""
    start_us = end_us - int(days * DAY_US)
    rows = db.execute("SELECT minute_time_us,u_rad,paired_sample_count,rho_l2_kg_m3"
                      " FROM p1.swarm_a_minute_features WHERE minute_time_us>=? AND minute_time_us<?"
                      " ORDER BY minute_time_us", (start_us, end_us)).fetchall()
    time_us = np.array([r[0] for r in rows], dtype=np.int64)
    if len(time_us) != (end_us - start_us) // MINUTE_US:
        raise ValueError(f"Phase 1 minutes before {end_us} are not complete.")
    u = np.array([np.nan if r[1] is None else r[1] for r in rows])
    known = np.isfinite(u)
    u = np.interp(time_us, time_us[known], np.unwrap(u[known]))
    pairs = np.array([r[2] or 0 for r in rows], dtype=np.int16)
    pairs[~known] = 0
    return {"time_us": time_us, "u_rad": u, "pairs": pairs,
            "rho_l2": np.array([np.nan if r[3] is None else r[3] for r in rows]),
            "rho_quiet": np.array([quiet_msis.get(int(t), np.nan) for t in time_us]),
            "h_nt": response[(time_us - START_US) // MINUTE_US]}


def write_sqlite(rows_estimate, rows_outer, metadata) -> None:
    """Write to a temporary file, check it, then replace the output."""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(suffix=".sqlite", dir=OUTPUT.parent)
    os.close(handle)
    try:
        with closing(sqlite3.connect(temp_name)) as db:
            db.executescript("""
                CREATE TABLE storm_long_quiet (
                    storm_id TEXT NOT NULL, span_days REAL NOT NULL, h_max_nt REAL NOT NULL,
                    log_r_est REAL NOT NULL, independent_orbits INTEGER NOT NULL,
                    rmse_log_density REAL NOT NULL,
                    PRIMARY KEY(storm_id, span_days, h_max_nt)) WITHOUT ROWID;
                CREATE TABLE storm_long_quiet_outer (
                    storm_id TEXT PRIMARY KEY NOT NULL, outer_group INTEGER NOT NULL,
                    span_days REAL NOT NULL, h_max_nt REAL NOT NULL,
                    rmse_log_density REAL NOT NULL) WITHOUT ROWID;
                CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
            """)
            db.executemany("INSERT INTO storm_long_quiet VALUES (?,?,?,?,?,?)", rows_estimate)
            db.executemany("INSERT INTO storm_long_quiet_outer VALUES (?,?,?,?,?)", rows_outer)
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", metadata.items())
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Trial 20 SQLite integrity check failed.")
        os.replace(temp_name, OUTPUT)
    finally:
        Path(temp_name).unlink(missing_ok=True)


def build() -> dict[str, str]:
    """Output: metadata written to the Trial 20 SQLite."""
    inputs = load_inputs()
    stats = [MinuteStats.from_minutes(s.log_density_ratio, s.h_orbit_nt) for s in inputs.storms]
    check_phase4(stats, inputs)
    groups = quiet_groups([s.quiet_period_us for s in inputs.storms])
    if len(np.unique(groups)) != EXPECTED_GROUPS:
        raise ValueError("Expected 20 quiet groups.")
    gain = inputs.gain_per_nt
    candidates = candidate_list()
    ends = sorted({s.quiet_period_us[1] for s in inputs.storms})
    with closing(sqlite3.connect("file::memory:", uri=True)) as db:
        db.execute(f"ATTACH DATABASE 'file:{PHASE1.as_posix()}?mode=ro' AS p1")
        response = sme_response(minute_sme(db), inputs.tau_hours)
        db.execute("CREATE TEMP TABLE needed_minutes (minute_time_us INTEGER PRIMARY KEY)")
        for end in ends:
            start = end - int(max(DAYS) * DAY_US)
            db.executemany("INSERT OR IGNORE INTO needed_minutes VALUES (?)",
                           ((t,) for t in range(start, end, MINUTE_US)))
        quiet_msis = quiet_density_by_minute(db)
        spans = {end: span_minutes(db, end, response, quiet_msis) for end in ends}

    log_r = np.empty((len(candidates), len(inputs.storms)))
    orbits = np.zeros_like(log_r, dtype=int)
    for j, storm in enumerate(inputs.storms):
        minutes = spans[storm.quiet_period_us[1]]
        for i, span in enumerate(candidates):
            if span == R_QUIET:
                log_r[i, j] = math.log(storm.r_quiet)
                continue
            keep = minutes["time_us"] >= storm.quiet_period_us[1] - int(span.days * DAY_US)
            value, count = long_quiet_log_r(
                minutes["u_rad"][keep], minutes["pairs"][keep], minutes["rho_l2"][keep],
                minutes["rho_quiet"][keep], minutes["h_nt"][keep], gain, span.h_max_nt)
            # No passing orbit: fall back to the Phase 3 R_quiet.
            log_r[i, j], orbits[i, j] = (value, count) if math.isfinite(value) else \
                (math.log(storm.r_quiet), 0)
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
            outer_rows.append((inputs.storms[j].storm_id, int(group), chosen.days, chosen.h_max_nt,
                               math.sqrt(mse[i, j])))
    final = choose(candidates, group_mse)
    log_r_fit = np.log([s.r_fit for s in inputs.storms])
    outer = math.sqrt(float(np.mean([r[4] ** 2 for r in outer_rows])))
    per_candidate = "; ".join(
        f"{c.label()}: {math.sqrt(mse[i].mean()):.6f} (ln R {math.sqrt(np.mean((log_r[i] - log_r_fit) ** 2)):.4f},"
        f" groups better than R_quiet {int((group_mse[i] < group_mse[0]).sum())}/20,"
        f" median orbits {int(np.median(orbits[i]))})"
        for i, c in enumerate(candidates))
    metadata = {
        "method_version": METHOD,
        "status": STATUS,
        "span_rule": "minutes in [quiet_end - days, quiet_end); one-orbit means (Phase 4 rule) whose"
                     " every minute has |H| <= h_max; ln R = mean of ln(L2/quiet) - G*H; fallback R_quiet",
        "selection": "leave one quiet group out; on training groups, simplest span within one paired SE"
                     " of the best (group-mean storm MSE); R_quiet is simplest",
        "gain_per_nt": repr(gain),
        "tau_hours": repr(inputs.tau_hours),
        "quiet_groups": str(EXPECTED_GROUPS),
        "outer_rmse_log_density": repr(outer),
        "outer_selection_counts": "; ".join(
            f"{c.label()}: {n}" for c, n in Counter(chosen_by_group.values()).most_common()),
        "r_quiet_rmse_log_density": repr(math.sqrt(mse[0].mean())),
        "r_fit_rmse_log_density": repr(math.sqrt(float(np.mean(
            [s.mse(gain, lr) for s, lr in zip(stats, log_r_fit)])))),
        "final_model": final.label(),
        "candidate_scores": per_candidate,
        **inputs.sources,
    }
    estimate_rows = [(inputs.storms[j].storm_id, c.days, c.h_max_nt, float(log_r[i, j]),
                      int(orbits[i, j]), math.sqrt(mse[i, j]))
                     for i, c in enumerate(candidates) for j in range(len(inputs.storms))]
    write_sqlite(estimate_rows, outer_rows, metadata)
    return metadata


if __name__ == "__main__":
    os.chdir(ROOT)
    for name, value in build().items():
        if name == "candidate_scores":
            print(name + ":\n  " + value.replace("; ", "\n  "))
        elif not name.endswith("sha256") and name not in ("status", "span_rule"):
            print(f"{name}: {value}")
