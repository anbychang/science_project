"""Read the 25 storm windows from Phase 1 and Phase 3 as minute values, with no orbit average."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase1.code.minute_limits import check_minute_use
from phases.phase3.code.calc_sme_filter_and_orbit_average import sme_response
from phases.phase4.code.prep_storm_fit import (
    MINUTE_US, PHASE1, PHASE1_METHOD, PHASE3, PHASE3_METHOD, START_US, STOP_US, minute_sme,
)


EVENT_COUNT = 25
# Same rule as Phase 4: L2, quiet density and the warmed SME response must all exist.
VALID_MINUTES = 217_613


@dataclass(frozen=True)
class StormMinutes:
    """One storm window: every minute key, plus the density values on the valid minutes."""

    storm_id: str
    t0_time_us: int
    symh_min_nt: float
    time_us: np.ndarray
    minute_index: np.ndarray
    valid: np.ndarray
    rho_l2_kg_m3: np.ndarray
    rho_msis_quiet_kg_m3: np.ndarray
    rho_msis_kg_m3: np.ndarray
    r_quiet: float

    @property
    def valid_time_us(self) -> np.ndarray:
        return self.time_us[self.valid]

    @property
    def log_density_anomaly(self) -> np.ndarray:
        return np.log(self.rho_l2_kg_m3 / self.rho_msis_quiet_kg_m3)


def storm_response(sme_nt: np.ndarray, storms: list[StormMinutes],
                   tau_hours: float) -> list[np.ndarray]:
    """Return each storm's SME response H in nT at one tau, on its valid minutes."""
    response = sme_response(sme_nt, tau_hours)
    return [response[storm.minute_index][storm.valid] for storm in storms]


def check_sources(db: sqlite3.Connection) -> None:
    """Stop unless Phase 3 was built from the current Phase 1 file."""
    p1 = dict(db.execute("SELECT name,value FROM p1.feature_metadata"))
    p3 = dict(db.execute("SELECT name,value FROM p3.analysis_metadata"))
    if (p1.get("method_version") != PHASE1_METHOD or p3.get("method_version") != PHASE3_METHOD
            or p3.get("phase1_sha256") != sha256_file(PHASE1)):
        raise ValueError("Phase 3 and the Phase 1 minute source do not match.")


def read_storms(db: sqlite3.Connection, sme_nt: np.ndarray) -> list[StormMinutes]:
    """Read each storm window and keep the minutes that Phase 4 also fits."""
    check_minute_use(("minute_time_us", "rho_l2_kg_m3", "rho_msis_kg_m3", "sym_h_nt"),
                     START_US, STOP_US)
    r_quiet = dict(db.execute("SELECT storm_id,quiet_density_multiplier FROM p3.quiet_r"))
    # The NaN minutes of the SME response do not depend on tau: gaps and 3-day warm-up.
    response_exists = np.isfinite(sme_response(sme_nt, 0.0))
    rows = db.execute("""
        SELECT q.storm_id,q.minute_time_us,p.rho_l2_kg_m3,
               q.rho_msis_quiet_kg_m3,p.rho_msis_kg_m3,p.sym_h_nt
        FROM p3.quiet_density q JOIN p1.swarm_a_minute_features p USING(minute_time_us)
        ORDER BY q.minute_time_us
    """).fetchall()
    grouped: dict[str, list[tuple]] = {}
    for row in rows:
        grouped.setdefault(row[0], []).append(row[1:])
    storms = []
    for storm_id, storm_rows in grouped.items():
        time_us = np.array([row[0] for row in storm_rows], dtype=np.int64)
        if np.any(np.diff(time_us) != MINUTE_US):
            raise ValueError(f"Storm minutes are not consecutive: {storm_id}")
        values = np.array([row[1:] for row in storm_rows], dtype=float)
        t0_time_us = int(np.datetime64(f"{storm_id[1:5]}-{storm_id[5:7]}-{storm_id[7:9]}T"
                                       f"{storm_id[10:12]}:{storm_id[12:14]}", "us").astype(np.int64))
        t0_row = int(np.flatnonzero(time_us == t0_time_us)[0])
        minute_index = (time_us - START_US) // MINUTE_US
        valid = (np.isfinite(values[:, 0]) & np.isfinite(values[:, 1])
                 & response_exists[minute_index])
        storms.append(StormMinutes(
            storm_id=storm_id, t0_time_us=t0_time_us,
            symh_min_nt=float(values[t0_row, 3]),
            time_us=time_us, minute_index=minute_index, valid=valid,
            rho_l2_kg_m3=values[valid, 0], rho_msis_quiet_kg_m3=values[valid, 1],
            rho_msis_kg_m3=values[valid, 2], r_quiet=float(r_quiet[storm_id]),
        ))
    if len(storms) != EVENT_COUNT or sum(int(s.valid.sum()) for s in storms) != VALID_MINUTES:
        raise ValueError(f"Expected 25 storms and {VALID_MINUTES} valid minutes.")
    for storm in storms:
        densities = (storm.rho_l2_kg_m3, storm.rho_msis_quiet_kg_m3, storm.rho_msis_kg_m3)
        if storm.r_quiet <= 0 or any(not np.all(np.isfinite(d) & (d > 0)) for d in densities):
            raise ValueError(f"Invalid minute density: {storm.storm_id}")
    return storms


def load_storm_minute_inputs() -> tuple[np.ndarray, list[StormMinutes]]:
    """Return the Phase 1 SME clock and the 25 storms in time order."""
    with closing(sqlite3.connect(":memory:", uri=True)) as db:
        for alias, path in (("p1", PHASE1), ("p3", PHASE3)):
            db.execute(f"ATTACH DATABASE ? AS {alias}", (path.resolve().as_uri() + "?mode=ro",))
        check_sources(db)
        sme_nt = minute_sme(db)
        return sme_nt, read_storms(db, sme_nt)
