import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "phases/phase5-trial/trial24/code"))

from calc_ridge_choice import (FEATURES, Candidate, block_features, candidate_list,  # noqa: E402
                               choose, fit)


def test_block_features_split_three_orbits():
    n = 282
    l2 = np.r_[np.full(94, 1e-12), np.full(94, 2e-12), np.full(94, 4e-12)]
    out = block_features(np.ones(n, int), l2, np.full(n, 1e-12), np.zeros(n), gain=0.001)
    assert math.isclose(out["r_std"], math.log(2.0)) and out["coverage"] == 1.0
    assert math.isclose(out["log_r"], math.log(7 / 3))


def test_m0_predicts_the_midpoint_and_strong_penalty_tends_to_m1():
    x = np.random.default_rng(0).normal(size=(20, len(FEATURES)))
    y = 0.3 + x[:, 0]
    assert np.all(fit(Candidate("M0"), x, y)(x) == 0)
    strong = fit(Candidate("all", 1e9), x, y)(x)
    assert np.allclose(strong, y.mean(), atol=1e-6)


def test_choose_prefers_the_simpler_candidate_inside_one_se():
    candidates = candidate_list()
    errors = np.ones((len(candidates), 5))
    errors[-1] += np.array([-0.01, 0.01, -0.01, 0.01, -0.005])
    assert choose(candidates, errors) == Candidate("M0")
    assert len(candidates) == 22
