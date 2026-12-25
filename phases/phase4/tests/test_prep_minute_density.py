"""Check the minute fit against known response and event parameters."""

import numpy as np
import pytest

from phases.phase4.code.prep_minute_density import (
    TAU_HOURS, WARMUP_MINUTES, build, fit_gain, fit_shared_gain, response_at_tau,
)


def test_shared_fit_recovers_gain_and_two_event_multipliers():
    time = np.arange(WARMUP_MINUTES + 700)
    sme = 200 + 150 * np.sin(time / 35) + 20 * np.cos(time / 4)
    segments = [(0, len(sme))]
    clock = np.r_[time[-600:-400], time[-300:]]
    storm_indices = np.repeat([0, 1], [200, 300])
    multipliers = np.array([0.8, 1.2])
    quiet = np.full(len(clock), 1e-12)
    known_gain = 0.001
    response = response_at_tau(sme, segments, clock, TAU_HOURS)
    observed = quiet * multipliers[storm_indices] * np.exp(known_gain * response)

    gain, offsets, rmse, _, counts = fit_shared_gain(
        response, storm_indices, observed, quiet, len(multipliers),
    )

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


def test_fit_needs_a_warmed_response():
    with pytest.raises(ValueError, match="warmed"):
        fit_shared_gain(np.array([np.nan]), np.array([0]), np.array([1.0]), np.array([1.0]), 1)


def test_output_cannot_replace_its_source(tmp_path):
    phase1, phase3 = tmp_path / "phase1.sqlite", tmp_path / "phase3.sqlite"
    for source in (phase1, phase3):
        with pytest.raises(ValueError, match="replace its source"):
            build(source, phase1, phase3)
