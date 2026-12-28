"""Read the Phase 1, 2, 4 and 5 SQLite files that Phase 6 uses, and check their contracts."""

import hashlib
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from phases.phase1.code.minute_limits import check_minute_use  # noqa: E402

PHASE1 = Path("phases/phase1/data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite")
PHASE2 = Path("phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite")
PHASE4 = Path("phases/phase4/data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite")
PHASE5 = Path("phases/phase5/data/sqlite/swarm_a_phase5_r_history_2023_2026.sqlite")
START_US, STOP_US = 1_688_169_600_000_000, 1_782_864_000_000_000  # 2023-07-01, 2026-07-01 UTC; Phase 1 holds more
MINUTE_US = 60_000_000
STORM_COUNT = 25
# POD a: the minute value keeps a short-period residual of about 60 m. Phase 6 scores orbit means;
# minute-level endpoints and the B_eff fit carry this residual (see the Phase 6 plan).
POD_COLUMNS = ("minute_time_us", "usable", "mean_semi_major_axis_m", "u_rad")


def read_only(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_phase1(columns: tuple[str, ...], where: str = "", args: tuple = ()) -> np.ndarray:
    """Output: float array of the Phase 1 minute-table columns (first is minute_time_us), time order."""
    check_minute_use(columns, START_US, STOP_US, allowed=("mean_short_period",))
    with closing(read_only(PHASE1)) as db:
        scope = "minute_time_us >= ? AND minute_time_us < ?"
        where = f"WHERE {scope} AND ({where.removeprefix('WHERE')})" if where.strip() else f"WHERE {scope}"
        rows = db.execute(f"SELECT {','.join(columns)} FROM swarm_a_minute_features {where}"
                          " ORDER BY minute_time_us", (START_US, STOP_US, *args)).fetchall()
    return np.array(rows, dtype=float)


def minute_index(time_us) -> np.ndarray:
    return ((np.asarray(time_us, dtype=np.int64) - START_US) // MINUTE_US).astype(np.int64)


def read_storms() -> dict:
    """Output: storm ids, Phase 2 windows, Phase 4 orbit-mean minutes and the Phase 5 R and G.
    Each storm has: window (start_us, end_us), minute (index), rho_msis, rho_quiet, rho_l2, h_nt,
    log_r_est."""
    with closing(read_only(PHASE2)) as p2, closing(read_only(PHASE4)) as p4, closing(read_only(PHASE5)) as p5:
        windows = {s: (a, b) for s, a, b in p2.execute("SELECT storm_id,start_time_us,end_time_us FROM storm_window")}
        gain = float(dict(p5.execute("SELECT name,value FROM analysis_metadata"))["gain_per_nt"])
        g4 = float(dict(p4.execute("SELECT name,value FROM analysis_metadata"))["gain_per_nt"])
        r = dict(p5.execute("SELECT storm_id,log_r_est FROM storm_history_test"))
        rows = p4.execute("SELECT storm_id,minute_time_us,rho_msis_orbit_kg_m3,rho_msis_quiet_orbit_kg_m3,"
                          "rho_l2_orbit_kg_m3,h_orbit_nt FROM storm_orbit_minute ORDER BY storm_id,minute_time_us"
                          ).fetchall()
    if gain != g4:
        raise ValueError("Phase 5 used another G than Phase 4.")
    if not (len(windows) == len(r) == STORM_COUNT and set(windows) == set(r)):
        raise ValueError("Phase 2 and Phase 5 storms differ.")
    storms = {}
    for s in sorted(windows):
        x = np.array([row[1:] for row in rows if row[0] == s], dtype=float)
        storms[s] = dict(window=windows[s], minute=minute_index(x[:, 0]), rho_msis=x[:, 1], rho_quiet=x[:, 2],
                         rho_l2=x[:, 3], h_nt=x[:, 4], log_r_est=r[s])
    if any(np.isnan(v["rho_msis"]).any() for v in storms.values()):
        raise ValueError("M0 needs the full-MSIS orbit mean on every Phase 4 minute.")
    if any(len(v["minute"]) == 0 for v in storms.values()):
        raise ValueError("A storm has no Phase 4 minutes.")
    return {"storms": storms, "gain_per_nt": gain}


def sources() -> dict[str, str]:
    return {f"{name}_sha256": sha256_file(path)
            for name, path in (("phase1", PHASE1), ("phase2", PHASE2), ("phase4", PHASE4), ("phase5", PHASE5))}
