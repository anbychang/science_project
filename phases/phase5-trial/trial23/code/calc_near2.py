"""R_near2: ln R from the quiet 3-orbit block nearest before the cutoff."""

import math
from dataclasses import dataclass

import numpy as np

BLOCK_MINUTES = 281  # 3 orbits of 93.7 min
H_MAX_NT = 100.0
MIN_COVERAGE = 0.8


@dataclass(frozen=True)
class Lookback:
    """How far before the cutoff to search for the block; 0 means use R_quiet."""
    days: float

    def simplicity_key(self) -> tuple:
        return (self.days,)

    def label(self) -> str:
        return "R_quiet (Phase 3)" if self.days == 0 else f"R_near2, lookback {self.days:g} d"


R_QUIET = Lookback(0.0)


def nearest_block_log_r(pair_count: np.ndarray, rho_l2: np.ndarray, rho_quiet: np.ndarray,
                        h_nt: np.ndarray, gain: float) -> tuple[float, float]:
    """Input: minutes in time order, ending at the cutoff. Output: ln R of the latest block whose
    every minute has |H| <= 100 nT and >= 80% usable minutes, and its end in minutes before the
    cutoff. ln R = ln(sum w*L2 / sum w*quiet) - G * (sum w*H / sum w). NaN, NaN if none."""
    usable = np.isfinite(rho_l2) & np.isfinite(rho_quiet) & np.isfinite(h_nt) & (pair_count > 0)
    w = np.where(usable, pair_count, 0).astype(float)
    loud = ~(np.abs(np.nan_to_num(h_nt, nan=np.inf)) <= H_MAX_NT)
    sums = [np.r_[0.0, np.cumsum(v)] for v in
            (loud, usable, w, w * np.nan_to_num(rho_l2), w * np.nan_to_num(rho_quiet), w * np.nan_to_num(h_nt))]
    count = len(h_nt)
    for end in range(count, BLOCK_MINUTES - 1, -1):
        start = end - BLOCK_MINUTES
        loud_n, usable_n, w_sum, l2_sum, quiet_sum, h_sum = (s[end] - s[start] for s in sums)
        if loud_n == 0 and usable_n >= MIN_COVERAGE * BLOCK_MINUTES:
            return math.log(l2_sum / quiet_sum) - gain * h_sum / w_sum, float(count - end)
    return math.nan, math.nan


def choose(candidates: list[Lookback], errors: np.ndarray) -> Lookback:
    """Input: [candidate x group] MSE. Output: simplest candidate within one paired SE of the best."""
    mean = errors.mean(axis=1)
    best = int(np.argmin(mean))
    difference = errors - errors[best]
    standard_error = difference.std(axis=1, ddof=1) / math.sqrt(errors.shape[1])
    allowed = [c for c, m, se in zip(candidates, mean, standard_error) if m - mean[best] <= se]
    return min(allowed, key=Lookback.simplicity_key)


