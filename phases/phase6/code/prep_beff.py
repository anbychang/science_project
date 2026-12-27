"""Build Phase 6 step 1: fit one B_eff from three years of Phase 1 L2 density and POD a.

Run from the project root with: python -B phases/phase6/code/prep_beff.py
"""

import math
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from phases.phase5.code.save_sqlite import write_sqlite  # noqa: E402
from phases.phase6.code.calc_decay import block_starts, blocks, cumulative_kernel, fit_beff  # noqa: E402
from phases.phase6.code.load_phase6_inputs import MINUTE_US, minute_index, read_phase1, sources  # noqa: E402

METHOD = "phase6_beff"
OUTPUT = Path("phases/phase6/data/sqlite/swarm_a_phase6_beff_2023_2026.sqlite")
L2_SAMPLES = 2  # both 30 s L2 samples of the minute present
SCHEMA = """
CREATE TABLE beff_block (block_index INTEGER PRIMARY KEY NOT NULL, start_time_us INTEGER NOT NULL,
    stop_time_us INTEGER NOT NULL, minute_count INTEGER NOT NULL, observed_delta_a_m REAL NOT NULL,
    predicted_delta_a_m REAL NOT NULL) WITHOUT ROWID;
CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
"""


def build() -> dict[str, str]:
    x = read_phase1(("minute_time_us", "usable", "mean_semi_major_axis_m", "rho_l2_kg_m3", "l2_sample_count"))
    keep = (x[:, 1] == 1) & np.isfinite(x[:, 2]) & np.isfinite(x[:, 3]) & (x[:, 4] == L2_SAMPLES)
    time_us, a, rho = x[keep, 0].astype(np.int64), x[keep, 2], x[keep, 3]
    block = blocks(minute_index(time_us))
    kernel = cumulative_kernel(rho, a, block)
    delta = a - a[block_starts(block)]
    b_eff = fit_beff(kernel, delta)
    point = np.flatnonzero(block[1:] == block[:-1]) + 1  # rows after each block start
    residual = -b_eff * kernel[point] - delta[point]
    first = np.r_[0, np.flatnonzero(np.diff(block)) + 1]
    last = np.r_[first[1:] - 1, len(block) - 1]
    rows = [(int(k), int(time_us[i]), int(time_us[j]), int(j - i + 1), float(delta[j]), float(-b_eff * kernel[j]))
            for k, (i, j) in enumerate(zip(first, last))]
    metadata = {
        "method_version": METHOD,
        "status": "one B_eff for three years; descriptive fit, not a calibrated drag coefficient",
        "model": "da/dt = -B_eff * rho_L2 * sqrt(mu * a); trapezoid per minute; a new block after a missing minute",
        "minute_rule": f"Phase 1 usable = 1, finite POD a and L2, l2_sample_count = {L2_SAMPLES}",
        "b_eff_m2_kg": repr(b_eff),
        "minute_count": str(len(time_us)),
        "point_count": str(len(point)),
        "block_count": str(len(first)),
        "mean_absolute_error_m": repr(float(np.mean(np.abs(residual)))),
        "root_mean_square_error_m": repr(math.sqrt(float(np.mean(residual ** 2)))),
        "mean_error_m": repr(float(np.mean(residual))),
        "minute_us": str(MINUTE_US),
        **sources(),
    }
    write_sqlite(OUTPUT, SCHEMA, {"beff_block": rows, "analysis_metadata": metadata.items()})
    return metadata


if __name__ == "__main__":
    os.chdir(ROOT)
    for name, value in build().items():
        if not name.endswith("sha256"):
            print(f"{name}: {value}")
