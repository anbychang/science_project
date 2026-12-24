"""Check the Phase 0 model-driver SQLite and its source writers."""

import json
import sqlite3
from contextlib import closing
from datetime import date, datetime, timezone

import pytest

from phases.phase0.code.data.database.prep_driver_database import DRIVER_HISTORY_US, write_driver_database
from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase0.code.data.space_weather.load_msis_solar_and_ap import load_msis_weather

DAY = date(2024, 1, 3)
DAY_START_US = int(datetime(2024, 1, 3, tzinfo=timezone.utc).timestamp()) * 1_000_000
DAY_US = 86_400_000_000


def write_sources(folder):
    """Input: temp folder. Output: SME manifest, GFZ JSON and CelesTrak CSV paths."""
    day_start_s = DAY_START_US // 1_000_000
    lines = ["tval,SME,SMEnum"]
    for minute in range(1440):
        value, stations = ("999999.0", 0) if minute == 5 else (f"{100 + minute}.0", 90)
        lines.append(f"{day_start_s + minute * 60},{value},{stations}")
    sme_path = folder / "SME_20240103.csv"
    sme_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    manifest = folder / "manifest_sme.json"
    manifest.write_text(json.dumps({"files": [
        {"file_name": sme_path.name, "sha256": sha256_file(sme_path)},
    ]}), encoding="utf-8")

    slots = [f"2023-12-{day:02d}T{hour:02d}:00:00Z" for day in range(29, 32) for hour in range(0, 24, 3)]
    slots += [f"2024-01-{day:02d}T{hour:02d}:00:00Z" for day in range(1, 5) for hour in range(0, 24, 3)]
    gfz = folder / "gfz.json"
    gfz.write_text(json.dumps({"datetime": slots, "ap": [float(i) for i in range(len(slots))],
                               "status": ["def"] * len(slots)}), encoding="utf-8")

    solar = folder / "solar.csv"
    rows = ["DATE,F10.7_OBS,F10.7_DATA_TYPE,F10.7_OBS_CENTER81"]
    for day, kind in [("2023-12-30", "OBS"), ("2023-12-31", "OBS"), ("2024-01-01", "INT"),
                      ("2024-01-02", "OBS"), ("2024-01-03", "OBS"), ("2024-01-04", "PRD")]:
        rows.append(f"{day},{100 + int(day[-2:])}.0,{kind},150.0")
    solar.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return manifest, gfz, solar


def test_build_stores_drivers_with_history(tmp_path):
    """Input: one SME day and longer ap/solar files. Output: scope SME and three-day history."""
    manifest, gfz, solar = write_sources(tmp_path)
    database = tmp_path / "drivers.sqlite"
    result = write_driver_database(database, manifest, gfz, solar, (DAY_START_US, DAY_START_US + DAY_US))

    assert (result["sme_rows"], result["ap_rows"], result["solar_rows"]) == (1440, 32, 4)
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("SELECT sme_nt FROM supermag_sme ORDER BY time_us LIMIT 1 OFFSET 5").fetchone() == (None,)
        first_ap = connection.execute("SELECT min(time_us) FROM gfz_ap").fetchone()[0]
        assert first_ap == DAY_START_US - DRIVER_HISTORY_US
        kinds = [row[0] for row in connection.execute("SELECT f107_data_type FROM solar_daily ORDER BY time_us")]
        assert kinds == ["OBS", "INT", "OBS", "OBS"]
        metadata = dict(connection.execute("SELECT name, value FROM driver_metadata"))
    assert metadata["start_time_us"] == str(DAY_START_US)
    assert metadata["gfz_ap_sha256"] == sha256_file(gfz)
    assert not list(tmp_path.glob("*.building"))


def test_stored_drivers_match_file_weather(tmp_path):
    """Input: the same sources as files and SQLite. Output: identical ap and solar values."""
    manifest, gfz, solar = write_sources(tmp_path)
    database = tmp_path / "drivers.sqlite"
    write_driver_database(database, manifest, gfz, solar, (DAY_START_US, DAY_START_US + DAY_US))
    weather = load_msis_weather(gfz, solar)
    with closing(sqlite3.connect(database)) as connection:
        for time_us, ap in connection.execute("SELECT time_us, ap FROM gfz_ap"):
            assert weather["ap_slots"][datetime.fromtimestamp(time_us / 1_000_000, timezone.utc)] == ap


def test_changed_sme_file_does_not_publish(tmp_path):
    """Input: SME file that differs from its manifest. Output: no database."""
    manifest, gfz, solar = write_sources(tmp_path)
    (tmp_path / "SME_20240103.csv").write_text("changed\n", encoding="utf-8")
    database = tmp_path / "drivers.sqlite"
    with pytest.raises(ValueError, match="SME source"):
        write_driver_database(database, manifest, gfz, solar, (DAY_START_US, DAY_START_US + DAY_US))
    assert not database.exists()
    assert not list(tmp_path.glob("*.building"))


def test_partial_day_range_is_rejected(tmp_path):
    """Input: range that does not start at UTC midnight. Output: ValueError before writing."""
    manifest, gfz, solar = write_sources(tmp_path)
    with pytest.raises(ValueError, match="whole UTC days"):
        write_driver_database(tmp_path / "drivers.sqlite", manifest, gfz, solar,
                              (DAY_START_US + 60_000_000, DAY_START_US + DAY_US))
