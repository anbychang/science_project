"""Check the minute fit against known response and event parameters."""

import numpy as np

from phases.phase4.code.prep_minute_density import (
    WARMUP_MINUTES, fit_gain, fit_tau_grid, response_at_tau,
)


def test_shared_fit_recovers_tau_gain_and_two_event_multipliers():
    time = np.arange(WARMUP_MINUTES + 700)
    sme = 200 + 150 * np.sin(time / 35) + 20 * np.cos(time / 4)
    segments = [(0, len(sme))]
    clock = np.r_[time[-600:-400], time[-300:]]
    storm_indices = np.repeat([0, 1], [200, 300])
    multipliers = np.array([0.8, 1.2])
    quiet = np.full(len(clock), 1e-12)
    known_tau, known_gain = 2.3, 0.001
    response = response_at_tau(sme, segments, clock, known_tau)
    observed = quiet * multipliers[storm_indices] * np.exp(known_gain * response)

    tau, gain, offsets, rmse, _, counts, _ = fit_tau_grid(
        sme, segments, clock, storm_indices, observed, quiet, len(multipliers),
    )

    assert tau == known_tau
    np.testing.assert_allclose(gain, known_gain)
    np.testing.assert_allclose(np.exp(offsets), multipliers)
    np.testing.assert_array_equal(counts, [200, 300])
    assert rmse < 1e-10


def test_fit_caps_event_multiplier_and_refits_gain():
    gain, offsets = fit_gain(
        np.array([1.0]), np.array([2.0]), np.array([1.0]), np.array([0.5]),
    )

    assert 0 < np.exp(offsets[0]) < 2
    np.testing.assert_allclose(np.exp(offsets), 2)
    np.testing.assert_allclose(gain, (0.5 + 2 - offsets[0]) / 2)
