import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "trial14/code"))
sys.path.insert(0, str(ROOT / "trial17/code"))

from calc_paired_selection import choose_paired  # noqa: E402
from calc_r_selection import Candidate  # noqa: E402

CANDIDATES = [Candidate("M0", order=0), Candidate("M2", (0,), order=1)]


def test_steady_small_gain_beats_m0_when_groups_differ_a_lot():
    group_level = np.array([0.01, 0.20, 0.05, 0.40, 0.02, 0.30])
    errors = np.vstack([group_level + 0.010, group_level])
    assert choose_paired(CANDIDATES, errors).model == "M2"


def test_noisy_gain_falls_back_to_m0():
    errors = np.array([[0.10, 0.10, 0.10, 0.10], [0.02, 0.18, 0.03, 0.17]])
    assert choose_paired(CANDIDATES, errors).model == "M0"
