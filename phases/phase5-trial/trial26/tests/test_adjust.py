import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "phases/phase5-trial/trial26/code"))

from calc_adjust import NONE, Adjust, adjust_list, choose, fit  # noqa: E402


def test_no_adjustment_returns_zero_correction():
    d, age = np.array([0.1, -0.2]), np.array([0.0, 3.0])
    assert np.all(fit(NONE, d, age, {}, np.ones(2))(d, age, {}) == 0)


def test_unpenalized_fit_recovers_a_large_correction():
    rng = np.random.default_rng(1)
    d, age = rng.normal(size=30), rng.uniform(0, 10, 30)
    y = -1.5 * d * (1 - np.exp(-age))
    model = fit(Adjust(1.0, "", 0.0), d, age, {}, y)
    assert np.allclose(model(d, age, {}), y)


def test_candidates_and_simplest_choice():
    adjusts = adjust_list()
    assert len(adjusts) == 1 + 9 + 18
    assert choose(adjusts, np.ones((len(adjusts), 4))) == NONE
