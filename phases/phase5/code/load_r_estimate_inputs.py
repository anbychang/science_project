"""Read the Phase 1-4 SQLite inputs for the per-storm R estimate."""

import hashlib
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import numpy as np

PHASE1 = Path("phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite")
PHASE2 = Path("phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite")
PHASE3 = Path("phases/phase3/data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite")
PHASE4 = Path("phases/phase4/data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite")
PHASE4_METHOD = "phase4_storm_fit_3y"
WEATHER_COLUMNS = ("f107a_last81_sfu", "mean_semi_major_axis_m", "mean_raan_rad", "sym_h_nt")
MINUTE_US = 60_000_000
EXPECTED_STORMS = 25


@dataclass(frozen=True)
class StormInput:
    storm_id: str
    quiet_period_us: tuple[int, int]
    r_quiet: float
    r_fit: float
    log_density_ratio: np.ndarray
    h_orbit_nt: np.ndarray
    window_weather: dict[str, np.ndarray]
    quiet_weather: dict[str, np.ndarray]


@dataclass(frozen=True)
class Inputs:
    storms: list[StormInput]
    gain_per_nt: float
    tau_hours: float
    phase4_rmse: float
    sources: dict[str, str]


def sha256_file(path: Path) -> str:
    """Input: file path. Output: SHA-256 hex digest."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def check_sources(db: sqlite3.Connection) -> dict[str, str]:
    """Stop unless Phase 4 was built from the current Phase 1 and Phase 3 files."""
    p3 = dict(db.execute("SELECT name,value FROM p3.analysis_metadata"))
    p4 = dict(db.execute("SELECT name,value FROM p4.analysis_metadata"))
    sources = {name: sha256_file(path) for name, path in
               (("phase1_sha256", PHASE1), ("phase2_sha256", PHASE2), ("phase3_sha256", PHASE3))}
    if (p4.get("method_version") != PHASE4_METHOD
            or p4.get("phase1_sha256") != sources["phase1_sha256"]
            or p4.get("phase3_sha256") != sources["phase3_sha256"]
            or p3.get("phase2_sha256") != sources["phase2_sha256"]):
        raise ValueError("Phase 1-4 SQLite files do not match each other.")
    sources["phase4_sha256"] = sha256_file(PHASE4)
    return sources


def read_weather(db: sqlite3.Connection, start_us: int, end_us: int) -> dict[str, np.ndarray]:
    """Input: [start, end) UTC us. Output: minute times and weather columns, NaN where missing."""
    rows = db.execute(
        f"SELECT minute_time_us,{','.join(WEATHER_COLUMNS)} FROM p1.swarm_a_minute_features"
        " WHERE minute_time_us >= ? AND minute_time_us < ? ORDER BY minute_time_us",
        (start_us, end_us)).fetchall()
    values = np.array([[np.nan if v is None else v for v in row] for row in rows], dtype=float)
    expected = np.arange(start_us, end_us, MINUTE_US)
    if len(values) != len(expected) or not np.array_equal(values[:, 0].astype(np.int64), expected):
        raise ValueError(f"Phase 1 minutes are not continuous in [{start_us}, {end_us}).")
    weather = {"minute_time_us": expected}
    weather.update({name: values[:, i + 1] for i, name in enumerate(WEATHER_COLUMNS)})
    return weather


def read_orbit_minutes(db: sqlite3.Connection) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Output: storm_id -> (ln(L2 / quiet) orbit means, H orbit means nT) from Phase 4."""
    rows: dict[str, list[tuple[float, float, float]]] = {}
    for storm_id, h, rho_l2, rho_quiet in db.execute(
            "SELECT storm_id,h_orbit_nt,rho_l2_orbit_kg_m3,rho_msis_quiet_orbit_kg_m3"
            " FROM p4.storm_orbit_minute ORDER BY storm_id,minute_time_us"):
        rows.setdefault(storm_id, []).append((h, rho_l2, rho_quiet))
    minutes = {}
    for storm_id, values in rows.items():
        array = np.array(values, dtype=float)
        minutes[storm_id] = (np.log(array[:, 1] / array[:, 2]), array[:, 0])
    return minutes


def load_inputs() -> Inputs:
    """Output: 25 storms with Phase 4 minutes, quiet periods and weather, plus Phase 4 constants."""
    with closing(sqlite3.connect("file::memory:", uri=True)) as db:
        for name, path in (("p1", PHASE1), ("p2", PHASE2), ("p3", PHASE3), ("p4", PHASE4)):
            db.execute(f"ATTACH DATABASE 'file:{path.as_posix()}?mode=ro' AS {name}")
        sources = check_sources(db)
        p4 = dict(db.execute("SELECT name,value FROM p4.analysis_metadata"))
        minutes = read_orbit_minutes(db)
        storms = []
        for storm_id, r_fit, start_us, end_us, quiet_start, quiet_end, r_quiet in db.execute("""
            SELECT f.storm_id,f.density_multiplier,w.start_time_us,w.end_time_us,
                   q.quiet_start_time_us,q.quiet_end_time_us,q.quiet_density_multiplier
            FROM p4.storm_fit AS f
            JOIN p2.storm_window AS w USING (storm_id)
            JOIN p3.quiet_r AS q USING (storm_id)
            ORDER BY f.storm_id
        """).fetchall():
            z, h = minutes[storm_id]
            storms.append(StormInput(
                storm_id, (quiet_start, quiet_end), r_quiet, r_fit, z, h,
                read_weather(db, start_us, end_us), read_weather(db, quiet_start, quiet_end)))
    if len(storms) != EXPECTED_STORMS or set(minutes) != {s.storm_id for s in storms}:
        raise ValueError("Phase 2, 3 and 4 do not list the same 25 storms.")
    return Inputs(storms, float(p4["gain_per_nt"]), float(p4["tau_hours"]),
                  float(p4["event_equal_rmse_log_density"]), sources)
