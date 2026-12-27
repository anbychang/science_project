import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "phases/phase5-trial/trial23/code"))

from calc_near2 import BLOCK_MINUTES, R_QUIET, Lookback, nearest_block_log_r  # noqa: E402


def block_inputs(n):
    return np.ones(n, dtype=int), np.full(n, 2e-12), np.full(n, 1e-12), np.zeros(n)


def test_block_at_the_cutoff_gives_the_ratio_minus_gain_times_h():
    pairs, l2, quiet, h = block_inputs(400)
    h[:] = 10.0
    log_r, before = nearest_block_log_r(pairs, l2, quiet, h, gain=0.001)
    assert before == 0 and math.isclose(log_r, math.log(2.0) - 0.01)


def test_loud_minutes_push_the_block_back_and_too_few_minutes_find_none():
    pairs, l2, quiet, h = block_inputs(400)
    h[-30:] = 150.0
    assert nearest_block_log_r(pairs, l2, quiet, h, 0.0)[1] == 30
    h[:] = 150.0
    assert math.isnan(nearest_block_log_r(pairs, l2, quiet, h, 0.0)[0])
    pairs, l2, quiet, h = block_inputs(BLOCK_MINUTES)
    l2[: int(0.3 * BLOCK_MINUTES)] = np.nan
    assert math.isnan(nearest_block_log_r(pairs, l2, quiet, h, 0.0)[0])


def test_r_quiet_is_the_simplest_candidate():
    assert min([Lookback(7.0), Lookback(2.0), R_QUIET], key=Lookback.simplicity_key) == R_QUIET
