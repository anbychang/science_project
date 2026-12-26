import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "trial18/code"))

from calc_blend import Blend, Storm, candidate_list, choose  # noqa: E402

STORM = Storm(np.array([0.1, 0.5]), np.array([0.0, 500.0]), np.array([0.0, 0.2]), 0.05, 0)


def test_weight_one_is_our_model_and_zero_is_msis():
    gain = 0.001
    assert np.allclose(STORM.predict(Blend(1.0), gain), 0.05 + gain * STORM.h_nt)
    assert np.allclose(STORM.predict(Blend(0.0), gain), STORM.log_msis_ratio)


def test_h_dependent_weight_moves_with_h():
    w = Blend(0.5, 0.002).weight(np.array([0.0, 1000.0]))
    assert w[0] == 0.5 and w[1] > 0.85


def test_candidates_start_with_constant_weights():
    candidates = candidate_list()
    assert len(candidates) == 23 and min(candidates, key=Blend.simplicity_key) == Blend(1.0)


def test_choose_keeps_our_model_when_blend_gain_is_noise():
    candidates = [Blend(1.0), Blend(0.6)]
    errors = np.array([[0.04, 0.04, 0.04, 0.04], [0.01, 0.07, 0.02, 0.06]])
    assert choose(candidates, errors) == Blend(1.0)


def test_choose_takes_blend_when_it_wins_in_every_group():
    candidates = [Blend(1.0), Blend(0.6)]
    errors = np.array([[0.05, 0.30, 0.08, 0.20], [0.04, 0.28, 0.07, 0.18]])
    assert choose(candidates, errors) == Blend(0.6)
