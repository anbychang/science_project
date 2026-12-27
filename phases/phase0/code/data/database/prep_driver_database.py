"""Build the Phase 0 model-driver SQLite from saved SME, GFZ ap and CelesTrak files."""

import json
from contextlib import closing
from datetime import datetime, timezone
from os import replace
from pathlib import Path
from tempfile import NamedTemporaryFile

from phases.phase0.code.data.database.prep_raw_database_schema import connect_database, create_driver_tables
from phases.phase0.code.data.database.utc_timestamp import time_to_us
from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase0.code.data.geomagnetic import load_cdpp_sme, load_supermag_sme
from phases.phase0.code.data.project_range import GFZ_AP_NAME, SME_CDPP_FIRST_DAY, TIME_RANGE
from phases.phase0.code.data.space_weather.load_msis_solar_and_ap import load_gfz_ap, load_solar_observations

DATABASE = Path("phases/phase0/data/sqlite/swarm_a_drivers_2014_2026.sqlite")
SME_MANIFEST = Path("phases/phase0/data/raw/sme/manifest_sme.json")
SME_CDPP_MANIFEST = Path("phases/phase0/data/raw/sme_cdpp/manifest_sme_cdpp.json")
GFZ_AP = Path("phases/phase0/data/raw/geomagnetic") / GFZ_AP_NAME
SOLAR = Path("phases/phase0/data/raw/space_weather/SW-All.csv")
DAY_US = 86_400_000_000
HISTORY_US = 3 * DAY_US  # Ap history and prior-day F10.7 come before the scope start.
METHOD = "phase0_model_drivers_v1"


def utc_day(time_us):
    """Input: Unix microseconds. Output: UTC date."""
    return datetime.fromtimestamp(time_us / 1_000_000, timezone.utc).date()


def day_start_us(day):
    """Input: UTC date. Output: Unix microseconds at 00:00 UTC."""
    return time_to_us(datetime(day.year, day.month, day.day, tzinfo=timezone.utc))


def manifest_records(manifest):
    """Input: SME manifest path. Output: {file name: sha256}."""
    return {r["file_name"]: r["sha256"] for r in json.loads(Path(manifest).read_text("utf-8"))["files"]}


def driver_rows(sme_manifest, sme_cdpp_manifest, gfz_ap, solar, start_us, stop_us):
    """Input: source paths and day-aligned scope. Output: {table: rows}.
    SME comes from SuperMAG before SME_CDPP_FIRST_DAY and from CDPP from that day on."""
    sources = {False: (Path(sme_manifest), load_supermag_sme), True: (Path(sme_cdpp_manifest), load_cdpp_sme)}
    records = {}
    sme = []
    for day in map(utc_day, range(start_us, stop_us, DAY_US)):
        manifest, loader = sources[day >= SME_CDPP_FIRST_DAY]
        records.setdefault(manifest, manifest_records(manifest))
        path = manifest.parent / f"SME_{day:%Y%m%d}.csv"
        if not path.is_file() or records[manifest].get(path.name) != sha256_file(path):
            raise ValueError(f"SME source missing or changed: {path}")
        sme += loader.sme_rows(path, day)
    first_us = start_us - HISTORY_US
    ap = [(time_to_us(t), value) for t, value in sorted(load_gfz_ap(gfz_ap).items())
          if first_us <= time_to_us(t) < stop_us]
    daily = [(day_start_us(day), v["f107_sfu"], v["f107a_sfu"], v["f107_data_type"])
             for day, v in sorted(load_solar_observations(solar).items())
             if first_us <= day_start_us(day) < stop_us]
    return {"supermag_sme": sme, "gfz_ap": ap, "solar_daily": daily}


def write_driver_database(database_path=DATABASE, sme_manifest=SME_MANIFEST, gfz_ap=GFZ_AP, solar=SOLAR,
                          time_range=TIME_RANGE, sme_cdpp_manifest=SME_CDPP_MANIFEST):
    """Input: new path, source paths, day-aligned [start_us, stop_us). Output: {table: row count}."""
    database_path, (start_us, stop_us) = Path(database_path), time_range
    if start_us >= stop_us or start_us % DAY_US or stop_us % DAY_US:
        raise ValueError("Time range must be whole UTC days with start < stop.")
    sources = {"sme_manifest": Path(sme_manifest), "gfz_ap": Path(gfz_ap), "solar": Path(solar)}
    if stop_us > day_start_us(SME_CDPP_FIRST_DAY):
        sources["sme_cdpp_manifest"] = Path(sme_cdpp_manifest)
    hashes = {name: sha256_file(path) for name, path in sources.items()}
    tables = driver_rows(sme_manifest, sme_cdpp_manifest, gfz_ap, solar, start_us, stop_us)
    with NamedTemporaryFile(prefix=database_path.name + ".", suffix=".building",
                            dir=database_path.parent, delete=False) as temporary_file:
        temporary_path = Path(temporary_file.name)
    try:
        with closing(connect_database(temporary_path)) as connection, connection:
            create_driver_tables(connection)
            for table, rows in tables.items():
                if not rows:
                    raise ValueError(f"No {table} rows in the selected range.")
                connection.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(rows[0]))})", rows)
            metadata = {"method_version": METHOD, "start_time_us": str(start_us), "stop_time_us": str(stop_us),
                        "sme_cdpp_first_day": SME_CDPP_FIRST_DAY.isoformat(),
                        **{f"{name}_sha256": digest for name, digest in hashes.items()}}
            connection.executemany("INSERT INTO driver_metadata VALUES (?, ?)", metadata.items())
        if any(sha256_file(path) != hashes[name] for name, path in sources.items()):
            raise ValueError("A driver source changed during the build.")
        replace(temporary_path, database_path)
    finally:
        temporary_path.unlink(missing_ok=True)
    return {table: len(rows) for table, rows in tables.items()}


def main():
    """Input: none. Output: new driver SQLite over the Phase 0 range and row counts."""
    print(write_driver_database())


if __name__ == "__main__":
    main()
