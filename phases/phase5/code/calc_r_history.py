"""Features from the R history before a cutoff, and a Kalman filter that tracks ln R over time."""

import math

import numpy as np

DAY = 1440  # minutes
BLOCK_MINUTES = 281  # R_near2: 3 orbits of 93.7 min
H_QUIET_NT = 100.0
MIN_COVERAGE = 0.8
ORBIT_STEP = 94  # one independent orbit
MEAN_DAYS = (1, 3, 7, 27)
FEATURES = ("log_r_near2", "near2_age_days", "quiet_mean_1d", "quiet_mean_3d", "quiet_mean_7d",
            "quiet_mean_27d", "quiet_trend_1d_per_day", "f107_1d_sfu", "d_log_f107_27d",
            "sme_mean_1d_nt", "sme_max_1d_nt", "kalman_minus_near2")


def mean_of(values: np.ndarray, start: int, stop: int, minimum: float = 1) -> float:
    """Mean of the finite values in [start, stop); NaN if fewer than `minimum`."""
    part = values[max(start, 0):max(stop, 0)]
    part = part[np.isfinite(part)]
    return float(part.mean()) if len(part) >= minimum else math.nan


class History:
    """Minute arrays on the full clock. Minute index `cut` means: use only minutes before it."""

    def __init__(self, pairs, rho_l2, rho_quiet, h_nt, log_r_orbit, quiet_orbit, f107, sme, gain):
        usable = np.isfinite(rho_l2) & np.isfinite(rho_quiet) & np.isfinite(h_nt) & (pairs > 0)
        self.w = np.where(usable, pairs, 0).astype(float)
        self.l2, self.quiet, self.h = (np.where(usable, v, 0.0) for v in (rho_l2, rho_quiet, h_nt))
        self.log_r = log_r_orbit
        self.quiet_r = np.where(quiet_orbit, log_r_orbit, np.nan)
        self.f107, self.sme, self.gain, self.n = f107, sme, gain, len(h_nt)
        loud = np.r_[0, np.cumsum(~(np.abs(np.nan_to_num(h_nt, nan=np.inf)) <= H_QUIET_NT))]
        good = np.r_[0, np.cumsum(usable)]
        ends = np.arange(BLOCK_MINUTES, self.n + 1)
        block = (loud[ends] == loud[ends - BLOCK_MINUTES]) \
            & (good[ends] - good[ends - BLOCK_MINUTES] >= MIN_COVERAGE * BLOCK_MINUTES)
        last = np.full(self.n + 1, -1)
        last[ends[block]] = ends[block]
        self.last_block_end = np.maximum.accumulate(last)  # latest quiet block ending at or before each minute

    def near2(self, cut: int) -> tuple[float, float]:
        """Output: ln R_near2 of the latest quiet block before `cut`, and its age in days; NaN if none."""
        end = int(self.last_block_end[cut])
        if end < 0:
            return math.nan, math.nan
        s = slice(end - BLOCK_MINUTES, end)
        w = self.w[s]
        log_r = math.log(w @ self.l2[s] / (w @ self.quiet[s])) - self.gain * (w @ self.h[s]) / w.sum()
        return log_r, (cut - end) / DAY

    def target(self, start: int, stop: int) -> float:
        """Output: mean orbit ln R in [start, stop); NaN if under 80% of the minutes have one."""
        return mean_of(self.log_r, start, stop, MIN_COVERAGE * (stop - start))

    def features(self, cut: int, kalman_level: float) -> np.ndarray:
        log_r_near2, age = self.near2(cut)
        means = [mean_of(self.quiet_r, cut - k * DAY, cut, ORBIT_STEP) for k in MEAN_DAYS]
        day_r = self.quiet_r[max(cut - DAY, 0):cut]
        minute = np.flatnonzero(np.isfinite(day_r))
        trend = np.polyfit(minute, day_r[minute], 1)[0] * DAY if len(minute) >= 6 * 60 else 0.0
        f107 = mean_of(self.f107, cut - DAY, cut)
        f107_old = mean_of(self.f107, cut - 28 * DAY, cut - 27 * DAY)
        sme_day = self.sme[max(cut - DAY, 0):cut]
        sme_max = float(np.nanmax(sme_day)) if np.isfinite(sme_day).any() else math.nan
        return np.array([log_r_near2, age, *means, trend, f107, math.log(f107 / f107_old),
                         mean_of(self.sme, cut - DAY, cut), sme_max, kalman_level - log_r_near2])


def kalman_levels(obs_minute: np.ndarray, obs_log_r: np.ndarray, q_per_day: float, r_var: float,
                  query_minute: np.ndarray) -> np.ndarray:
    """Local-level Kalman filter: ln R does a random walk with variance q per day, each observation
    has noise variance r. Output: the filtered level using only observations before each query."""
    level = np.empty(len(obs_minute))
    x, p, last = obs_log_r[0], r_var, obs_minute[0]
    for i, (t, z) in enumerate(zip(obs_minute, obs_log_r)):
        p += q_per_day * (t - last) / DAY
        k = p / (p + r_var)
        x, p, last = x + k * (z - x), p * (1 - k), t
        level[i] = x
    position = np.searchsorted(obs_minute, query_minute, side="left") - 1  # strictly before the query
    return np.where(position >= 0, level[np.clip(position, 0, None)], np.nan)
