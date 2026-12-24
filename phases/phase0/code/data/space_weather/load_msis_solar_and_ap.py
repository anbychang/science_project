"""Load GFZ ap and CelesTrak solar observations for MSIS calculations."""

import csv
import json
import math
from datetime import date, datetime, timedelta
from pathlib import Path


def solar_drivers(sample_day: date, solar_obs: dict) -> dict | None:
    """Input: UTC sample day and solar map. Output: prior-day F10.7 and centered F10.7A."""
    previous_day = sample_day - timedelta(days=1)
    previous_solar = solar_obs.get(previous_day)
    current_solar = solar_obs.get(sample_day)
    if previous_solar is None or current_solar is None:
        return None
    return {
        "f107_day_utc": previous_day.isoformat(),
        "f107_sfu": previous_solar["f107_sfu"],
        "f107a_sfu": current_solar["f107a_sfu"],
    }


def load_gfz_ap(gfz_path: Path) -> dict:
    """Input: GFZ ap JSON. Output: {UTC slot start: definitive ap}."""
    gfz = json.loads(Path(gfz_path).read_text(encoding="utf-8"))
    ap_slots = {}
    for label, value, status in zip(gfz["datetime"], gfz["ap"], gfz["status"], strict=True):
        if status != "def" or value is None or not math.isfinite(float(value)):
            raise ValueError(f"Invalid GFZ ap slot: {label}")
        ap_slots[datetime.fromisoformat(label.replace("Z", "+00:00"))] = float(value)
    return ap_slots


def load_solar_observations(solar_path: Path) -> dict:
    """Input: CelesTrak CSV. Output: {UTC day: same-day OBS or INT F10.7 values}."""
    solar = {}
    with Path(solar_path).open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            if row["F10.7_DATA_TYPE"] not in {"OBS", "INT"}:
                continue
            if not row["F10.7_OBS"] or not row["F10.7_OBS_CENTER81"]:
                continue
            flux = float(row["F10.7_OBS"])
            centered_flux = float(row["F10.7_OBS_CENTER81"])
            if all(math.isfinite(value) and value > 0 for value in (flux, centered_flux)):
                solar[date.fromisoformat(row["DATE"])] = {
                    "f107_sfu": flux,
                    "f107a_sfu": centered_flux,
                    "f107_data_type": row["F10.7_DATA_TYPE"],
                }
    return solar


def msis_weather(ap_slots: dict, solar: dict) -> dict:
    """Input: ap slot map and same-day solar map. Output: MSIS ap and daily solar maps."""
    daily_solar = {day: solar_drivers(day, solar) for day in solar}
    return {"ap_slots": ap_slots, "daily_solar": daily_solar}


def load_msis_weather(gfz_path: Path, solar_path: Path) -> dict:
    """Input: GFZ ap JSON and CelesTrak CSV. Output: UTC ap and daily solar maps."""
    return msis_weather(load_gfz_ap(gfz_path), load_solar_observations(solar_path))
