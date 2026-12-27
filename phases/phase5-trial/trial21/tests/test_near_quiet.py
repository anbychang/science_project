import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TRIALS = ROOT / "phases/phase5-trial"
for folder in (ROOT, TRIALS / "trial20/code", TRIALS / "trial14/code", TRIALS / "trial21/code"):
    sys.path.insert(0, str(folder))

from calc_long_quiet import R_QUIET  # noqa: E402
from prep_trial21_near_quiet import candidate_list  # noqa: E402
from phases.phase5.code.calc_storm_score import CUTOFF_US, SCORE_MARGIN_US  # noqa: E402


def test_candidates_start_with_r_quiet():
    candidates = candidate_list()
    assert candidates[0] == R_QUIET and len(candidates) == 13


def test_scored_orbits_hold_no_l2_from_before_the_cutoff():
    one_orbit_us = 94 * 60_000_000
    assert SCORE_MARGIN_US > one_orbit_us and CUTOFF_US == 24 * 3600 * 1_000_000
