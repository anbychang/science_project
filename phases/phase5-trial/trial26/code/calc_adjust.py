"""Adjust R_near2 toward or away from R_quiet: ln R_est = ln R_near2 + d * (v1 f(age) + v2 extra)."""

import math
from dataclasses import dataclass

import numpy as np

TIME_SCALES_DAYS = (0.5, 1.0, 3.0)
ALPHAS = (0.0, 0.1, 1.0)
EXTRA_SCALE = {"block_max_abs_h_nt": 100.0, "block_r_std": 0.05}  # fixed scales, not fitted


@dataclass(frozen=True)
class Adjust:
    """none: R_near2 as it is. Otherwise one age term with time scale, maybe one extra term."""
    time_scale_days: float = 0.0
    extra: str = ""
    alpha: float = 0.0

    def terms(self) -> int:
        return 0 if self.time_scale_days == 0 else 1 + bool(self.extra)

    def simplicity_key(self) -> tuple:
        return (self.terms(), -self.alpha, self.time_scale_days, self.extra)

    def label(self) -> str:
        if self.terms() == 0:
            return "R_near2 (no adjustment)"
        extra = f" + {self.extra}" if self.extra else ""
        return f"age scale {self.time_scale_days:g} d{extra}, alpha={self.alpha:g}"


NONE = Adjust()


def adjust_list() -> list[Adjust]:
    single = [Adjust(t, "", a) for t in TIME_SCALES_DAYS for a in ALPHAS]
    double = [Adjust(t, e, a) for t in TIME_SCALES_DAYS for e in EXTRA_SCALE for a in ALPHAS]
    return [NONE] + single + double


def design(adjust: Adjust, d: np.ndarray, age: np.ndarray, extras: dict[str, np.ndarray]) -> np.ndarray:
    """Output: columns d * (1 - exp(-age / scale)) and, if set, d * extra / fixed scale."""
    columns = [d * (1.0 - np.exp(-age / adjust.time_scale_days))]
    if adjust.extra:
        columns.append(d * extras[adjust.extra] / EXTRA_SCALE[adjust.extra])
    return np.column_stack(columns)


def fit(adjust: Adjust, d, age, extras, y):
    """Input: training values, y = ln R_after - ln R_near2. Output: predictor of the correction.
    No intercept, so zero columns give R_near2; alpha 0 lets the correction be as large as it fits."""
    if adjust.terms() == 0:
        return lambda nd, na, ne: np.zeros(len(nd))
    x = design(adjust, d, age, extras)
    coef = np.linalg.solve(x.T @ x + adjust.alpha * np.eye(x.shape[1]), x.T @ y)
    return lambda nd, na, ne: design(adjust, nd, na, ne) @ coef


def subset(extras, mask):
    return {k: v[mask] for k, v in extras.items()}


def group_errors(adjusts, d, age, extras, y, groups) -> np.ndarray:
    """Output: [candidate x group] mean squared ln R error, each group left out once."""
    unique = np.unique(groups)
    errors = np.empty((len(adjusts), len(unique)))
    for k, g in enumerate(unique):
        test = groups == g
        for i, a in enumerate(adjusts):
            model = fit(a, d[~test], age[~test], subset(extras, ~test), y[~test])
            errors[i, k] = np.mean((model(d[test], age[test], subset(extras, test)) - y[test]) ** 2)
    return errors


def choose(adjusts, errors: np.ndarray) -> Adjust:
    """Simplest candidate within one paired SE of the best mean group error."""
    mean = errors.mean(axis=1)
    best = int(np.argmin(mean))
    se = (errors - errors[best]).std(axis=1, ddof=1) / math.sqrt(errors.shape[1])
    allowed = [a for a, m, s in zip(adjusts, mean, se) if m - mean[best] <= s]
    return min(allowed, key=Adjust.simplicity_key)
