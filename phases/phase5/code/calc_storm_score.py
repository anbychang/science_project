"""Storm cutoff, scored minutes and scores shared by Phase 5 and its trials."""

import datetime as dt
import math
import sqlite3
from dataclasses import dataclass

import numpy as np

from phases.phase5.code.load_r_estimate_inputs import MINUTE_US

CUTOFF_US = 24 * 3600 * 1_000_000
SCORE_MARGIN_US = 95 * MINUTE_US  # one orbit: a scored orbit window holds no L2 from before the cutoff


def storm_minimum_us(db: sqlite3.Connection, storm_id: str) -> int:
    """Input: storm_id like S20240511T0214. Output: its SYM-H minimum time, checked <= -100 nT."""
    time = dt.datetime.strptime(storm_id[1:], "%Y%m%dT%H%M").replace(tzinfo=dt.timezone.utc)
    time_us = int(time.timestamp()) * 1_000_000
    (sym_h,) = db.execute("SELECT sym_h_nt FROM p1.swarm_a_minute_features WHERE minute_time_us=?",
                          (time_us,)).fetchone()
    if sym_h is None or sym_h > -100:
        raise ValueError(f"{storm_id} is not at a SYM-H <= -100 nT minute.")
    return time_us


def scored_minutes(db: sqlite3.Connection, storm_id: str, cutoff_us: int) -> dict[str, np.ndarray]:
    """Output: Phase 4 orbit minutes after cutoff + one orbit: z, H and ln(MSIS full / quiet)."""
    rows = np.array(db.execute(
        "SELECT h_orbit_nt,rho_l2_orbit_kg_m3,rho_msis_quiet_orbit_kg_m3,rho_msis_orbit_kg_m3"
        " FROM p4.storm_orbit_minute WHERE storm_id=? AND minute_time_us>=? ORDER BY minute_time_us",
        (storm_id, cutoff_us + SCORE_MARGIN_US)).fetchall(), float)
    if np.isnan(rows[:, 3]).any():
        raise ValueError(f"{storm_id}: a scored minute has no full-MSIS orbit mean.")
    return {"h": rows[:, 0], "z": np.log(rows[:, 1] / rows[:, 2]), "msis": np.log(rows[:, 3] / rows[:, 2])}


@dataclass(frozen=True)


class MinuteStats:
    """One storm's Phase 4 minutes as means and variances of z = ln(L2/quiet) and H."""
    count: int
    mean_z: float
    mean_h: float
    var_z: float
    cov_zh: float
    var_h: float

    @classmethod
    def from_minutes(cls, z: np.ndarray, h: np.ndarray) -> "MinuteStats":
        """Input: per-minute z and H nT. Output: population means and (co)variances."""
        dz, dh = z - z.mean(), h - h.mean()
        return cls(len(z), float(z.mean()), float(h.mean()), float(np.mean(dz * dz)),
                   float(np.mean(dz * dh)), float(np.mean(dh * dh)))

    def log_r_fit(self, gain: float) -> float:
        """Input: G 1/nT. Output: the in-sample ln R that minimizes this storm's error."""
        return self.mean_z - gain * self.mean_h

    def mse(self, gain: float, log_r: float) -> float:
        """Input: G 1/nT, ln R. Output: mean of (z - ln R - G*H)^2 over the storm minutes."""
        spread = self.var_z - 2 * gain * self.cov_zh + gain * gain * self.var_h
        return spread + (self.log_r_fit(gain) - log_r) ** 2


def quiet_groups(quiet_periods: list[tuple[int, int]]) -> np.ndarray:
    """Input: quiet period [start, end) per storm. Output: group index; same period, same group."""
    order = {period: index for index, period in enumerate(sorted(set(quiet_periods)))}
    return np.array([order[period] for period in quiet_periods], dtype=int)


def paired_summary(group_mse: np.ndarray, base_group_mse: np.ndarray) -> str:
    """Output: groups better, mean group MSE difference and its SE against a base."""
    difference = group_mse - base_group_mse
    se = difference.std(ddof=1) / math.sqrt(len(difference))
    return f"groups better {int((difference < 0).sum())}/{len(difference)}, mean {difference.mean():+.4f}, SE {se:.4f}"
