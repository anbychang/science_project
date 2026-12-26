"""Inner selection on ln R error with paired differences to the best candidate."""

import math

import numpy as np

from calc_r_selection import Candidate, OuterResult, StormSet, fit


def choose_paired(candidates: list[Candidate], errors: np.ndarray) -> Candidate:
    """Input: [candidate x group] ln R MSE. Output: simplest candidate within one paired SE of the best."""
    mean = errors.mean(axis=1)
    best = int(np.argmin(mean))
    difference = errors - errors[best]
    standard_error = difference.std(axis=1, ddof=1) / math.sqrt(errors.shape[1])
    allowed = [c for c, m, se in zip(candidates, mean, standard_error) if m - mean[best] <= se]
    return min(allowed, key=Candidate.simplicity_key)


def inner_errors(storms: StormSet, rows: np.ndarray, gain: float,
                 candidates: list[Candidate]) -> np.ndarray:
    """Input: training rows only. Output: [candidate x inner group] mean squared ln R error."""
    y = storms.targets(gain)
    inner_groups = np.unique(storms.groups[rows])
    errors = np.empty((len(candidates), len(inner_groups)))
    for j, group in enumerate(inner_groups):
        held = rows[storms.groups[rows] == group]
        kept = rows[storms.groups[rows] != group]
        for i, candidate in enumerate(candidates):
            y_est = fit(candidate, storms.x[kept], y[kept]).predict(storms.x[held])
            errors[i, j] = float(np.mean((y[held] - y_est) ** 2))
    return errors


def outer_scores_paired(storms: StormSet, gain: float,
                        candidates: list[Candidate]) -> list[OuterResult]:
    """Leave one quiet group out; select by paired ln R error on the rest; score held-out storms."""
    results = []
    for group in np.unique(storms.groups):
        test = np.flatnonzero(storms.groups == group)
        train = np.flatnonzero(storms.groups != group)
        chosen = choose_paired(candidates, inner_errors(storms, train, gain, candidates))
        model = fit(chosen, storms.x[train], storms.targets(gain)[train])
        for row, y_est in zip(test, model.predict(storms.x[test])):
            rmse = math.sqrt(storms.stats[row].mse(gain, storms.log_r_quiet[row] + y_est))
            results.append(OuterResult(int(row), int(group), chosen, gain, float(y_est), rmse))
    return sorted(results, key=lambda r: r.row)


def final_model_paired(storms: StormSet, gain: float, candidates: list[Candidate]):
    """Run the paired selection on all groups and fit the chosen candidate on all storms."""
    rows = np.arange(len(storms.stats))
    chosen = choose_paired(candidates, inner_errors(storms, rows, gain, candidates))
    return fit(chosen, storms.x, storms.targets(gain))
