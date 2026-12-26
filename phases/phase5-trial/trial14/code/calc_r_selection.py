"""Candidate models, inner group selection and outer group scores for ln(R_fit / R_quiet)."""

import itertools
import math
from dataclasses import dataclass

import numpy as np

RIDGE_ALPHAS = (0.1, 1.0, 10.0)
MODEL_RANK = {"M0": 0, "M1": 1, "M2": 2, "M3": 3}


@dataclass(frozen=True)
class MinuteStats:
    """One storm's Phase 4 minutes as means and variances of z = ln(L2/quiet) and H."""
    count: int
    mean_z: float
    mean_h: float
    var_z: float
    cov_zh: float
    var_h: float

    @classmethod
    def from_minutes(cls, z: np.ndarray, h: np.ndarray) -> "MinuteStats":
        """Input: per-minute z and H nT. Output: population means and (co)variances."""
        dz, dh = z - z.mean(), h - h.mean()
        return cls(len(z), float(z.mean()), float(h.mean()), float(np.mean(dz * dz)),
                   float(np.mean(dz * dh)), float(np.mean(dh * dh)))

    def log_r_fit(self, gain: float) -> float:
        """Input: G 1/nT. Output: the in-sample ln R that minimizes this storm's error."""
        return self.mean_z - gain * self.mean_h

    def mse(self, gain: float, log_r: float) -> float:
        """Input: G 1/nT, ln R. Output: mean of (z - ln R - G*H)^2 over the storm minutes."""
        spread = self.var_z - 2 * gain * self.cov_zh + gain * gain * self.var_h
        return spread + (self.log_r_fit(gain) - log_r) ** 2


def fit_gain(stats: list[MinuteStats]) -> float:
    """Input: storms. Output: event-equal shared G, the Phase 4 closed form."""
    return sum(s.cov_zh for s in stats) / sum(s.var_h for s in stats)


def event_rmse(stats: list[MinuteStats], gain: float, log_r: np.ndarray) -> float:
    """Input: storms, G, ln R per storm. Output: event-equal log-density RMSE."""
    return math.sqrt(float(np.mean([s.mse(gain, lr) for s, lr in zip(stats, log_r)])))


@dataclass(frozen=True)
class Candidate:
    model: str
    features: tuple[int, ...] = ()
    alpha: float = 0.0
    order: int = 0

    def simplicity_key(self) -> tuple:
        """Smaller is simpler: model rank, then stronger penalty, then list order."""
        return MODEL_RANK[self.model], -self.alpha, self.order


def candidate_list(feature_count: int) -> list[Candidate]:
    """Input: number of features. Output: M0, M1, one M2 per feature, M3 per pair and alpha."""
    specs = [("M0", (), 0.0), ("M1", (), 0.0)]
    specs += [("M2", (i,), 0.0) for i in range(feature_count)]
    specs += [("M3", pair, alpha) for pair in itertools.combinations(range(feature_count), 2)
              for alpha in RIDGE_ALPHAS]
    return [Candidate(model, features, alpha, order) for order, (model, features, alpha)
            in enumerate(specs)]


@dataclass(frozen=True)
class FittedModel:
    candidate: Candidate
    center: np.ndarray
    scale: np.ndarray
    intercept: float
    coef: np.ndarray

    def predict(self, x: np.ndarray) -> np.ndarray:
        """Input: feature rows. Output: estimated ln(R_fit / R_quiet)."""
        columns = x[:, list(self.candidate.features)]
        return self.intercept + ((columns - self.center) / self.scale) @ self.coef


def fit(candidate: Candidate, x: np.ndarray, y: np.ndarray) -> FittedModel:
    """Input: candidate, training features and targets. Output: fitted model."""
    width = len(candidate.features)
    if candidate.model == "M0":
        return FittedModel(candidate, np.zeros(0), np.ones(0), 0.0, np.zeros(0))
    if candidate.model == "M1":
        return FittedModel(candidate, np.zeros(0), np.ones(0), float(y.mean()), np.zeros(0))
    columns = x[:, list(candidate.features)]
    center = columns.mean(axis=0)
    scale = columns.std(axis=0) if candidate.model == "M3" else np.ones(width)
    if np.any(scale <= 0) or np.any(np.ptp(columns, axis=0) <= 0):
        raise ValueError(f"Feature without spread in {candidate}.")
    centered = (columns - center) / scale
    penalty = candidate.alpha * np.eye(width)
    coef = np.linalg.solve(centered.T @ centered + penalty, centered.T @ (y - y.mean()))
    return FittedModel(candidate, center, scale, float(y.mean()), coef)


@dataclass(frozen=True)
class StormSet:
    x: np.ndarray
    log_r_quiet: np.ndarray
    stats: list[MinuteStats]
    groups: np.ndarray

    def targets(self, gain: float) -> np.ndarray:
        """Input: G. Output: y = ln(R_fit(G) / R_quiet) per storm."""
        return np.array([s.log_r_fit(gain) for s in self.stats]) - self.log_r_quiet

    def score(self, rows: np.ndarray, gain: float, y_est: np.ndarray) -> float:
        """Input: storm rows, G, estimated y. Output: event-equal log-density RMSE on those rows."""
        return event_rmse([self.stats[i] for i in rows], gain, self.log_r_quiet[rows] + y_est)


def choose(candidates: list[Candidate], mean: np.ndarray, standard_error: np.ndarray) -> Candidate:
    """Pick the simplest candidate whose mean score is within one SE of the best."""
    best = int(np.argmin(mean))
    allowed = [c for c, m in zip(candidates, mean) if m <= mean[best] + standard_error[best]]
    return min(allowed, key=Candidate.simplicity_key)


def inner_select(storms: StormSet, rows: np.ndarray, gain: float,
                 candidates: list[Candidate]) -> Candidate:
    """Input: training rows only. Output: candidate chosen by leave-one-group-out on those rows."""
    y = storms.targets(gain)
    inner_groups = np.unique(storms.groups[rows])
    scores = np.empty((len(candidates), len(inner_groups)))
    for j, group in enumerate(inner_groups):
        held = rows[storms.groups[rows] == group]
        kept = rows[storms.groups[rows] != group]
        for i, candidate in enumerate(candidates):
            model = fit(candidate, storms.x[kept], y[kept])
            scores[i, j] = storms.score(held, gain, model.predict(storms.x[held]))
    mean = scores.mean(axis=1)
    standard_error = scores.std(axis=1, ddof=1) / math.sqrt(len(inner_groups))
    return choose(candidates, mean, standard_error)


@dataclass(frozen=True)
class OuterResult:
    row: int
    outer_group: int
    candidate: Candidate
    gain: float
    y_est: float
    rmse: float


def outer_scores(storms: StormSet, base_gain: float, refit_gain: bool,
                 candidates: list[Candidate]) -> list[OuterResult]:
    """Leave one quiet group out; select and fit on the rest; score the held-out storms."""
    results = []
    for group in np.unique(storms.groups):
        test = np.flatnonzero(storms.groups == group)
        train = np.flatnonzero(storms.groups != group)
        gain = fit_gain([storms.stats[i] for i in train]) if refit_gain else base_gain
        chosen = inner_select(storms, train, gain, candidates)
        model = fit(chosen, storms.x[train], storms.targets(gain)[train])
        for row, y_est in zip(test, model.predict(storms.x[test])):
            rmse = math.sqrt(storms.stats[row].mse(gain, storms.log_r_quiet[row] + y_est))
            results.append(OuterResult(int(row), int(group), chosen, gain, float(y_est), rmse))
    return sorted(results, key=lambda r: r.row)


def final_model(storms: StormSet, gain: float, candidates: list[Candidate]) -> FittedModel:
    """Run the same selection on all groups and fit the chosen candidate on all storms."""
    rows = np.arange(len(storms.stats))
    chosen = inner_select(storms, rows, gain, candidates)
    return fit(chosen, storms.x, storms.targets(gain))
