import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "phases/phase5-trial/trial25/code"))

from calc_weight import WeightRule, choose, fit, least_squares_weight, rule_list  # noqa: E402


def test_least_squares_weight_is_clipped():
    d = np.array([1.0, -1.0, 2.0])
    assert math.isclose(least_squares_weight(d, 0.7 * d), 0.7)
    assert least_squares_weight(d, 3 * d) == 1.0 and least_squares_weight(d, -d) == 0.0


def test_step_rule_learns_two_weights():
    d = np.array([1.0, 2.0, 1.0, 2.0])
    age = np.array([0.1, 0.2, 5.0, 6.0])
    y = np.where(age <= 1.0, 0.9, 0.2) * d
    w = fit(WeightRule("step", threshold_days=1.0), d, age, y)(d, age)
    assert np.allclose(w, [0.9, 0.9, 0.2, 0.2])


def test_fixed_rules_are_simplest():
    rules = rule_list()
    errors = np.ones((len(rules), 4))
    assert choose(rules, errors) == WeightRule("fixed", 1.0)
