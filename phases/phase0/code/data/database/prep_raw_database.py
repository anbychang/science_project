"""Build the local SQLite database from downloaded files."""

import sys
from contextlib import closing
from datetime import date, datetime, time, timezone
from os import replace
from pathlib import Path
from tempfile import NamedTemporaryFile

from phases.phase0.code.data.database.utc_timestamp import time_to_us
from phases.phase0.code.data.database.prep_raw_database_schema import connect_database, create_tables
from phases.phase0.code.data.geomagnetic.prep_raw_geomagnetic import write_ae, write_sym_h
from phases.phase0.code.data.density.prep_raw_dnsapod_density import write_density_files
from phases.phase0.code.data.pod.prep_raw_pod import write_pod_files
from phases.phase0.code.data.space_weather.prep_raw_space_weather import write_space_weather

DEFAULT_DATABASE = Path("phases/phase0/data/sqlite/swarm_a_raw_2023_2026.sqlite")
DEFAULT_POD_MANIFEST = Path("phases/phase0/data/raw/swarm_a_pod/manifest_swarm_a_pod.json")
DEFAULT_DENSITY_MANIFEST = Path(
    "phases/phase0/data/raw/swarm_density_pod/manifest_dnsapod_20230701_20260630.json")
DEFAULT_WEATHER_FILE = Path("phases/phase0/data/raw/space_weather/SW-All.csv")
DEFAULT_GEOMAGNETIC_MANIFEST = Path("phases/phase0/data/raw/geomagnetic/manifest_geomagnetic.json")
DEFAULT_TIME_RANGE = (
    time_to_us(datetime(2023, 7, 1, tzinfo=timezone.utc)),
    time_to_us(datetime(2026, 7, 1, tzinfo=timezone.utc)),
)


def write_sqlite_database(
    database_path=DEFAULT_DATABASE,
    pod_manifest=DEFAULT_POD_MANIFEST,
    weather_file=DEFAULT_WEATHER_FILE,
    geomagnetic_manifest=DEFAULT_GEOMAGNETIC_MANIFEST,
    time_range=DEFAULT_TIME_RANGE,
    density_manifest=DEFAULT_DENSITY_MANIFEST,
):
    """Input: {database path, source paths, optional [start_us, stop_us) range}
    Output: {database path, written row counts}"""
    database_path = Path(database_path)
    if time_range is not None and (len(time_range) != 2 or time_range[0] >= time_range[1]):
        raise ValueError("Time range must be [start_us, stop_us) with start < stop.")
    if database_path.exists():
        raise ValueError(f"Raw database already exists: {database_path}")
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        prefix=database_path.name + ".",
        suffix=".building",
        dir=database_path.parent,
        delete=False,
    ) as temporary_file:
        temporary_path = Path(temporary_file.name)
    try:
        with closing(connect_database(temporary_path)) as connection, connection:
            create_tables(connection)
            weather_rows = write_space_weather(connection, weather_file, time_range)
            sym_h_rows = write_sym_h(connection, geomagnetic_manifest, time_range)
            ae_rows = write_ae(connection, geomagnetic_manifest, time_range)
            density_rows = write_density_files(connection, density_manifest, time_range)
            pod_files, state_rows = write_pod_files(connection, pod_manifest, time_range)
        if database_path.exists():
            raise ValueError(f"Raw database already exists: {database_path}")
        replace(temporary_path, database_path)
    finally:
        temporary_path.unlink(missing_ok=True)

    return {
        "database_path": database_path,
        "weather_rows": weather_rows,
        "sym_h_rows": sym_h_rows,
        "ae_rows": ae_rows,
        "pod_files": pod_files,
        "state_rows": state_rows,
        "density_rows": density_rows,
    }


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
        result = write_sqlite_database(
            database_path=arguments[0],
            time_range=(time_to_us(start_day), time_to_us(stop_day)),
        )
    else:
        result = write_sqlite_database()
    print(f"Database: {result['database_path']}")
    print(f"Weather rows added: {result['weather_rows']}")
    print(f"SYM-H source rows stored: {result['sym_h_rows']}")
    print(f"AE source rows stored: {result['ae_rows']}")
    print(f"POD files imported: {result['pod_files']}")
    print(f"Orbit states added: {result['state_rows']}")
    print(f"DNSAPOD density rows added: {result['density_rows']}")


if __name__ == "__main__":
    main()
