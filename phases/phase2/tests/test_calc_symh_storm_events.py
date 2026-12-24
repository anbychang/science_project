"""Check the minute-grid storm selection boundaries."""

import unittest

from phases.phase2.code.calc_symh_storm_events import HOUR_US, MINUTE_US, find_local_minima, merge_minima


def minimum(hour: int, value: int) -> dict:
    """Input: relative hour and SYM-H. Output: synthetic raw minimum."""
    return {
        "minimum_time_us": hour * HOUR_US,
        "symh_min_nt": value,
        "symh_version": 10,
        "symh_source_file_name": "source.csv",
    }


class StormEventTest(unittest.TestCase):
    """Input: synthetic minute values. Output: candidate and event contracts."""

    def test_equal_plateau_uses_first_minute(self):
        """Input: two-minute minimum plateau. Output: earliest minimum only."""
        values = [-80, -130, -130, -80]
        rows = ((index * MINUTE_US, value, 10, "source.csv") for index, value in enumerate(values))
        minima = find_local_minima(rows)
        self.assertEqual([(row["minimum_time_us"], row["symh_min_nt"]) for row in minima],
                         [(MINUTE_US, -130)])

    def test_missing_neighbor_cannot_create_minimum(self):
        """Input: gap beside deep value. Output: no inferred local minimum."""
        rows = [(0, -80, 10, "source.csv"), (2 * MINUTE_US, -130, 10, "source.csv"),
                (3 * MINUTE_US, -80, 10, "source.csv")]
        self.assertEqual(find_local_minima(rows), [])

    def test_nearby_then_overlapping_windows_form_one_compound_event(self):
        """Input: 70 h, 100 h, and distant gaps. Output: two events."""
        minima, events = merge_minima([
            minimum(0, -110), minimum(70, -130), minimum(170, -160), minimum(400, -120)
        ])
        self.assertEqual([event["n_minima"] for event in events], [3, 1])
        self.assertEqual([row["merge_reason"] for row in minima],
                         ["within_72h", "overlap_window", "representative", "representative"])
        self.assertEqual(events[0]["window_end_time_us"], 266 * HOUR_US)

    def test_touching_half_open_windows_do_not_merge(self):
        """Input: minima exactly 144 h apart. Output: two independent events."""
        _, events = merge_minima([minimum(0, -130), minimum(144, -140)])
        self.assertEqual(len(events), 2)
