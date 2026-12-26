import sys
from pathlib import Path

import numpy as np

TRIALS = Path(__file__).resolve().parents[2]
for folder in ("trial14/code", "trial17/code", "trial19/code"):
    sys.path.insert(0, str(TRIALS / folder))

from calc_r_selection import Candidate, fit  # noqa: E402
from prep_trial19_ridge import ridge_candidates  # noqa: E402


def test_candidates_add_three_feature_ridge():
    candidates = ridge_candidates()
    triples = [c for c in candidates if c.features == (0, 1, 2)]
    assert len(candidates) == 17 and [c.alpha for c in triples] == [0.1, 1.0, 10.0]


def test_three_feature_ridge_shrinks_toward_mean():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(30, 3))
    y = x @ np.array([0.3, -0.2, 0.1])
    weak = fit(Candidate("M3", (0, 1, 2), 0.1), x, y).coef
    strong = fit(Candidate("M3", (0, 1, 2), 100.0), x, y).coef
    assert np.linalg.norm(strong) < np.linalg.norm(weak)
