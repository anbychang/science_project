"""Write local space-weather CSV data into SQLite."""

from datetime import datetime, time, timedelta, timezone
from pathlib import Path

from phases.phase0.code.data.database.utc_timestamp import time_to_us
from phases.phase0.code.data.space_weather.load_celestrak_space_weather import load_space_weather, weather_days


def weather_row(weather_state):
    """Input: state with weather values
    Output: one space_weather table row"""
    ap = weather_state["ap_values"]
    return (
        time_to_us(weather_state["time"]), weather_state["f107_sfu"],
        weather_state["f107a_sfu"], weather_state["f107a_last81_sfu"],
        ap[0], ap[1], ap[2], ap[3], ap[4],
        ap[5], ap[6], weather_state["f107_data_type"],
    )


def write_space_weather(connection, weather_file, time_range=None):
    """Input: {SQLite connection, raw weather CSV, optional [start_us, stop_us)}
    Output: number of new 3-hour rows"""
    weather_file = Path(weather_file)
    first_day, last_day = weather_days(weather_file)
    current_time = datetime.combine(first_day, time.min, tzinfo=timezone.utc)
    first_usable_time = current_time + timedelta(hours=57)
    end_time = datetime.combine(last_day, time(21), tzinfo=timezone.utc)
    rows = []

    while current_time <= end_time:
        time_us = time_to_us(current_time)
        if current_time < first_usable_time or (
            time_range is not None and not time_range[0] <= time_us < time_range[1]
        ):
            current_time += timedelta(hours=3)
            continue
        try:
            rows.append(weather_row(load_space_weather({"time": current_time}, weather_file)))
        except (KeyError, ValueError) as error:
            raise ValueError(f"Invalid space-weather drivers at {current_time.isoformat()}.") from error
        current_time += timedelta(hours=3)

    if not rows:
        raise ValueError("No usable space-weather rows were found.")

    connection.executemany(
        """
        INSERT INTO space_weather (
            time_us, f107_sfu, f107a_sfu, f107a_last81_sfu,
            ap_daily, ap_now, ap_3h, ap_6h, ap_9h,
            ap_12_to_33h_avg, ap_36_to_57h_avg, f107_data_type
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    return len(rows)
