"""Read the 25 storm windows from Phase 1 and Phase 3 and average them over one orbit."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase1.code.minute_limits import check_minute_use
from phases.phase3.code.calc_sme_filter_and_orbit_average import (
    phase_support, phase_weighted_mean, sme_response,
)
from phases.phase4.code.prep_storm_fit import (
    MINUTE_US, PHASE1, PHASE1_METHOD, PHASE3, PHASE3_METHOD, START_US, STOP_US, minute_sme,
)


EVENT_COUNT = 25
VALID_PHASE_MINUTES = 214_907


@dataclass(frozen=True)
class StormPhase:
    """One storm window: every minute, plus orbit-phase means on the valid minutes."""

    storm_id: str
    t0_time_us: int
    symh_min_nt: float
    time_us: np.ndarray
    u_rel_rad: np.ndarray
    pair_count: np.ndarray
    minute_index: np.ndarray
    support: dict
    rho_l2_phase_kg_m3: np.ndarray
    rho_msis_quiet_phase_kg_m3: np.ndarray
    rho_msis_full_phase_kg_m3: np.ndarray
    r_quiet: float

    @property
    def valid(self) -> np.ndarray:
        return self.support["valid"]

    @property
    def valid_time_us(self) -> np.ndarray:
        return self.time_us[self.valid]

    @property
    def log_density_anomaly(self) -> np.ndarray:
        return np.log(self.rho_l2_phase_kg_m3 / self.rho_msis_quiet_phase_kg_m3)


def phase_mean(storm: StormPhase, minute_values: np.ndarray) -> np.ndarray:
    """Average minute values over one orbit centered on each valid minute."""
    return phase_weighted_mean(minute_values, storm.pair_count, storm.support)[storm.valid]


def phase_response(sme_nt: np.ndarray, storms: list[StormPhase], tau_hours: float,
                   valid_only: bool = True) -> list[np.ndarray]:
    """Return each storm's orbit-phase mean of the SME response at one tau."""
    response = sme_response(sme_nt, tau_hours)
    means = [phase_weighted_mean(response[storm.minute_index], storm.pair_count, storm.support)
             for storm in storms]
    return [mean[storm.valid] for mean, storm in zip(means, storms, strict=True)] if valid_only else means


def check_sources(db: sqlite3.Connection) -> None:
    """Stop unless Phase 3 was built from the current Phase 1 file."""
    p1 = dict(db.execute("SELECT name,value FROM p1.feature_metadata"))
    p3 = dict(db.execute("SELECT name,value FROM p3.analysis_metadata"))
    if (p1.get("method_version") != PHASE1_METHOD or p3.get("method_version") != PHASE3_METHOD
            or p3.get("phase1_sha256") != sha256_file(PHASE1)):
        raise ValueError("Phase 3 and the Phase 1 minute source do not match.")


def read_storms(db: sqlite3.Connection) -> list[StormPhase]:
    """Read each storm window and build its orbit-phase support and density means."""
    check_minute_use(("minute_time_us", "u_rad", "paired_sample_count", "rho_l2_kg_m3",
                      "rho_msis_kg_m3", "sym_h_nt"), START_US, STOP_US)
    r_quiet = dict(db.execute("SELECT storm_id,quiet_density_multiplier FROM p3.quiet_r"))
    rows = db.execute("""
        SELECT q.storm_id,q.minute_time_us,p.u_rad,p.paired_sample_count,p.rho_l2_kg_m3,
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
        pair_count = values[:, 1].astype(np.int16)
        t0_time_us = int(np.datetime64(f"{storm_id[1:5]}-{storm_id[5:7]}-{storm_id[7:9]}T"
                                       f"{storm_id[10:12]}:{storm_id[12:14]}", "us").astype(np.int64))
        t0_row = int(np.flatnonzero(time_us == t0_time_us)[0])
        u_rel = np.unwrap(values[:, 0])
        u_rel -= u_rel[t0_row]
        support = phase_support(u_rel, pair_count)
        storm = StormPhase(
            storm_id=storm_id, t0_time_us=t0_time_us,
            symh_min_nt=float(values[t0_row, 5]),
            time_us=time_us, u_rel_rad=u_rel, pair_count=pair_count,
            minute_index=(time_us - START_US) // MINUTE_US, support=support,
            rho_l2_phase_kg_m3=np.array([]), rho_msis_quiet_phase_kg_m3=np.array([]),
            rho_msis_full_phase_kg_m3=np.array([]), r_quiet=float(r_quiet[storm_id]),
        )
        storms.append(StormPhase(**{
            **storm.__dict__,
            "rho_l2_phase_kg_m3": phase_mean(storm, values[:, 2]),
            "rho_msis_quiet_phase_kg_m3": phase_mean(storm, values[:, 3]),
            "rho_msis_full_phase_kg_m3": phase_mean(storm, values[:, 4]),
        }))
    if len(storms) != EVENT_COUNT or sum(int(s.valid.sum()) for s in storms) != VALID_PHASE_MINUTES:
        raise ValueError("Expected 25 storms and 214907 valid orbit-phase minutes.")
    for storm in storms:
        densities = (storm.rho_l2_phase_kg_m3, storm.rho_msis_quiet_phase_kg_m3,
                     storm.rho_msis_full_phase_kg_m3)
        if storm.r_quiet <= 0 or any(not np.all(np.isfinite(d) & (d > 0)) for d in densities):
            raise ValueError(f"Invalid orbit-phase density: {storm.storm_id}")
    return storms


def load_orbit_phase_inputs() -> tuple[np.ndarray, list[StormPhase]]:
    """Return the Phase 1 SME clock and the 25 storms in time order."""
    with closing(sqlite3.connect(":memory:", uri=True)) as db:
        for alias, path in (("p1", PHASE1), ("p3", PHASE3)):
            db.execute(f"ATTACH DATABASE ? AS {alias}", (path.resolve().as_uri() + "?mode=ro",))
        check_sources(db)
        return minute_sme(db), read_storms(db)
