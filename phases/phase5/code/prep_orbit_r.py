"""Build Phase 5 step 1: quiet MSIS and the one-orbit ln R for every minute of the 3 years.

Run from the project root with: python -B phases/phase5/code/prep_orbit_r.py
Heavy: quiet MSIS for about 1.58 million minutes, about 10 minutes of CPU. Reads Phase 1 and Phase 4.
"""

import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from phases.phase3.code.calc_sme_filter_and_orbit_average import sme_response  # noqa: E402
from phases.phase3.code.prep_quiet_baseline import quiet_density_by_minute  # noqa: E402
from phases.phase4.code.calc_orbit_average import orbit_mean, orbit_support_ending_at  # noqa: E402
from phases.phase4.code.prep_storm_fit import START_US, STOP_US, minute_sme  # noqa: E402
from phases.phase5.code.calc_r_history import H_QUIET_NT  # noqa: E402
from phases.phase5.code.load_minutes import read_minutes  # noqa: E402
from phases.phase5.code.load_r_estimate_inputs import MINUTE_US, PHASE1, PHASE4, load_inputs, sha256_file  # noqa: E402
from phases.phase5.code.save_sqlite import write_sqlite  # noqa: E402

METHOD = "phase5_orbit_r"
OUTPUT = Path("phases/phase5/data/sqlite/swarm_a_phase5_orbit_r_2023_2026.sqlite")
CHUNK_US = 30 * 86_400_000_000
SCHEMA = """
CREATE TABLE minute_quiet_msis (time_us INTEGER PRIMARY KEY NOT NULL,
    rho_msis_quiet_kg_m3 REAL NOT NULL) WITHOUT ROWID;
CREATE TABLE minute_orbit_r (time_us INTEGER PRIMARY KEY NOT NULL, log_r_orbit REAL NOT NULL,
    quiet_orbit_100nt INTEGER NOT NULL) WITHOUT ROWID;
CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
"""


def quiet_msis_all(db) -> np.ndarray:
    """Output: quiet MSIS kg/m^3 on the full minute clock (Phase 3 method), in 30-day chunks."""
    quiet = np.full((STOP_US - START_US) // MINUTE_US, np.nan)
    db.execute("CREATE TEMP TABLE needed_minutes (minute_time_us INTEGER PRIMARY KEY)")
    for start in range(START_US, STOP_US, CHUNK_US):
        db.execute("DELETE FROM needed_minutes")
        db.executemany("INSERT INTO needed_minutes VALUES (?)",
                       ((t,) for t in range(start, min(start + CHUNK_US, STOP_US), MINUTE_US)))
        for t, value in quiet_density_by_minute(db).items():
            quiet[(t - START_US) // MINUTE_US] = value
    return quiet


def orbit_log_r(u_rad, pairs, rho_l2, rho_quiet, h_nt, gain):
    """Output: per-minute one-orbit ln(L2/quiet) - G*H (Phase 4 window), and whether every minute of
    that orbit has |H| <= 100 nT. NaN where the window is not valid."""
    usable = np.isfinite(rho_l2) & np.isfinite(rho_quiet) & np.isfinite(h_nt) & (pairs > 0)
    p = np.where(usable, pairs, 0).astype(np.int16)
    support = orbit_support_ending_at(u_rad, p)
    l2, quiet, h = (orbit_mean(np.where(usable, v, 0.0), p, support) for v in (rho_l2, rho_quiet, h_nt))
    log_r = np.log(l2 / quiet) - gain * h
    loud = np.r_[0, np.cumsum(~(np.abs(np.nan_to_num(h_nt, nan=np.inf)) <= H_QUIET_NT))]
    return log_r, (loud[support["right"]] == loud[support["left"]]) & np.isfinite(log_r)


def build() -> dict[str, str]:
    inputs = load_inputs()
    gain = inputs.gain_per_nt
    with closing(sqlite3.connect("file::memory:", uri=True)) as db:
        db.execute(f"ATTACH DATABASE 'file:{PHASE1.as_posix()}?mode=ro' AS p1")
        m = read_minutes(db)
        h = sme_response(minute_sme(db), inputs.tau_hours)
        quiet = quiet_msis_all(db)
    log_r, quiet_orbit = orbit_log_r(m["u"], m["pairs"], m["rho_l2"], quiet, h, gain)

    with closing(sqlite3.connect(f"file:{PHASE4.as_posix()}?mode=ro", uri=True)) as p4:
        check = np.array(p4.execute("SELECT minute_time_us,h_orbit_nt,rho_l2_orbit_kg_m3,"
                                    "rho_msis_quiet_orbit_kg_m3 FROM storm_orbit_minute").fetchall())
    index = ((check[:, 0] - START_US) // MINUTE_US).astype(np.int64)
    difference = np.abs(log_r[index] - (np.log(check[:, 2] / check[:, 3]) - gain * check[:, 1]))
    if not np.all(difference <= 1e-9):
        raise ValueError(f"Orbit ln R differs from Phase 4 by up to {np.nanmax(difference):.3g}.")

    metadata = {
        "method_version": METHOD,
        "rule": "one-orbit mean ending at each minute (Phase 4 window, pair-weighted, coverage >= 0.8);"
                " log_r_orbit = ln(L2/quiet) - G*H; quiet_orbit_100nt: every minute in the orbit |H| <= 100 nT",
        "gain_per_nt": repr(gain),
        "tau_hours": repr(inputs.tau_hours),
        "quiet_msis_minutes": str(int(np.isfinite(quiet).sum())),
        "orbit_minutes": str(int(np.isfinite(log_r).sum())),
        "quiet_orbit_minutes": str(int(quiet_orbit.sum())),
        "phase4_check": f"{len(index)} storm minutes, max |difference| {difference.max():.3g}",
        "phase1_sha256": sha256_file(PHASE1),
        "phase4_sha256": sha256_file(PHASE4),
    }
    t, has_q, has_r = m["time_us"], np.isfinite(quiet), np.isfinite(log_r)
    write_sqlite(OUTPUT, SCHEMA, {
        "minute_quiet_msis": zip(t[has_q].tolist(), quiet[has_q].tolist()),
        "minute_orbit_r": zip(t[has_r].tolist(), log_r[has_r].tolist(), quiet_orbit[has_r].astype(int).tolist()),
        "analysis_metadata": metadata.items(),
    })
    return metadata


if __name__ == "__main__":
    os.chdir(ROOT)
    for name, value in build().items():
        if not name.endswith("sha256"):
            print(f"{name}: {value}")
