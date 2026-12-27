"""Ridge that learns how far to lean from the midpoint of ln R_near2 and ln R_quiet."""

import math
from dataclasses import dataclass

import numpy as np

FEATURES = ("d", "log_r_quiet", "block_r_std", "block_age_days", "block_mean_abs_h_nt",
            "block_max_abs_h_nt", "block_coverage", "d_log_f107_block", "quiet_age_days",
            "d_x_block_age")
GROUPS = {"A": (0, 1), "A+B": (0, 1, 2), "A+B+C": tuple(range(8)), "all": tuple(range(10))}
ALPHAS = (0.1, 1.0, 10.0, 100.0, 1000.0)


def block_features(pairs: np.ndarray, rho_l2: np.ndarray, rho_quiet: np.ndarray,
                   h_nt: np.ndarray, gain: float) -> dict[str, float]:
    """Input: the block minutes in time order. Output: ln R of the block, the standard deviation
    of the three orbit ln R, mean and max |H| nT, and the usable-minute fraction."""
    usable = np.isfinite(rho_l2) & np.isfinite(rho_quiet) & np.isfinite(h_nt) & (pairs > 0)
    w = np.where(usable, pairs, 0).astype(float)
    l2, quiet, h = (np.nan_to_num(v) for v in (rho_l2, rho_quiet, h_nt))

    def log_r(part: slice) -> float:
        return math.log(np.sum(w[part] * l2[part]) / np.sum(w[part] * quiet[part])) \
            - gain * np.sum(w[part] * h[part]) / np.sum(w[part])

    n = len(h_nt)
    edges = [round(k * n / 3) for k in range(4)]
    orbit = [log_r(slice(a, b)) for a, b in zip(edges[:-1], edges[1:]) if w[a:b].sum() > 0]
    return {"log_r": log_r(slice(0, n)), "r_std": float(np.std(orbit, ddof=1)) if len(orbit) > 1 else 0.0,
            "mean_abs_h_nt": float(np.mean(np.abs(h_nt))), "max_abs_h_nt": float(np.max(np.abs(h_nt))),
            "coverage": float(usable.mean())}


@dataclass(frozen=True)
class Candidate:
    """M0: the midpoint. M1: midpoint plus a constant. Otherwise a feature group with a penalty."""
    group: str
    alpha: float = 0.0

    def columns(self) -> tuple[int, ...]:
        return GROUPS.get(self.group, ())

    def simplicity_key(self) -> tuple:
        rank = {"M0": -2, "M1": -1}.get(self.group, len(self.columns()))
        return (rank, -self.alpha)

    def label(self) -> str:
        return self.group if self.group in ("M0", "M1") else f"{self.group} alpha={self.alpha:g}"


def candidate_list() -> list[Candidate]:
    return [Candidate("M0"), Candidate("M1")] + [Candidate(g, a) for g in GROUPS for a in ALPHAS]


def fit(candidate: Candidate, x: np.ndarray, y: np.ndarray):
    """Input: training features and targets. Output: a function that predicts targets."""
    if candidate.group == "M0":
        return lambda new_x: np.zeros(len(new_x))
    intercept = float(y.mean())
    if candidate.group == "M1":
        return lambda new_x: np.full(len(new_x), intercept)
    cols = list(candidate.columns())
    center, scale = x[:, cols].mean(axis=0), x[:, cols].std(axis=0)
    scale[scale == 0] = 1.0
    z = (x[:, cols] - center) / scale
    coef = np.linalg.solve(z.T @ z + candidate.alpha * np.eye(len(cols)), z.T @ (y - intercept))
    return lambda new_x: intercept + ((new_x[:, cols] - center) / scale) @ coef


def group_errors(candidates, x, y, groups) -> np.ndarray:
    """Output: [candidate x group] mean squared target error, each group left out once."""
    unique = np.unique(groups)
    errors = np.empty((len(candidates), len(unique)))
    for k, g in enumerate(unique):
        test = groups == g
        for i, c in enumerate(candidates):
            errors[i, k] = np.mean((fit(c, x[~test], y[~test])(x[test]) - y[test]) ** 2)
    return errors


def choose(candidates, errors: np.ndarray) -> Candidate:
    """Simplest candidate within one paired SE of the best mean group error."""
    mean = errors.mean(axis=1)
    best = int(np.argmin(mean))
    se = (errors - errors[best]).std(axis=1, ddof=1) / math.sqrt(errors.shape[1])
    allowed = [c for c, m, s in zip(candidates, mean, se) if m - mean[best] <= s]
    return min(allowed, key=Candidate.simplicity_key)
