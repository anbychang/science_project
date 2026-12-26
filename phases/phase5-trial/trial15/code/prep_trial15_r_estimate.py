"""Build Phase 5 Trial 15: Trial 14 plus the seasonal sine change as a seventh feature."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "trial14/code"))

from calc_r_features import BASE_FEATURES, SEASON_SIN_FEATURE  # noqa: E402
from prep_r_estimate import TrialSpec, build  # noqa: E402

TRIAL15 = TrialSpec("phase5_trial15_r_estimate_season_sin",
                    Path("phases/phase5-trial/trial15/data/sqlite/swarm_a_phase5_trial15_r_estimate.sqlite"),
                    BASE_FEATURES + (SEASON_SIN_FEATURE,), refit_gain=False)


if __name__ == "__main__":
    for name, value in build(TRIAL15).items():
        print(f"{name}: {value}")
