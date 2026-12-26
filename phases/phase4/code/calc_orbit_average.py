"""Average minute values over the one orbit that ends at each minute.

This is the only orbit window in the project from Phase 4 on: the minutes whose
orbit angle u is in (u[i] - 2*pi, u[i]], labeled with the last minute i.
"""

import math

import numpy as np


ORBIT_RAD = 2 * math.pi
MIN_PAIRED_COVERAGE = 0.80


def orbit_support_ending_at(u_rad: np.ndarray, pair_count: np.ndarray) -> dict:
    """Input: [increasing unwrapped u], [native 30 s pair counts]. Output: window arrays."""
    if len(u_rad) != len(pair_count) or np.any(np.diff(u_rad) <= 0):
        raise ValueError("Orbit angle and pair counts need equal, increasing rows.")
    if np.any((pair_count < 0) | (pair_count > 2)):
        raise ValueError("Native 30-second pair count must be 0, 1, or 2.")
    left = np.searchsorted(u_rad, u_rad - ORBIT_RAD, side="right")
    right = np.arange(1, len(u_rad) + 1)
    cumulative_count = np.r_[0, np.cumsum(pair_count)]
    paired = cumulative_count[right] - cumulative_count[left]
    coverage = paired / (2 * (right - left))
    full = u_rad - ORBIT_RAD >= u_rad[0]
    valid = full & (coverage >= MIN_PAIRED_COVERAGE) & (paired > 0)
    return {"left": left, "right": right, "paired": paired, "coverage": coverage, "valid": valid}


def orbit_mean(values: np.ndarray, pair_count: np.ndarray, support: dict) -> np.ndarray:
    """Input: [minute values], [pair counts], window arrays. Output: [pair-weighted orbit means]."""
    if len(values) != len(pair_count) or np.any(~np.isfinite(values) & (pair_count > 0)):
        raise ValueError("Every paired minute value must be finite and aligned.")
    weighted = np.where(pair_count > 0, values, 0.0) * pair_count
    cumulative_sum = np.r_[0.0, np.cumsum(weighted)]
    window_sum = cumulative_sum[support["right"]] - cumulative_sum[support["left"]]
    means = np.full(len(values), np.nan)
    valid = support["valid"]
    means[valid] = window_sum[valid] / support["paired"][valid]
    return means
