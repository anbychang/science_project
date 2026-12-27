import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
TRIALS = ROOT / "phases/phase5-trial"
for folder in (ROOT, TRIALS / "trial17/code", TRIALS / "trial20/code", TRIALS / "trial21/code",
               TRIALS / "trial14/code", TRIALS / "trial22/code"):
    sys.path.insert(0, str(folder))

from calc_r_selection import Candidate, fit  # noqa: E402
from prep_trial22_ridge_near import FEATURES, ridge_candidates  # noqa: E402


def test_candidates_include_four_feature_ridge():
    candidates = ridge_candidates()
    every = [c for c in candidates if c.features == tuple(range(len(FEATURES)))]
    assert len(candidates) == 27 and len(every) == 3


def test_m2_on_near_difference_learns_its_weight():
    d_near = np.array([0.2, -0.1, 0.3, 0.0, -0.2, 0.1])
    x = np.column_stack([d_near, np.ones(6), np.arange(6.0), np.zeros(6)])
    model = fit(Candidate("M2", (0,)), x, 0.7 * d_near)
    assert np.isclose(model.coef[0], 0.7)
