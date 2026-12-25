"""Build one unified three-year minute feature table with paired density."""

import argparse
import math
import os
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from phases.phase0.code.calculation.density.calc_msis_density import ap_drivers, calculate_msis_density, sample_drivers
from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase0.code.data.space_weather.load_msis_solar_and_ap import msis_weather
from phases.phase1.code.prep_orbit_mean_10s import RAW, START_US, STOP_US
from phases.phase1.code.prep_orbit_weather_minutes import (
    DAY_US, FIELDS, MINUTE_US, TABLE as BASE_TABLE, build_minute_features)

METHOD = "phase1_minute_environment_3y_v1"
DRIVERS = Path("phases/phase0/data/sqlite/swarm_a_drivers_2023_2026.sqlite")
DRIVER_METHOD = "phase0_model_drivers_v1"
MEAN = Path("phases/phase1/data/sqlite/swarm_a_mean_features_2023_2026.sqlite")
OUTPUT = Path("phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite")
UNIFIED_METHOD = "phase1_unified_paired_minutes_3y_v2"  # Phase 2-4 check this name.
AP_FIELDS = ("ap_daily","ap_now","ap_3h","ap_6h","ap_9h","ap_12_to_33h_avg","ap_36_to_57h_avg")
PAIRED_FIELDS = ("sme_nt","sme_station_count","rho_l2_kg_m3","rho_msis_kg_m3","l2_sample_count","paired_sample_count")
BOUNDS = (START_US, STOP_US)
MAX_SAMPLES_PER_MINUTE = 2  # DNSAPOD has one sample every 30 s.
UNIFIED_FIELDS = (*FIELDS, *AP_FIELDS, *PAIRED_FIELDS)


def scope_text(bounds):
    """Input: UTC day-aligned [start_us, stop_us). Output: text such as [2023-07-01,2026-07-01)."""
    start, stop = (datetime.fromtimestamp(t/1_000_000, timezone.utc).date() for t in bounds)
    return f"[{start},{stop})"


def check_clock(db, table, bounds):
    """Input: connection, minute table, UTC bounds. Output: reject a missing or extra minute."""
    count,first,last = db.execute(f"SELECT count(*),min(minute_time_us),max(minute_time_us) FROM {table}").fetchone()
    if (count,first,last)!=((bounds[1]-bounds[0])//MINUTE_US,bounds[0],bounds[1]-MINUTE_US):
        raise ValueError(f"Incomplete minute clock in {table}.")
    return count


def create_tables(db):
    """Input: new output connection. Output: complete minute environment and metadata tables."""
    db.executescript("""
        CREATE TABLE minute_environment (
            minute_time_us INTEGER PRIMARY KEY,
            """ + ",".join(f"{field} REAL" for field in AP_FIELDS) + """,
            sme_nt REAL,
            sme_station_count INTEGER NOT NULL,
            rho_l2_kg_m3 REAL,rho_msis_kg_m3 REAL,
            l2_sample_count INTEGER NOT NULL DEFAULT 0,
            paired_sample_count INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE environment_metadata (name TEXT PRIMARY KEY,value TEXT NOT NULL);
    """)


def check_drivers(db, bounds=BOUNDS):
    """Input: attached Phase 0 drivers, UTC bounds. Output: reject another method or a shorter scope."""
    metadata = dict(db.execute("SELECT name,value FROM drivers.driver_metadata"))
    if (metadata.get("method_version") != DRIVER_METHOD
            or int(metadata["start_time_us"]) > bounds[0] or int(metadata["stop_time_us"]) < bounds[1]):
        raise ValueError("Phase 0 driver SQLite does not cover the Phase 1 contract.")


def insert_sme(db, bounds=BOUNDS):
    """Input: attached Phase 0 drivers, UTC bounds. Output: complete minute clock and SME."""
    db.execute("""INSERT INTO minute_environment (minute_time_us,sme_nt,sme_station_count)
        SELECT time_us,sme_nt,sme_station_count FROM drivers.supermag_sme
        WHERE time_us>=? AND time_us<? ORDER BY time_us""", bounds)


def insert_ap(db, ap_slots):
    """Input: environment table with its clock, GFZ slots. Output: the seven MSIS ap values at each minute."""
    def values(time_us):
        drivers = ap_drivers(datetime.fromtimestamp(time_us/1_000_000,timezone.utc),ap_slots)
        return drivers["ap_values"] if drivers else [None]*len(AP_FIELDS)
    minutes = [t for (t,) in db.execute("SELECT minute_time_us FROM minute_environment ORDER BY 1")]
    db.executemany("UPDATE minute_environment SET "+",".join(f"{f}=?" for f in AP_FIELDS)
                   +" WHERE minute_time_us=?",([*values(t),t] for t in minutes))


def load_weather(db):
    """Input: attached Phase 0 drivers. Output: MSIS ap and daily solar maps."""
    def utc(time_us):
        return datetime.fromtimestamp(time_us/1_000_000,timezone.utc)
    ap_slots = {utc(t):ap for t,ap in db.execute("SELECT time_us,ap FROM drivers.gfz_ap ORDER BY time_us")}
    solar = {utc(t).date():{"f107_sfu":f107,"f107a_sfu":f107a} for t,f107,f107a in db.execute(
        "SELECT time_us,f107_obs_sfu,f107_obs_center81_sfu FROM drivers.solar_daily ORDER BY time_us")}
    return msis_weather(ap_slots,solar)


def paired_day(rows, weather, bounds=BOUNDS):
    """Input: time-ordered native density rows, weather, UTC bounds. Output: minute counts and sums."""
    totals = {}
    candidates,drivers = [],[]
    for row in rows:
        sample = dict(row)
        label = (sample["time_us"]+30_000_000)//MINUTE_US*MINUTE_US
        if not bounds[0] <= label < bounds[1] or sample["rho_l2_kg_m3"] is None:
            continue
        values = [sample[k] for k in ["latitude_deg","longitude_deg","altitude_m","rho_l2_kg_m3"]]
        if (not all(math.isfinite(v) for v in values) or not -90<=values[0]<=90
                or not -180<=values[1]<=360 or values[2]<=0 or values[3]<=0):
            raise ValueError("Invalid native density sample.")
        total = totals.setdefault(label,[0,0,0.0,0.0])
        total[0] += 1
        driver = sample_drivers(sample["time_us"],weather)
        if driver is not None:
            candidates.append((label,sample))
            drivers.append(driver)
    densities = calculate_msis_density([s for _,s in candidates],drivers)
    for (label,sample),density in zip(candidates,densities,strict=True):
        if density is not None:
            total = totals[label]
            total[1] += 1
            total[2] += sample["rho_l2_kg_m3"]
            total[3] += density
    return totals


def insert_density(db, weather, bounds=BOUNDS):
    """Input: attached Phase 0 density, weather, UTC bounds. Output: paired means at complete UTC minutes."""
    carry = {}
    days = range(bounds[0],bounds[1],DAY_US)
    for index,start in enumerate(days,1):
        rows = db.execute("""SELECT time_us,latitude_deg,longitude_deg,altitude_m,rho_l2_kg_m3
            FROM raw.swarm_a_density WHERE time_us>=? AND time_us<? ORDER BY time_us""",
            (start,min(start+DAY_US,bounds[1])))
        totals = paired_day(rows,weather,bounds)
        for label,values in carry.items():
            target = totals.setdefault(label,[0,0,0.0,0.0])
            for k,value in enumerate(values):
                target[k] += value
        carry = {label:values for label,values in totals.items() if label>=start+DAY_US}
        for label,(observed,paired,l2_sum,model_sum) in totals.items():
            if label>=start+DAY_US:
                continue
            db.execute("""UPDATE minute_environment SET rho_l2_kg_m3=?,rho_msis_kg_m3=?,
                l2_sample_count=?,paired_sample_count=? WHERE minute_time_us=?""",
                (l2_sum/paired if paired else None,model_sum/paired if paired else None,
                 observed,paired,label))
        db.commit()
        if index%50==0 or index==len(days):
            print(f"environment days {index}/{len(days)}",flush=True)


def verify_environment(db, table="minute_environment", bounds=BOUNDS):
    """Input: complete environment table, UTC bounds. Output: checked count, clock and density invariants."""
    count = check_clock(db, table, bounds)
    for row in db.execute(f"SELECT minute_time_us,sme_nt,sme_station_count,rho_l2_kg_m3,rho_msis_kg_m3,l2_sample_count,paired_sample_count FROM {table}"):
        time_us,sme,stations,l2,model,observed,paired = row
        if time_us%MINUTE_US or not 0<=paired<=observed<=MAX_SAMPLES_PER_MINUTE:
            raise ValueError("Invalid minute sample count or clock.")
        if sme is not None and (not math.isfinite(sme) or sme<0):
            raise ValueError("Invalid SME value.")
        if stations<0 or (sme is None)!=(stations==0):
            raise ValueError("Invalid SME station count.")
    for (time_us,*ap) in db.execute(f"SELECT minute_time_us,{','.join(AP_FIELDS)} FROM {table}"):
        if any(v is None for v in ap) and any(v is not None for v in ap):
            raise ValueError("Partial MSIS ap history.")
        if any(v is not None and (not math.isfinite(v) or v<0) for v in ap):
            raise ValueError("Invalid MSIS ap value.")
        if paired==0:
            if l2 is not None or model is not None:
                raise ValueError("Unpaired density must be NULL.")
        elif any(v is None or not math.isfinite(v) or v<=0 for v in [l2,model]):
            raise ValueError("Invalid paired density.")
    if db.execute("PRAGMA quick_check").fetchone()[0]!="ok":
        raise ValueError("Environment SQLite integrity failed.")
    return {"minute_rows":count}


def publish(output, sources, build):
    """Input: output path, {alias: SQLite path}, build(db, hashes). Output: build result; output replaced."""
    output = Path(output)
    sources = {alias: Path(path) for alias, path in sources.items()}
    for path in sources.values():
        if not path.is_file():
            raise FileNotFoundError(path)
        if path.resolve() == output.resolve():
            raise ValueError(f"Output would replace its source: {output}")
    hashes = {alias: sha256_file(path) for alias, path in sources.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix=output.stem+".", suffix=".building", dir=output.parent)
    os.close(handle)
    temporary = Path(name)
    try:
        with closing(sqlite3.connect(temporary, uri=True)) as db:
            for alias, path in sources.items():
                db.execute(f"ATTACH DATABASE ? AS {alias}", (path.resolve().as_uri()+"?mode=ro",))
            result = build(db, hashes)
            db.commit()
        if any(sha256_file(path) != hashes[alias] for alias, path in sources.items()):
            raise ValueError("A source SQLite changed during the build.")
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return result


def build_environment(output, raw=RAW, drivers=DRIVERS, bounds=BOUNDS):
    """Input: Phase 0 raw and driver SQLite, unused output path, UTC bounds. Output: checked new SQLite."""
    def build(db, hashes):
        db.row_factory = sqlite3.Row
        check_drivers(db, bounds)
        create_tables(db)
        insert_sme(db, bounds)
        weather = load_weather(db)
        insert_ap(db, weather["ap_slots"])
        insert_density(db, weather, bounds)
        counts = verify_environment(db, bounds=bounds)
        metadata = {"method_version":METHOD,"scope_utc":scope_text(bounds),
                    "density_support":"[minute-30s,minute+30s);native_L2_MSIS_pairs",
                    "weather":"existing_completed_Ap_slot_previous_daily_Ap;centered_F107A;missing_history_not_filled",
                    "ap_columns":"MSIS_ap_inputs_at_minute_start"}
        metadata.update({name+"_sha256":value for name,value in hashes.items()})
        db.executemany("INSERT INTO environment_metadata VALUES (?,?)",metadata.items())
        return counts
    return publish(output, {"raw":raw,"drivers":drivers}, build)


def unified_query():
    """Input: attached base/environment SQLite. Output: one value per unified minute field."""
    fields=[f"b.{field}" for field in FIELDS]+[f"e.{field}" for field in (*AP_FIELDS,*PAIRED_FIELDS)]
    return ("SELECT "+",".join(fields)+f" FROM base.{BASE_TABLE} b "
            "JOIN environment.minute_environment e USING(minute_time_us)")


def build_features(output, base, environment, bounds=BOUNDS):
    """Input: orbit/weather and paired minutes, new path, UTC bounds. Output: one verified feature table."""
    def build(db, hashes):
        metadata=dict(db.execute("SELECT name,value FROM environment.environment_metadata"))
        if metadata.get("method_version")!=METHOD:
            raise ValueError("Unsupported paired minute source.")
        columns=[]
        for field in UNIFIED_FIELDS:
            kind=("TEXT" if field.endswith('_frame') else "INTEGER"
                  if field in ['minute_time_us','usable','sme_station_count','l2_sample_count','paired_sample_count'] else "REAL")
            columns.append(field+" "+kind+(" PRIMARY KEY" if field=='minute_time_us' else ""))
        db.execute("CREATE TABLE swarm_a_minute_features ("+",".join(columns)+")")
        db.execute("INSERT INTO swarm_a_minute_features "+unified_query()+" ORDER BY b.minute_time_us")
        count=check_clock(db,"swarm_a_minute_features",bounds)
        actual="SELECT * FROM swarm_a_minute_features"
        expected=unified_query()
        for left,right in [(actual,expected),(expected,actual)]:
            if db.execute("SELECT * FROM ("+left+" EXCEPT "+right+") LIMIT 1").fetchone():
                raise ValueError("Unified minute payload changed.")
        verify_environment(db,"swarm_a_minute_features",bounds)
        if db.execute("PRAGMA main.integrity_check").fetchone()[0]!='ok':
            raise ValueError("Unified SQLite integrity failed.")
        metadata['model_method_version']=metadata['method_version']
        metadata['method_version']=UNIFIED_METHOD
        metadata.update({key+'_sha256':value for key,value in hashes.items()})
        db.execute("CREATE TABLE feature_metadata (name TEXT PRIMARY KEY,value TEXT NOT NULL)")
        db.executemany("INSERT INTO feature_metadata VALUES (?,?)",metadata.items())
        return {"minute_rows":count,"columns":len(columns)}
    return publish(output, {"base":base,"environment":environment}, build)


def main():
    """Input: output and optional verified paired cache. Output: unified three-year feature SQLite."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    parser.add_argument("--environment",type=Path,help="Reuse an existing paired minute cache.")
    args=parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".phase1_minutes_", dir=args.output.parent) as folder:
        base = Path(folder) / "orbit_weather.sqlite"
        build_minute_features(MEAN, RAW, base, BOUNDS)
        environment = args.environment
        if environment is None:
            environment = Path(folder) / "environment.sqlite"
            build_environment(environment)
        print(build_features(args.output, base, environment))


if __name__ == "__main__":
    main()
