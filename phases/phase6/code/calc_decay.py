"""Turn a density series into semi-major-axis decay, fit one B_eff, and score it orbit by orbit.

Physics: da/dt = -B_eff * rho * sqrt(mu * a). All inputs are on a one-minute clock.
"""

import math

import numpy as np

MU_M3_S2 = 3.986004418e14
MINUTE_S = 60.0


def blocks(minute: np.ndarray) -> np.ndarray:
    """Input: sorted minute indices. Output: block id; a new block starts after any missing minute."""
    return np.r_[0, np.cumsum(np.diff(minute) != 1)]


def block_starts(block: np.ndarray) -> np.ndarray:
    """Output: index of each row's block start."""
    first = np.r_[0, np.flatnonzero(np.diff(block)) + 1]
    return np.repeat(first, np.diff(np.r_[first, len(block)]))


def cumulative_kernel(rho_kg_m3: np.ndarray, a_m: np.ndarray, block: np.ndarray) -> np.ndarray:
    """Output: K = integral of rho * sqrt(mu * a) dt from the block start (trapezoid, kg/m); 0 at each start."""
    f = rho_kg_m3 * np.sqrt(MU_M3_S2 * a_m)
    step = np.where(block[1:] == block[:-1], 0.5 * (f[1:] + f[:-1]) * MINUTE_S, 0.0)
    total = np.r_[0.0, np.cumsum(step)]
    return total - total[block_starts(block)]


def fit_beff(kernel: np.ndarray, observed_delta_a_m: np.ndarray) -> float:
    """Output: zero-intercept least squares B_eff in -delta_a = B_eff * K, m^2/kg."""
    b_eff = -float(kernel @ observed_delta_a_m) / float(kernel @ kernel)
    if not b_eff > 0:
        raise ValueError("B_eff must be positive.")
    return b_eff


def complete_orbits(minute: np.ndarray, u_rad: np.ndarray, a_m: np.ndarray) -> list[tuple[int, int, float]]:
    """Input: minutes with a usable POD a, their orbit angle in [0, 2 pi) and a. Output: (first minute,
    last minute, phase-weighted mean a) for every orbit from one u = 0 crossing to the next with no
    missing minute."""
    orbits = []
    run = blocks(minute)
    for r in np.unique(run):
        i = np.flatnonzero(run == r)
        crossing = i[1:][np.diff(u_rad[i]) < -math.pi]  # first minute after each u = 0 crossing
        for start, stop in zip(crossing, crossing[1:]):
            u = np.unwrap(u_rad[start:stop])
            a = a_m[start:stop]
            mean_a = float(np.sum(0.5 * (a[1:] + a[:-1]) * np.diff(u)) / (u[-1] - u[0]))
            orbits.append((int(minute[start]), int(minute[stop - 1]), mean_a))
    return orbits


def orbit_scores(orbits, minute: np.ndarray, block: np.ndarray, predicted: dict[str, np.ndarray]):
    """Input: complete orbits, one storm's model minutes, their blocks and predicted delta a per model.
    Output: one row per pair of adjacent orbits whose two end minutes lie in the same model block:
    (previous end, end, POD mean a, observed delta a, {model: predicted delta a})."""
    where = {int(m): j for j, m in enumerate(minute)}
    rows = []
    for (_, end0, a0), (start1, end1, a1) in zip(orbits, orbits[1:]):
        j0, j1 = where.get(end0), where.get(end1)
        if start1 != end0 + 1 or j0 is None or j1 is None or block[j0] != block[j1]:
            continue
        rows.append((end0, end1, a1, a1 - a0, {k: float(v[j1] - v[j0]) for k, v in predicted.items()}))
    return rows


def decay_diff(m0_error, ridge_error, resamples: int = 10_000, seed: int = 0) -> tuple[float, float, float]:
    """Total-decay diff 1 - mean|ridge| / mean|m0| and its 95% storm-resample interval."""
    m0, ridge = np.abs(np.asarray(m0_error, float)), np.abs(np.asarray(ridge_error, float))
    pick = np.random.default_rng(seed).integers(0, len(m0), (resamples, len(m0)))
    sample = 1 - ridge[pick].mean(axis=1) / m0[pick].mean(axis=1)
    low, high = np.percentile(sample, [2.5, 97.5])
    return float(1 - ridge.mean() / m0.mean()), float(low), float(high)
