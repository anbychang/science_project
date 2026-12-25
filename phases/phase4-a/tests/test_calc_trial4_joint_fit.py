"""Check Trial4's bounded offset and tau-grid updates."""

import math
import sys
from pathlib import Path

import numpy as np


CODE_DIRECTORY = Path(__file__).resolve().parents[1] / "code"
sys.path.insert(0, str(CODE_DIRECTORY))

from calc_trial4_joint_fit import (
    EventFitData,
    FitState,
    select_tau_indices,
    shared_tau_at_fixed_r,
    tau_grid_hours,
    update_offsets,
)


def test_model_a_picks_the_shared_tau_with_lowest_loss() -> None:
    """Input: two storms whose anomaly matches tau index 3 at R = 1. Output: index 3 and G = 1."""
    response_grid = np.zeros((len(tau_grid_hours()), 3))
    response_grid[:] = [1.0, 1.0, 1.0]
    response_grid[3] = [0.0, 1.0, 2.0]
    events = [EventFitData(storm_id=name, log_density_anomaly=np.array([0.0, 1.0, 2.0]),
                           r_rq=1.0, h_tau_grid_nt=response_grid) for name in "AB"]
    state = shared_tau_at_fixed_r(events)
    assert set(state.tau_index_by_event) == {3}
    assert math.isclose(state.gain_per_nt, 1.0)


def test_offset_update_keeps_r_below_two() -> None:
    """Input: event requiring R=3. Output: fitted R remains below the hard bound."""
    event = EventFitData(
        storm_id="S",
        log_density_anomaly=np.full(2, math.log(3)),
        r_rq=1.0,
        h_tau_grid_nt=np.zeros((len(tau_grid_hours()), 2)),
    )
    state = FitState(np.zeros(1), np.zeros(1, dtype=np.int16), 1.0)
    assert math.exp(update_offsets([event], state).log_r_by_event[0]) < 2


def test_tau_update_selects_lower_loss_grid_value() -> None:
    """Input: response matching tau index 1. Output: selected tau index is 1."""
    response_grid = np.zeros((len(tau_grid_hours()), 2))
    response_grid[1] = [0.0, 1.0]
    event = EventFitData(
        storm_id="S",
        log_density_anomaly=np.array([0.0, 1.0]),
        r_rq=1.0,
        h_tau_grid_nt=response_grid,
    )
    state = FitState(np.zeros(1), np.zeros(1, dtype=np.int16), 1.0)
    assert select_tau_indices([event], state).tau_index_by_event[0] == 1
