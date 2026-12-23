"""Historical-only OLS helper for frozen downstream studies; no writer entry point."""

from math import sqrt


MICROSECONDS_PER_SECOND = 1_000_000


SECONDS_PER_DAY = 86_400


def ordinary_least_squares(points):
    """Input: [(time_us, semi_major_axis_m), ...].
    Output: {rate_m_day, rate_1sigma_m_day, residual_std_m}."""
    if len(points) < 3:
        raise ValueError("An OLS fit needs at least three orbit means.")
    reference_time_us = points[0][0]
    times_s = [
        (time_us - reference_time_us) / MICROSECONDS_PER_SECOND
        for time_us, _ in points
    ]
    values_m = [value_m for _, value_m in points]
    mean_time_s = sum(times_s) / len(times_s)
    mean_value_m = sum(values_m) / len(values_m)
    time_sum_s2 = sum(
        (time_s - mean_time_s) ** 2 for time_s in times_s
    )
    if time_sum_s2 == 0.0:
        raise ValueError("OLS fit has no time span.")
    slope_m_s = sum(
        (time_s - mean_time_s) * (value_m - mean_value_m)
        for time_s, value_m in zip(times_s, values_m)
    ) / time_sum_s2
    intercept_m = mean_value_m - slope_m_s * mean_time_s
    residual_sum_m2 = sum(
        (value_m - (intercept_m + slope_m_s * time_s)) ** 2
        for time_s, value_m in zip(times_s, values_m)
    )
    residual_variance_m2 = residual_sum_m2 / (len(points) - 2)
    return {
        "rate_m_day": slope_m_s * SECONDS_PER_DAY,
        "rate_1sigma_m_day": sqrt(
            residual_variance_m2 / time_sum_s2
        ) * SECONDS_PER_DAY,
        "residual_std_m": sqrt(residual_variance_m2),
    }
