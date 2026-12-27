import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))

from calc_r_features import orbit_local_time_h, sun_right_ascension_rad  # noqa: E402
from phases.phase5.code.calc_storm_score import MinuteStats, quiet_groups  # noqa: E402
from calc_r_selection import Candidate, StormSet, choose, fit, fit_gain, inner_select, outer_scores, candidate_list  # noqa: E402

EQUINOX_2024_US = int(datetime(2024, 3, 20, 3, 6, tzinfo=timezone.utc).timestamp() * 1e6)
SOLSTICE_2024_US = int(datetime(2024, 6, 20, 20, 51, tzinfo=timezone.utc).timestamp() * 1e6)


def test_minute_stats_match_direct_error_and_gain():
    rng = np.random.default_rng(1)
    h = rng.normal(300, 100, 50)
    z = 0.2 + 0.0007 * h + rng.normal(0, 0.05, 50)
    stats = MinuteStats.from_minutes(z, h)
    assert np.isclose(stats.mse(0.0007, 0.1), np.mean((z - 0.1 - 0.0007 * h) ** 2))
    slope = np.polyfit(h, z, 1)[0]
    assert np.isclose(fit_gain([stats]), slope)


def test_one_feature_line_is_recovered():
    x = np.linspace(-1, 1, 12).reshape(-1, 1)
    y = 0.3 - 0.5 * x[:, 0]
    model = fit(Candidate("M2", (0,)), x, y)
    assert np.allclose(model.predict(np.array([[2.0]])), 0.3 - 1.0)


def test_choose_takes_simplest_within_one_standard_error():
    candidates = [Candidate("M0", order=0), Candidate("M1", order=1),
                  Candidate("M3", (0, 1), 1.0, order=2)]
    mean = np.array([0.20, 0.18, 0.17])
    standard_error = np.array([0.01, 0.01, 0.02])
    assert choose(candidates, mean, standard_error).model == "M1"


def test_quiet_groups_put_shared_periods_together():
    groups = quiet_groups([(5, 9), (1, 4), (5, 9), (10, 12)])
    assert groups[0] == groups[2] and len(set(groups)) == 3


def test_held_out_group_does_not_change_its_own_selection():
    rng = np.random.default_rng(2)
    rows = 12
    x = rng.normal(size=(rows, 2))
    groups = np.repeat(np.arange(6), 2)
    stats = [MinuteStats.from_minutes(rng.normal(0.1 * x[i, 0], 0.05, 30), rng.normal(0, 50, 30))
             for i in range(rows)]
    storms = StormSet(x, np.zeros(rows), stats, groups)
    candidates = candidate_list(2)
    train = np.flatnonzero(groups != 0)
    chosen = inner_select(storms, train, 0.0, candidates)
    moved = [MinuteStats.from_minutes(rng.normal(5, 1, 30), rng.normal(0, 50, 30))
             if groups[i] == 0 else stats[i] for i in range(rows)]
    assert inner_select(StormSet(x, np.zeros(rows), moved, groups), train, 0.0, candidates) == chosen
    assert len(outer_scores(storms, 0.0, False, candidates)) == rows


def test_sun_right_ascension_at_equinox_and_solstice():
    times = np.array([EQUINOX_2024_US, SOLSTICE_2024_US])
    degrees = np.degrees(sun_right_ascension_rad(times)) % 360
    assert abs((degrees[0] + 180) % 360 - 180) < 0.2
    assert abs(degrees[1] - 90) < 0.2


def test_node_local_time_is_noon_when_node_faces_the_sun():
    raan = sun_right_ascension_rad(np.array([EQUINOX_2024_US]))
    assert np.isclose(orbit_local_time_h(np.array([EQUINOX_2024_US]), raan)[0], 12.0)
