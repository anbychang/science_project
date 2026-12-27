"""R_near: mean one-orbit ln R over orbits whose every minute has small |H|."""

import math

import numpy as np

from phases.phase4.code.calc_orbit_average import orbit_mean, orbit_support_ending_at

MINUTES_PER_ORBIT = 94


def long_quiet_log_r(u_rad: np.ndarray, pair_count: np.ndarray, rho_l2: np.ndarray,
                     rho_quiet: np.ndarray, h_nt: np.ndarray, gain: float,
                     h_max_nt: float) -> tuple[float, int]:
    """Input: span minutes in time order. Output: mean of ln(L2/quiet) - G*H over passing orbits,
    and the number of independent orbits (passing labels / 94). NaN if no orbit passes."""
    usable = np.isfinite(rho_l2) & np.isfinite(rho_quiet) & np.isfinite(h_nt) & (pair_count > 0)
    pairs = np.where(usable, pair_count, 0).astype(np.int16)
    support = orbit_support_ending_at(u_rad, pairs)
    means = [orbit_mean(np.where(usable, v, 0.0), pairs, support) for v in (rho_l2, rho_quiet, h_nt)]
    active = np.r_[0, np.cumsum(~(np.abs(np.nan_to_num(h_nt, nan=np.inf)) <= h_max_nt))]
    quiet_orbit = active[support["right"]] - active[support["left"]] == 0
    ok = support["valid"] & quiet_orbit & np.all(np.isfinite(means), axis=0)
    if not ok.any():
        return math.nan, 0
    log_r = np.log(means[0][ok] / means[1][ok]) - gain * means[2][ok]
    return float(log_r.mean()), int(ok.sum() // MINUTES_PER_ORBIT)
