"""Write daily CelesTrak F10.7 observations into the Phase 0 driver SQLite."""

from datetime import datetime, time, timezone

from phases.phase0.code.data.database.utc_timestamp import time_to_us
from phases.phase0.code.data.space_weather.load_msis_solar_and_ap import load_solar_observations


def write_solar_daily(connection, solar_file, time_range):
    """Input: SQLite connection, CelesTrak CSV, [start_us, stop_us)
    Output: number of stored OBS or INT days"""
    rows = []
    for day, values in sorted(load_solar_observations(solar_file).items()):
        day_start_us = time_to_us(datetime.combine(day, time.min, tzinfo=timezone.utc))
        if time_range[0] <= day_start_us < time_range[1]:
            rows.append((day_start_us, values["f107_sfu"], values["f107a_sfu"],
                         values["f107_data_type"]))
    if not rows:
        raise ValueError(f"No F10.7 observations in the selected range: {solar_file}")
    connection.executemany("INSERT INTO solar_daily VALUES (?, ?, ?, ?)", rows)
    return len(rows)
