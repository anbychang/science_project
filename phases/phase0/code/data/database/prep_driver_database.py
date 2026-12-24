"""Build the Phase 0 model-driver SQLite from saved SME, GFZ ap and CelesTrak files."""

import sys
from contextlib import closing
from datetime import date, datetime, time, timezone
from os import replace
from pathlib import Path
from tempfile import NamedTemporaryFile

from phases.phase0.code.data.database.prep_raw_database import DEFAULT_TIME_RANGE
from phases.phase0.code.data.database.prep_raw_database_schema import (
    connect_database,
    create_driver_tables,
)
from phases.phase0.code.data.database.utc_timestamp import time_to_us
from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase0.code.data.geomagnetic.prep_driver_geomagnetic import DAY_US, write_gfz_ap, write_sme
from phases.phase0.code.data.space_weather.prep_driver_solar import write_solar_daily

DEFAULT_DATABASE = Path("phases/phase0/data/sqlite/swarm_a_drivers_2023_2026.sqlite")
DEFAULT_SME_MANIFEST = Path("phases/phase0/data/raw/sme/manifest_sme.json")
DEFAULT_GFZ_AP_FILE = Path("phases/phase0/data/raw/geomagnetic/gfz_ap_2023-07-01_2026-06-30.json")
DEFAULT_SOLAR_FILE = Path("phases/phase0/data/raw/space_weather/SW-All.csv")
# Ap history and prior-day F10.7 need source rows before the scope start.
DRIVER_HISTORY_US = 3 * DAY_US
METHOD = "phase0_model_drivers_v1"


def write_driver_database(
    database_path=DEFAULT_DATABASE,
    sme_manifest=DEFAULT_SME_MANIFEST,
    gfz_ap_file=DEFAULT_GFZ_AP_FILE,
    solar_file=DEFAULT_SOLAR_FILE,
    time_range=DEFAULT_TIME_RANGE,
):
    """Input: {database path, source paths, day-aligned [start_us, stop_us)}
    Output: {database path, written row counts}"""
    database_path = Path(database_path)
    start_us, stop_us = time_range
    if start_us >= stop_us or start_us % DAY_US or stop_us % DAY_US:
        raise ValueError("Time range must be whole UTC days with start < stop.")
    if database_path.exists():
        raise ValueError(f"Driver database already exists: {database_path}")
    sources = {"sme_manifest": Path(sme_manifest), "gfz_ap": Path(gfz_ap_file),
               "solar": Path(solar_file)}
    hashes = {name: sha256_file(path) for name, path in sources.items()}
    history_range = (start_us - DRIVER_HISTORY_US, stop_us)

    database_path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        prefix=database_path.name + ".", suffix=".building", dir=database_path.parent, delete=False,
    ) as temporary_file:
        temporary_path = Path(temporary_file.name)
    try:
        with closing(connect_database(temporary_path)) as connection, connection:
            create_driver_tables(connection)
            sme_rows = write_sme(connection, sources["sme_manifest"], time_range)
            ap_rows = write_gfz_ap(connection, sources["gfz_ap"], history_range)
            solar_rows = write_solar_daily(connection, sources["solar"], history_range)
            metadata = {
                "method_version": METHOD,
                "start_time_us": str(start_us),
                "stop_time_us": str(stop_us),
                "history_start_time_us": str(history_range[0]),
                **{f"{name}_sha256": digest for name, digest in hashes.items()},
            }
            connection.executemany("INSERT INTO driver_metadata VALUES (?, ?)", metadata.items())
            if connection.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("Driver SQLite integrity check failed.")
        if any(sha256_file(path) != hashes[name] for name, path in sources.items()):
            raise ValueError("A driver source changed during the build.")
        if database_path.exists():
            raise ValueError(f"Driver database already exists: {database_path}")
        replace(temporary_path, database_path)
    finally:
        temporary_path.unlink(missing_ok=True)

    return {"database_path": database_path, "sme_rows": sme_rows,
            "ap_rows": ap_rows, "solar_rows": solar_rows}


def main():
    """Input: [DATABASE START_DAY STOP_DAY] with exclusive STOP_DAY
    Output: new database path and row counts"""
    arguments = sys.argv[1:]
    if arguments and len(arguments) != 3:
        raise ValueError("Usage: [DATABASE START_DAY STOP_DAY]; dates are YYYY-MM-DD UTC.")
    if arguments:
        start_day, stop_day = (
            datetime.combine(date.fromisoformat(day), time.min, tzinfo=timezone.utc)
            for day in arguments[1:]
        )
        result = write_driver_database(
            database_path=arguments[0], time_range=(time_to_us(start_day), time_to_us(stop_day)),
        )
    else:
        result = write_driver_database()
    for name, value in result.items():
        print(f"{name}: {value}")


if __name__ == "__main__":
    main()
