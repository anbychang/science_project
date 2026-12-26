"""Blend our storm model with full MSIS in log density; select the weight by nested group CV."""

import math
from dataclasses import dataclass

import numpy as np

CONSTANT_WEIGHTS = tuple(round(0.1 * i, 1) for i in range(11))
SLOPE_CENTERS = (0.3, 0.5, 0.7)
SLOPES_PER_NT = (-0.005, -0.002, 0.002, 0.005)


@dataclass(frozen=True)
class Blend:
    """Weight on our model: w(h) = sigmoid(logit(center) + slope * h); slope 0 means constant."""

    center: float
    slope_per_nt: float = 0.0

    def weight(self, h_nt: np.ndarray) -> np.ndarray:
        if self.slope_per_nt == 0.0:
            return np.full(len(h_nt), self.center)
        logit = math.log(self.center / (1 - self.center))
        return 1 / (1 + np.exp(-(logit + self.slope_per_nt * h_nt)))

    def simplicity_key(self) -> tuple:
        """Our model alone first, then constant weights near it, then h-dependent weights."""
        return (self.slope_per_nt != 0.0, round(1 - self.center, 6), abs(self.slope_per_nt))

    def label(self) -> str:
        return f"w={self.center:g}" if self.slope_per_nt == 0 else \
            f"w=sigmoid(logit({self.center:g}) + {self.slope_per_nt:g}*h)"


def candidate_list() -> list[Blend]:
    """Output: 11 constant weights (w=1 is our model, w=0 is MSIS) and 12 h-dependent weights."""
    return ([Blend(w) for w in CONSTANT_WEIGHTS]
            + [Blend(c, s) for c in SLOPE_CENTERS for s in SLOPES_PER_NT])


@dataclass(frozen=True)
class Storm:
    """Phase 4 orbit minutes of one storm. All logs are relative to quiet MSIS."""

    log_density_ratio: np.ndarray
    h_nt: np.ndarray
    log_msis_ratio: np.ndarray
    log_r_quiet: float
    group: int

    def predict(self, blend: Blend, gain: float) -> np.ndarray:
        """Input: blend, G. Output: predicted ln(density / quiet MSIS) per minute."""
        w = blend.weight(self.h_nt)
        return w * (self.log_r_quiet + gain * self.h_nt) + (1 - w) * self.log_msis_ratio

    def mse(self, blend: Blend, gain: float) -> float:
        return float(np.mean((self.log_density_ratio - self.predict(blend, gain)) ** 2))


def choose(candidates: list[Blend], errors: np.ndarray) -> Blend:
    """Input: [candidate x group] MSE. Output: simplest candidate within one paired SE of the best."""
    mean = errors.mean(axis=1)
    best = int(np.argmin(mean))
    difference = errors - errors[best]
    standard_error = difference.std(axis=1, ddof=1) / math.sqrt(errors.shape[1])
    allowed = [c for c, m, se in zip(candidates, mean, standard_error) if m - mean[best] <= se]
    return min(allowed, key=Blend.simplicity_key)


def group_errors(storms: list[Storm], rows: np.ndarray, gain: float,
                 candidates: list[Blend]) -> np.ndarray:
    """Output: [candidate x group] mean storm MSE over the given rows, one column per quiet group."""
    groups = np.array([storms[r].group for r in rows])
    unique = np.unique(groups)
    errors = np.empty((len(candidates), len(unique)))
    for j, group in enumerate(unique):
        members = rows[groups == group]
        for i, blend in enumerate(candidates):
            errors[i, j] = np.mean([storms[r].mse(blend, gain) for r in members])
    return errors


@dataclass(frozen=True)
class OuterResult:
    row: int
    outer_group: int
    blend: Blend
    rmse: float


def outer_scores(storms: list[Storm], gain: float, candidates: list[Blend]) -> list[OuterResult]:
    """Leave one quiet group out; choose the blend on the other groups; score held-out storms.

    The blend has no fitted parameter, so the inner choice uses each training group as one column.
    """
    groups = np.array([s.group for s in storms])
    results = []
    for group in np.unique(groups):
        train = np.flatnonzero(groups != group)
        chosen = choose(candidates, group_errors(storms, train, gain, candidates))
        for row in np.flatnonzero(groups == group):
            results.append(OuterResult(int(row), int(group), chosen,
                                       math.sqrt(storms[row].mse(chosen, gain))))
    return sorted(results, key=lambda r: r.row)
