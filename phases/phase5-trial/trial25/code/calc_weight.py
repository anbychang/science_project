"""Learn one weight w: ln R_est = ln R_quiet + w * (ln R_near2 - ln R_quiet), w may depend on block age."""

import math
from dataclasses import dataclass

import numpy as np

THRESHOLDS_DAYS = (0.5, 1.0, 2.0, 3.0, 5.0, 7.0)


@dataclass(frozen=True)
class WeightRule:
    """fixed: w given. constant: one learned w. step: one w up to threshold_days, another after it.
    linear: w = a + b * age. Learned weights are least squares on ln R and clipped to [0, 1]."""
    kind: str
    value: float = 0.0
    threshold_days: float = 0.0

    def simplicity_key(self) -> tuple:
        params = {"fixed": 0, "constant": 1, "linear": 2, "step": 2}[self.kind]
        return (params, self.kind != "linear", self.threshold_days, -self.value)

    def label(self) -> str:
        if self.kind == "fixed":
            return {0.0: "R_quiet (w = 0)", 1.0: "R_near2 (w = 1)"}.get(self.value, f"fixed w = {self.value:g}")
        if self.kind == "step":
            return f"step at {self.threshold_days:g} d"
        return self.kind


def rule_list() -> list[WeightRule]:
    return ([WeightRule("fixed", 0.0), WeightRule("fixed", 1.0), WeightRule("constant"),
             WeightRule("linear")] + [WeightRule("step", threshold_days=t) for t in THRESHOLDS_DAYS])


def least_squares_weight(d: np.ndarray, y: np.ndarray) -> float:
    """Output: w that minimizes sum (y - w d)^2, clipped to [0, 1]; 0.5 if d is all zero."""
    denominator = float(np.sum(d * d))
    return 0.5 if denominator == 0 else min(1.0, max(0.0, float(np.sum(d * y)) / denominator))


def fit(rule: WeightRule, d: np.ndarray, age: np.ndarray, y: np.ndarray):
    """Input: training d = ln R_near2 - ln R_quiet, block age days, y = ln R_after - ln R_quiet.
    Output: a function of (d, age) that returns the weight w for new storms."""
    if rule.kind == "fixed":
        return lambda new_d, new_age: np.full(len(new_d), rule.value)
    if rule.kind == "constant":
        w = least_squares_weight(d, y)
        return lambda new_d, new_age: np.full(len(new_d), w)
    if rule.kind == "step":
        near = age <= rule.threshold_days
        whole = least_squares_weight(d, y)
        w_near = least_squares_weight(d[near], y[near]) if near.any() else whole
        w_far = least_squares_weight(d[~near], y[~near]) if (~near).any() else whole
        return lambda new_d, new_age: np.where(new_age <= rule.threshold_days, w_near, w_far)
    a = np.column_stack([d, d * age])
    a_coef, b_coef = np.linalg.lstsq(a, y, rcond=None)[0]
    return lambda new_d, new_age: np.clip(a_coef + b_coef * new_age, 0.0, 1.0)


def group_errors(rules, d, age, y, groups) -> np.ndarray:
    """Output: [rule x group] mean squared ln R error, each group left out once."""
    unique = np.unique(groups)
    errors = np.empty((len(rules), len(unique)))
    for k, g in enumerate(unique):
        test = groups == g
        for i, r in enumerate(rules):
            w = fit(r, d[~test], age[~test], y[~test])(d[test], age[test])
            errors[i, k] = np.mean((w * d[test] - y[test]) ** 2)
    return errors


def choose(rules, errors: np.ndarray) -> WeightRule:
    """Simplest rule within one paired SE of the best mean group error."""
    mean = errors.mean(axis=1)
    best = int(np.argmin(mean))
    se = (errors - errors[best]).std(axis=1, ddof=1) / math.sqrt(errors.shape[1])
    allowed = [r for r, m, s in zip(rules, mean, se) if m - mean[best] <= s]
    return min(allowed, key=WeightRule.simplicity_key)
