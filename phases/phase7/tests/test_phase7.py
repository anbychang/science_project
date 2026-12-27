from datetime import date

import numpy as np

from phases.phase5.code.prep_r_history import ridge_fit
from phases.phase7.code.calc_phase7_segments import segment_days, segments, utc_us
from phases.phase7.code.calc_phase7_storms import ridge_model


def event(start: date, end: date) -> dict:
    return {"window_start_time_us": utc_us(start) + 3_600_000_000, "window_end_time_us": utc_us(end) + 60_000_000}


def test_segments_cover_45_days_before_and_merge_overlaps():
    ranges = segments([event(date(2015, 3, 15), date(2015, 3, 22)), event(date(2015, 4, 1), date(2015, 4, 7)),
                       event(date(2016, 1, 1), date(2016, 1, 6))])
    assert ranges == [(date(2015, 1, 29), date(2015, 4, 9)), (date(2015, 11, 17), date(2016, 1, 8))]
    assert len(segment_days(ranges)) == 70 + 52


def test_ridge_model_matches_phase5():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(200, 5))
    x[rng.random(x.shape) < 0.05] = np.nan
    y = rng.normal(size=200)
    new = rng.normal(size=(7, 5))
    new[0, 2] = np.nan
    assert np.array_equal(ridge_model(x, y, 100.0)(new), ridge_fit(x, y, 100.0)(new))
