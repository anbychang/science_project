"""Read the 25 storms' one-orbit means from Phase 4, with Phase 4's orbit window for other tau."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass

import numpy as np

from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase3.code.calc_sme_filter_and_orbit_average import sme_response
from phases.phase4.code.prep_storm_fit import (
    OUTPUT as PHASE4, PHASE1, PHASE1_METHOD, PHASE3, PHASE3_METHOD, TAU_HOURS, StormWindow,
    minute_sme, read_storm_windows,
)


EVENT_COUNT = 25
# Phase 4 keeps the minutes whose one-orbit window is valid and has all three means.
VALID_MINUTES = 214_912


@dataclass(frozen=True)
class StormOrbit:
    """One storm: its Phase 4 orbit window and the Phase 4 one-orbit means on valid minutes."""

    storm_id: str
    t0_time_us: int
    symh_min_nt: float
    window: StormWindow
    valid: np.ndarray
    rho_l2_orbit_kg_m3: np.ndarray
    rho_msis_quiet_orbit_kg_m3: np.ndarray
    rho_msis_orbit_kg_m3: np.ndarray
    r_quiet: float

    @property
    def valid_time_us(self) -> np.ndarray:
        return self.window.time_us[self.valid]

    @property
    def log_density_anomaly(self) -> np.ndarray:
        return np.log(self.rho_l2_orbit_kg_m3 / self.rho_msis_quiet_orbit_kg_m3)


def storm_response(sme_nt: np.ndarray, storms: list[StormOrbit],
                   tau_hours: float) -> list[np.ndarray]:
    """Return each storm's one-orbit mean SME response H in nT at one tau, on its valid minutes."""
    response = sme_response(sme_nt, tau_hours)
    return [storm.window.orbit_mean(response[storm.window.minute_index])[storm.valid]
            for storm in storms]


def check_sources(db: sqlite3.Connection) -> None:
    """Stop unless Phase 3 and Phase 4 were built from the current Phase 1 and Phase 3 files."""
    p1 = dict(db.execute("SELECT name,value FROM p1.feature_metadata"))
    p3 = dict(db.execute("SELECT name,value FROM p3.analysis_metadata"))
    p4 = dict(db.execute("SELECT name,value FROM p4.analysis_metadata"))
    phase1_sha256 = sha256_file(PHASE1)
    if (p1.get("method_version") != PHASE1_METHOD or p3.get("method_version") != PHASE3_METHOD
            or p3.get("phase1_sha256") != phase1_sha256 or p4.get("phase1_sha256") != phase1_sha256
            or p4.get("phase3_sha256") != sha256_file(PHASE3)
            or float(p4.get("tau_hours", "nan")) != TAU_HOURS):
        raise ValueError("Phase 3, Phase 4 and the Phase 1 minute source do not match.")


def read_storms(db: sqlite3.Connection, sme_nt: np.ndarray) -> list[StormOrbit]:
    """Pair each Phase 4 orbit window with the Phase 4 one-orbit means and check H at Phase 4 tau."""
    r_quiet = dict(db.execute("SELECT storm_id,quiet_density_multiplier FROM p3.quiet_r"))
    sym_h = dict(db.execute("SELECT minute_time_us,sym_h_nt FROM p1.swarm_a_minute_features"
                            " WHERE minute_time_us IN (SELECT DISTINCT minute_time_us FROM p3.quiet_density)"))
    means: dict[str, list[tuple]] = {}
    for row in db.execute("""
        SELECT storm_id,minute_time_us,h_orbit_nt,rho_l2_orbit_kg_m3,rho_msis_quiet_orbit_kg_m3,
               rho_msis_orbit_kg_m3
        FROM p4.storm_orbit_minute ORDER BY storm_id,minute_time_us
    """):
        means.setdefault(row[0], []).append(row[1:])
    storms = []
    for window in read_storm_windows(db):
        storm_id = window.storm_id
        values = np.array(means[storm_id], dtype=float)
        valid = np.isin(window.time_us, values[:, 0].astype(np.int64))
        if not np.array_equal(window.time_us[valid], values[:, 0].astype(np.int64)):
            raise ValueError(f"Phase 4 minute keys do not match its windows: {storm_id}")
        t0_time_us = int(np.datetime64(f"{storm_id[1:5]}-{storm_id[5:7]}-{storm_id[7:9]}T"
                                       f"{storm_id[10:12]}:{storm_id[12:14]}", "us").astype(np.int64))
        storms.append(StormOrbit(
            storm_id=storm_id, t0_time_us=t0_time_us, symh_min_nt=float(sym_h[t0_time_us]),
            window=window, valid=valid, rho_l2_orbit_kg_m3=values[:, 2],
            rho_msis_quiet_orbit_kg_m3=values[:, 3], rho_msis_orbit_kg_m3=values[:, 4],
            r_quiet=float(r_quiet[storm_id]),
        ))
        if storms[-1].r_quiet <= 0:
            raise ValueError(f"Invalid quiet R: {storm_id}")
    if len(storms) != EVENT_COUNT or sum(int(s.valid.sum()) for s in storms) != VALID_MINUTES:
        raise ValueError(f"Expected 25 storms and {VALID_MINUTES} valid minutes.")
    for storm, response in zip(storms, storm_response(sme_nt, storms, TAU_HOURS), strict=True):
        if not np.allclose(response, np.array(means[storm.storm_id])[:, 1], rtol=0, atol=1e-9):
            raise ValueError(f"H at the Phase 4 tau differs from Phase 4: {storm.storm_id}")
    return storms


def load_storm_orbit_inputs() -> tuple[np.ndarray, list[StormOrbit]]:
    """Return the Phase 1 SME clock and the 25 storms in time order."""
    with closing(sqlite3.connect(":memory:", uri=True)) as db:
        for alias, path in (("p1", PHASE1), ("p3", PHASE3), ("p4", PHASE4)):
            db.execute(f"ATTACH DATABASE ? AS {alias}", (path.resolve().as_uri() + "?mode=ro",))
        check_sources(db)
        sme_nt = minute_sme(db)
        return sme_nt, read_storms(db, sme_nt)
