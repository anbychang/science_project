"""Background ln R from a longer pre-storm span: one-orbit means whose whole orbit has small |H|."""

import math
from dataclasses import dataclass

import numpy as np

@dataclass(frozen=True)
class Span:
    """A longer quiet span: last `days` before the Phase 3 quiet end, orbits with max |H| <= h_max."""

    days: float
    h_max_nt: float

    def simplicity_key(self) -> tuple:
        return (self.days, self.h_max_nt)

    def label(self) -> str:
        return "R_quiet (Phase 3)" if self.days == 0 else f"{self.days:g} d, |H| <= {self.h_max_nt:g} nT"


R_QUIET = Span(0.0, 0.0)


def choose(candidates: list[Span], errors: np.ndarray) -> Span:
    """Input: [candidate x group] MSE. Output: simplest candidate within one paired SE of the best."""
    mean = errors.mean(axis=1)
    best = int(np.argmin(mean))
    difference = errors - errors[best]
    standard_error = difference.std(axis=1, ddof=1) / math.sqrt(errors.shape[1])
    allowed = [c for c, m, se in zip(candidates, mean, standard_error) if m - mean[best] <= se]
    return min(allowed, key=Span.simplicity_key)
