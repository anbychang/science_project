"""Read the full Phase 1 minute clock as arrays."""

import numpy as np

from phases.phase4.code.prep_storm_fit import START_US, STOP_US
from phases.phase5.code.load_r_estimate_inputs import MINUTE_US


def read_minutes(db) -> dict[str, np.ndarray]:
    """Input: connection with Phase 1 attached as p1. Output: time, unwrapped orbit angle, pair count
    (0 where the angle is unknown), L2 kg/m^3 and F10.7 sfu on every minute."""
    rows = np.array(db.execute("SELECT minute_time_us,u_rad,paired_sample_count,rho_l2_kg_m3,f107_sfu"
                               " FROM p1.swarm_a_minute_features WHERE minute_time_us >= ? AND minute_time_us < ? ORDER BY minute_time_us",
                               (START_US, STOP_US)).fetchall(), float)
    time_us = rows[:, 0].astype(np.int64)
    if len(time_us) != (STOP_US - START_US) // MINUTE_US:
        raise ValueError("Phase 1 minute clock is not complete.")
    known = np.isfinite(rows[:, 1])
    pairs = np.where(known, np.nan_to_num(rows[:, 2]), 0).astype(np.int16)
    u = np.interp(time_us, time_us[known], np.unwrap(rows[known, 1]))
    return {"time_us": time_us, "u": u, "pairs": pairs, "rho_l2": rows[:, 3], "f107": rows[:, 4]}
