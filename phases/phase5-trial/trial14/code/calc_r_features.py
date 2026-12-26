"""Compute the fixed per-storm features and the quiet-period groups."""

import math

import numpy as np

BASE_FEATURES = ("d_log_f107a", "d_semi_major_axis_km", "d_cos_local_time", "d_cos_season",
                 "symh_min_nt", "log_r_quiet")
SEASON_SIN_FEATURE = "d_sin_season"
MIN_VALID_FRACTION = 0.90
UNIX_EPOCH_JULIAN_DAY = 2440587.5
J2000_JULIAN_DAY = 2451545.0


def sun_right_ascension_rad(time_us: np.ndarray) -> np.ndarray:
    """Input: UTC us. Output: apparent Sun right ascension rad (low-precision almanac formula)."""
    days = time_us / 86_400e6 + UNIX_EPOCH_JULIAN_DAY - J2000_JULIAN_DAY
    mean_longitude = np.radians(280.460 + 0.9856474 * days)
    anomaly = np.radians(357.528 + 0.9856003 * days)
    ecliptic_longitude = (mean_longitude + np.radians(1.915) * np.sin(anomaly)
                          + np.radians(0.020) * np.sin(2 * anomaly))
    obliquity = np.radians(23.439 - 0.0000004 * days)
    return np.arctan2(np.cos(obliquity) * np.sin(ecliptic_longitude), np.cos(ecliptic_longitude))


def orbit_local_time_h(time_us: np.ndarray, raan_rad: np.ndarray) -> np.ndarray:
    """Input: UTC us, RAAN rad. Output: local time of the ascending node, hours in [0, 24)."""
    return np.mod(12.0 + np.degrees(raan_rad - sun_right_ascension_rad(time_us)) / 15.0, 24.0)


def season_angle_rad(time_us: np.ndarray) -> np.ndarray:
    """Input: UTC us. Output: 2*pi * (days since 1 January of that year) / 365.25."""
    moments = time_us.astype("datetime64[us]")
    year_start = moments.astype("datetime64[Y]").astype("datetime64[us]")
    days = (moments - year_start) / np.timedelta64(1, "D")
    return 2 * math.pi * days / 365.25


def valid_mean(values: np.ndarray, label: str) -> float:
    """Input: minute values with NaN gaps. Output: mean; stop below 90% valid minutes."""
    valid = np.isfinite(values)
    if valid.mean() < MIN_VALID_FRACTION:
        raise ValueError(f"{label}: only {valid.mean():.1%} of minutes have values.")
    return float(values[valid].mean())


def period_means(weather: dict[str, np.ndarray], label: str) -> dict[str, float]:
    """Input: one period of Phase 1 weather. Output: means used by the change features."""
    time_us = weather["minute_time_us"]
    local_time = orbit_local_time_h(time_us, weather["mean_raan_rad"])
    season = season_angle_rad(time_us)
    return {
        "f107a": valid_mean(weather["f107a_last81_sfu"], f"{label} F10.7a"),
        "semi_major_axis_km": valid_mean(weather["mean_semi_major_axis_m"], f"{label} axis") / 1000,
        "cos_local_time": valid_mean(np.cos(2 * math.pi * local_time / 24), f"{label} local time"),
        "cos_season": float(np.cos(season).mean()),
        "sin_season": float(np.sin(season).mean()),
    }


def storm_features(storm, names: tuple[str, ...]) -> np.ndarray:
    """Input: StormInput and feature names. Output: feature row in the same order."""
    window = period_means(storm.window_weather, f"{storm.storm_id} window")
    quiet = period_means(storm.quiet_weather, f"{storm.storm_id} quiet")
    valid_mean(storm.window_weather["sym_h_nt"], f"{storm.storm_id} SYM-H")
    values = {
        "d_log_f107a": math.log(window["f107a"] / quiet["f107a"]),
        "d_semi_major_axis_km": window["semi_major_axis_km"] - quiet["semi_major_axis_km"],
        "d_cos_local_time": window["cos_local_time"] - quiet["cos_local_time"],
        "d_cos_season": window["cos_season"] - quiet["cos_season"],
        SEASON_SIN_FEATURE: window["sin_season"] - quiet["sin_season"],
        "symh_min_nt": float(np.nanmin(storm.window_weather["sym_h_nt"])),
        "log_r_quiet": math.log(storm.r_quiet),
    }
    return np.array([values[name] for name in names], dtype=float)


def quiet_groups(quiet_periods: list[tuple[int, int]]) -> np.ndarray:
    """Input: quiet period [start, end) per storm. Output: group index; same period, same group."""
    order = {period: index for index, period in enumerate(sorted(set(quiet_periods)))}
    return np.array([order[period] for period in quiet_periods], dtype=int)
