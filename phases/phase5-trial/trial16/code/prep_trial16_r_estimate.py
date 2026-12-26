"""Build Phase 5 Trial 16: Trial 14 with G refit on the 19 training groups of each outer fold."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "trial14/code"))

from calc_r_features import BASE_FEATURES  # noqa: E402
from prep_r_estimate import TrialSpec, build  # noqa: E402

TRIAL16 = TrialSpec("phase5_trial16_r_estimate_fold_gain",
                    Path("phases/phase5-trial/trial16/data/sqlite/swarm_a_phase5_trial16_r_estimate.sqlite"),
                    BASE_FEATURES, refit_gain=True)


if __name__ == "__main__":
    for name, value in build(TRIAL16).items():
        print(f"{name}: {value}")
