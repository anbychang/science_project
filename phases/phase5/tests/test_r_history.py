import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from phases.phase5.code.calc_r_history import BLOCK_MINUTES, History, kalman_levels  # noqa: E402


def make_history(n=2000, loud_from=None):
    pairs = np.full(n, 2, dtype=np.int16)
    rho_l2 = np.full(n, 2.0)
    rho_quiet = np.ones(n)
    h = np.zeros(n)
    if loud_from is not None:
        h[loud_from:] = 500.0
    log_r = np.full(n, np.log(2.0))
    return History(pairs, rho_l2, rho_quiet, h, log_r, h <= 100, np.full(n, 150.0), np.full(n, 300.0), 0.0)


def test_near2_finds_the_latest_quiet_block_before_the_cutoff():
    history = make_history(loud_from=1000)
    log_r, age = history.near2(1500)
    assert np.isclose(log_r, np.log(2.0))
    assert np.isclose(age, 500 / 1440)
    assert np.isnan(make_history(loud_from=0).near2(BLOCK_MINUTES + 10)[0])


def test_target_is_the_mean_orbit_r_in_the_window():
    assert np.isclose(make_history().target(100, 600), np.log(2.0))


def test_kalman_uses_only_observations_before_the_query():
    obs_minute = np.array([0, 100, 200])
    level = kalman_levels(obs_minute, np.array([0.0, 0.0, 1.0]), 0.01, 0.01, np.array([150, 250]))
    assert np.isclose(level[0], 0.0) and level[1] > 0.0
    assert np.isnan(kalman_levels(obs_minute, np.zeros(3), 0.01, 0.01, np.array([0]))[0])


def test_features_ignore_everything_from_the_cutoff_on():
    rng = np.random.default_rng(0)
    n, cut = 50_000, 45_000
    args = [np.full(n, 2, dtype=np.int16), rng.uniform(1, 3, n), np.ones(n), rng.uniform(-50, 150, n),
            rng.normal(size=n), rng.uniform(size=n) < 0.6, rng.uniform(100, 200, n), rng.uniform(0, 900, n)]
    changed = [a.copy() for a in args]
    for a in changed:
        a[cut:] = ~a[cut:] if a.dtype == bool else (3 - a[cut:] if a.dtype == np.int16 else a[cut:][::-1] * 1.7)

    def features(arrays):
        history = History(*arrays, 0.001)
        obs = np.flatnonzero(np.isfinite(history.quiet_r))
        level = kalman_levels(obs, history.log_r[obs], 0.002, 0.003, np.array([cut]))[0]
        return history.features(cut, level)

    assert np.array_equal(features(args), features(changed), equal_nan=True)
