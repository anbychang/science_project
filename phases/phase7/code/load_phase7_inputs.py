"""Read the frozen Phase 4-6 parameters and one minute clock for Phase 7."""

import re
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np

from phases.phase5.code.calc_r_history import FEATURES
from phases.phase7.code.calc_phase7_storms import Frozen, ridge_model

PHASE1 = Path("phases/phase1/data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite")
PHASE4 = Path("phases/phase4/data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite")
PHASE5 = Path("phases/phase5/data/sqlite/swarm_a_phase5_r_history_2023_2026.sqlite")
PHASE6_BEFF = Path("phases/phase6/data/sqlite/swarm_a_phase6_beff_2023_2026.sqlite")
RIDGE_ALPHA = 100.0
COLUMNS = ("minute_time_us", "u_rad", "usable", "paired_sample_count", "rho_l2_kg_m3", "rho_msis_kg_m3",
           "f107_sfu", "f107a_sfu", "sme_nt", "sym_h_nt", "mean_semi_major_axis_m", "pod_frame", "x_m", "y_m", "z_m")


def read_only(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)


def metadata(path: Path) -> dict[str, str]:
    with closing(read_only(path)) as db:
        return dict(db.execute("SELECT name,value FROM analysis_metadata"))


def frozen_parameters() -> Frozen:
    """Output: G, tau, Kalman q and r, B_eff and the Phase 5 Ridge rebuilt from its 2,640 pseudo samples."""
    p4, p5 = metadata(PHASE4), metadata(PHASE5)
    if float(p5["gain_per_nt"]) != float(p4["gain_per_nt"]):
        raise ValueError("Phase 4 and Phase 5 use different G.")
    if not p5["pseudo_rmse_log_r"].count(f"Ridge alpha={RIDGE_ALPHA:g}:"):
        raise ValueError("Phase 5 chose another Ridge alpha.")
    q, r = map(float, re.search(r"q ([\d.]+) per day, r ([\d.]+)", p5["kalman"]).groups())
    with closing(read_only(PHASE5)) as db:
        rows = np.array(db.execute(f"SELECT target_log_r,{','.join(FEATURES)} FROM pseudo_sample"
                                   " ORDER BY cutoff_time_us").fetchall(), dtype=float)
    x, y = rows[:, 1:], rows[:, 0] - rows[:, 1]  # target minus ln R_near, as in Phase 5
    return Frozen(gain_per_nt=float(p4["gain_per_nt"]), tau_hours=float(p4["tau_hours"]), kalman_q_per_day=q,
                  kalman_r=r, b_eff_m2_kg=float(metadata(PHASE6_BEFF)["b_eff_m2_kg"]),
                  ridge=ridge_model(x, y, RIDGE_ALPHA))


def read_clock(path: Path, start_us: int, stop_us: int) -> dict[str, np.ndarray]:
    """Output: Phase 1 columns on the gap-free minute clock [start, stop), as the Phase 2-6 code uses them."""
    with closing(read_only(path)) as db:
        rows = db.execute(f"SELECT {','.join(COLUMNS)} FROM swarm_a_minute_features"
                          " WHERE minute_time_us>=? AND minute_time_us<? ORDER BY minute_time_us",
                          (start_us, stop_us)).fetchall()
    frame = np.array([row[11] for row in rows], dtype=object)
    values = np.array([[np.nan if v is None else v for i, v in enumerate(row) if i != 11] for row in rows], float)
    t = values[:, 0].astype(np.int64)
    if len(t) != (stop_us - start_us) // 60_000_000 or np.any(np.diff(t) != 60_000_000):
        raise ValueError("Minute clock is not complete.")
    u_rad = values[:, 1]
    known = np.isfinite(u_rad)
    pairs_raw = np.nan_to_num(values[:, 3]).astype(np.int16)
    return {"time_us": t, "u_rad": u_rad, "usable": np.nan_to_num(values[:, 2]).astype(int),
            "u": np.interp(t, t[known], np.unwrap(u_rad[known])),  # as Phase 5 read_minutes
            "pairs": np.where(known, pairs_raw, 0).astype(np.int16), "pairs_raw": pairs_raw,
            "rho_l2": values[:, 4], "rho_msis": values[:, 5], "f107": values[:, 6], "f107a": values[:, 7],
            "sme": values[:, 8], "sym_h": values[:, 9], "a": values[:, 10], "pod_frame": frame,
            "xyz": values[:, 11:14]}
