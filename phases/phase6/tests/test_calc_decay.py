import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from phases.phase6.code.calc_decay import (MINUTE_S, MU_M3_S2, blocks,  # noqa: E402
                                           complete_orbits, cumulative_kernel, decay_diff,
                                           fit_beff, orbit_scores)


def test_blocks_restart_after_a_missing_minute():
    assert blocks(np.array([5, 6, 7, 9, 10, 20])).tolist() == [0, 0, 0, 1, 1, 2]


def test_kernel_is_the_trapezoid_and_restarts_in_each_block():
    rho, a = np.full(5, 2e-12), np.full(5, 6.8e6)
    k = cumulative_kernel(rho, a, np.array([0, 0, 0, 1, 1]))
    step = 2e-12 * math.sqrt(MU_M3_S2 * 6.8e6) * MINUTE_S
    assert np.allclose(k, [0, step, 2 * step, 0, step])


def test_fit_beff_recovers_the_true_value():
    kernel = np.linspace(0, 1e6, 50)
    assert math.isclose(fit_beff(kernel, -0.009 * kernel), 0.009)


def test_complete_orbits_need_two_crossings_and_no_gap():
    minute = np.arange(300)
    u = (minute * 2 * math.pi / 100 + 0.01) % (2 * math.pi)  # crossings at minutes 100 and 200
    a = 7e6 - minute.astype(float)
    orbits = complete_orbits(minute, u, a)
    assert [(s, e) for s, e, _ in orbits] == [(100, 199)]
    assert math.isclose(orbits[0][2], np.mean(a[100:200]), rel_tol=1e-9)
    assert complete_orbits(np.delete(minute, 150), np.delete(u, 150), np.delete(a, 150)) == []


def test_orbit_scores_use_model_values_at_both_orbit_ends():
    orbits = [(0, 99, 7000.0), (100, 199, 6990.0), (200, 299, 6985.0)]
    minute = np.arange(300)
    model = {"m0": -0.1 * minute}
    rows = orbit_scores(orbits, minute, np.zeros(300, int), model)
    assert [(r[0], r[1], r[3], round(r[4]["m0"], 6)) for r in rows] == [(99, 199, -10.0, -10.0), (199, 299, -5.0, -10.0)]
    split = np.r_[np.zeros(150, int), np.ones(150, int)]
    assert [r[1] for r in orbit_scores(orbits, minute, split, model)] == [299]


def test_decay_diff_compares_mean_absolute_total_errors():
    diff, low, high = decay_diff([-40.0, 60.0, 100.0], [20.0, -30.0, 50.0])
    assert math.isclose(diff, 0.5)
    assert low <= diff <= high
    assert decay_diff([10.0, -10.0], [10.0, 10.0])[0] == 0
