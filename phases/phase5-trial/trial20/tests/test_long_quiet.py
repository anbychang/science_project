import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "phases/phase5-trial/trial20/code"))

from calc_long_quiet import R_QUIET, Span, choose  # noqa: E402
from phases.phase5.code.calc_r_near import long_quiet_log_r  # noqa: E402

MINUTES = 400
U = np.linspace(0, 2 * math.pi * MINUTES / 94, MINUTES)
PAIRS = np.full(MINUTES, 2, dtype=np.int16)


def test_constant_ratio_gives_its_log_after_h_correction():
    gain, h = 0.001, np.full(MINUTES, 10.0)
    l2 = 1.2 * np.exp(gain * h)
    value, orbits = long_quiet_log_r(U, PAIRS, l2, np.ones(MINUTES), h, gain, 25.0)
    assert math.isclose(value, math.log(1.2), abs_tol=1e-12) and orbits >= 3


def test_active_minutes_remove_their_orbits():
    h = np.zeros(MINUTES)
    h[200] = 300.0
    l2 = np.ones(MINUTES)
    l2[150:260] = 5.0  # only orbits that contain the active minute see this
    all_value, _ = long_quiet_log_r(U, PAIRS, l2, np.ones(MINUTES), h, 0.0, 1000.0)
    quiet_value, _ = long_quiet_log_r(U, PAIRS, l2, np.ones(MINUTES), h, 0.0, 25.0)
    assert quiet_value < all_value


def test_no_quiet_orbit_returns_nan():
    value, orbits = long_quiet_log_r(U, PAIRS, np.ones(MINUTES), np.ones(MINUTES),
                                     np.full(MINUTES, 500.0), 0.0, 25.0)
    assert math.isnan(value) and orbits == 0


def test_choose_keeps_r_quiet_unless_span_wins_steadily():
    noisy = np.array([[0.04] * 4, [0.01, 0.07, 0.02, 0.06]])
    steady = np.array([[0.05, 0.30, 0.08, 0.20], [0.04, 0.28, 0.07, 0.18]])
    candidates = [R_QUIET, Span(2.0, 50.0)]
    assert choose(candidates, noisy) == R_QUIET
    assert choose(candidates, steady) == Span(2.0, 50.0)
