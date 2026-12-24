"""Build one unified three-year minute feature table with paired density."""

import argparse
import math
import os
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from phases.phase0.code.calculation.density.calc_msis_density import calculate_msis_density, sample_drivers
from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase0.code.data.space_weather.load_msis_solar_and_ap import msis_weather
from phases.phase1.code.prep_orbit_weather_minutes import POD_FIELDS, WEATHER_FIELDS, build_minute_features

START_US, STOP_US = 1688169600000000, 1782864000000000
DAY_US = 86_400_000_000
MINUTE_US = 60_000_000
METHOD = "phase1_minute_environment_3y_v1"
RAW = Path("phases/phase0/data/sqlite/swarm_a_raw_2023_2026.sqlite")
DRIVERS = Path("phases/phase0/data/sqlite/swarm_a_drivers_2023_2026.sqlite")
DRIVER_METHOD = "phase0_model_drivers_v1"
MEAN = Path("phases/phase1/data/sqlite/swarm_a_mean_features_2023_2026.sqlite")
OUTPUT = Path("phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite")
UNIFIED_METHOD = "phase1_unified_paired_minutes_3y_v2"
BASE_FIELDS = ("minute_time_us",*POD_FIELDS,"sym_h_nt","ae_nt",*WEATHER_FIELDS)
PAIRED_FIELDS = ("sme_nt","rho_l2_kg_m3","rho_msis_kg_m3","l2_sample_count","paired_sample_count")


def create_tables(db):
    """Input: new output connection. Output: complete minute environment and metadata tables."""
    db.executescript("""
        CREATE TABLE minute_environment (
            minute_time_us INTEGER PRIMARY KEY,sme_nt REAL,
            rho_l2_kg_m3 REAL,rho_msis_kg_m3 REAL,
            l2_sample_count INTEGER NOT NULL DEFAULT 0,
            paired_sample_count INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE environment_metadata (name TEXT PRIMARY KEY,value TEXT NOT NULL);
    """)


def check_drivers(db):
    """Input: attached Phase 0 drivers. Output: reject another method or a shorter scope."""
    metadata = dict(db.execute("SELECT name,value FROM drivers.driver_metadata"))
    if (metadata.get("method_version") != DRIVER_METHOD
            or int(metadata["start_time_us"]) > START_US or int(metadata["stop_time_us"]) < STOP_US):
        raise ValueError("Phase 0 driver SQLite does not cover the Phase 1 contract.")


def insert_sme(db):
    """Input: attached Phase 0 drivers. Output: complete three-year minute clock and SME."""
    db.execute("""INSERT INTO minute_environment (minute_time_us,sme_nt)
        SELECT time_us,sme_nt FROM drivers.supermag_sme
        WHERE time_us>=? AND time_us<? ORDER BY time_us""", (START_US,STOP_US))


def load_weather(db):
    """Input: attached Phase 0 drivers. Output: MSIS ap and daily solar maps."""
    def utc(time_us):
        return datetime.fromtimestamp(time_us/1_000_000,timezone.utc)
    ap_slots = {utc(t):ap for t,ap in db.execute("SELECT time_us,ap FROM drivers.gfz_ap ORDER BY time_us")}
    solar = {utc(t).date():{"f107_sfu":f107,"f107a_sfu":f107a} for t,f107,f107a in db.execute(
        "SELECT time_us,f107_obs_sfu,f107_obs_center81_sfu FROM drivers.solar_daily ORDER BY time_us")}
    return msis_weather(ap_slots,solar)


def paired_day(rows, weather):
    """Input: time-ordered native density rows and weather. Output: minute native/paired counts and sums."""
    totals = {}
    candidates,drivers = [],[]
    for row in rows:
        sample = dict(row)
        label = (sample["time_us"]+30_000_000)//MINUTE_US*MINUTE_US
        if not START_US <= label < STOP_US or sample["rho_l2_kg_m3"] is None:
            continue
        values = [sample[k] for k in ["latitude_deg","longitude_deg","altitude_m","rho_l2_kg_m3"]]
        if (not all(math.isfinite(v) for v in values) or not -90<=values[0]<=90
                or values[2]<=0 or values[3]<=0):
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


def insert_density(db, weather):
    """Input: attached Phase 0 density and original weather. Output: paired means at complete UTC minutes."""
    carry = {}
    for index,start in enumerate(range(START_US,STOP_US,DAY_US),1):
        rows = db.execute("""SELECT time_us,latitude_deg,longitude_deg,altitude_m,rho_l2_kg_m3
            FROM raw.swarm_a_density WHERE time_us>=? AND time_us<? ORDER BY time_us""",
            (start,min(start+DAY_US,STOP_US)))
        totals = paired_day(rows,weather)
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
        if index%50==0 or start+DAY_US>=STOP_US:
            print(f"environment days {index}/1096",flush=True)


def verify_environment(db, table="minute_environment"):
    """Input: complete environment table. Output: checked count, clock and density invariants."""
    count,first,last = db.execute(f"SELECT count(*),min(minute_time_us),max(minute_time_us) FROM {table}").fetchone()
    if (count,first,last)!=((STOP_US-START_US)//MINUTE_US,START_US,STOP_US-MINUTE_US):
        raise ValueError("Incomplete environment minute clock.")
    for row in db.execute(f"SELECT minute_time_us,sme_nt,rho_l2_kg_m3,rho_msis_kg_m3,l2_sample_count,paired_sample_count FROM {table}"):
        time_us,sme,l2,model,observed,paired = row
        if time_us%MINUTE_US or not 0<=paired<=observed<=2:
            raise ValueError("Invalid minute sample count or clock.")
        if sme is not None and (not math.isfinite(sme) or sme<0):
            raise ValueError("Invalid SME value.")
        if paired==0:
            if l2 is not None or model is not None:
                raise ValueError("Unpaired density must be NULL.")
        elif any(v is None or not math.isfinite(v) or v<=0 for v in [l2,model]):
            raise ValueError("Invalid paired density.")
    if db.execute("PRAGMA quick_check").fetchone()[0]!="ok":
        raise ValueError("Environment SQLite integrity failed.")
    return {"minute_rows":count}


def build_environment(output, raw=RAW, drivers=DRIVERS):
    """Input: Phase 0 raw and driver SQLite, unused output path. Output: checked new minute SQLite."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    sources = {"raw":Path(raw),"drivers":Path(drivers)}
    for path in sources.values():
        if not path.is_file():
            raise FileNotFoundError(path)
    hashes = {name:sha256_file(path) for name,path in sources.items()}
    output.parent.mkdir(parents=True,exist_ok=True)
    handle,name = tempfile.mkstemp(prefix=output.stem+".",suffix=".building",dir=output.parent)
    os.close(handle)
    temporary = Path(name)
    try:
        with closing(sqlite3.connect(temporary,uri=True)) as db:
            db.row_factory = sqlite3.Row
            for alias,path in sources.items():
                db.execute(f"ATTACH DATABASE ? AS {alias}",(path.resolve().as_uri()+"?mode=ro",))
            check_drivers(db)
            create_tables(db)
            insert_sme(db)
            insert_density(db,load_weather(db))
            counts = verify_environment(db)
            metadata = {"method_version":METHOD,"scope_utc":"[2023-07-01,2026-07-01)",
                        "density_support":"[minute-30s,minute+30s);native_L2_MSIS_pairs",
                        "weather":"existing_completed_Ap_slot_previous_daily_Ap;centered_F107A;missing_history_not_filled"}
            metadata.update({name+"_sha256":value for name,value in hashes.items()})
            db.executemany("INSERT INTO environment_metadata VALUES (?,?)",metadata.items())
            db.commit()
        if any(sha256_file(path)!=hashes[name] for name,path in sources.items()):
            raise ValueError("A source changed during environment preparation.")
        if output.exists():
            raise FileExistsError(output)
        os.rename(temporary,output)
    finally:
        temporary.unlink(missing_ok=True)
    return counts


def unified_query():
    """Input: attached base/environment SQLite. Output: one value per unified minute field."""
    fields=[f"b.{field}" for field in BASE_FIELDS]+[f"e.{field}" for field in PAIRED_FIELDS]
    return ("SELECT "+",".join(fields)+" FROM base.swarm_a_minute_features b "
            "JOIN environment.minute_environment e USING(minute_time_us)")


def build_features(output, base, environment):
    """Input: prepared orbit/weather and paired minutes, new path. Output: one verified feature table."""
    output,base,environment=map(Path,(output,base,environment))
    if output.exists():
        raise FileExistsError(output)
    for path in (base,environment):
        if not path.is_file():
            raise FileNotFoundError(path)
    hashes={"base":sha256_file(base),"environment":sha256_file(environment)}
    output.parent.mkdir(parents=True,exist_ok=True)
    handle,name=tempfile.mkstemp(prefix=output.stem+".",suffix=".building",dir=output.parent)
    os.close(handle)
    temporary=Path(name)
    try:
        with closing(sqlite3.connect(temporary,uri=True)) as db:
            for alias,path in [("base",base),("environment",environment)]:
                db.execute(f"ATTACH DATABASE ? AS {alias}",(path.resolve().as_uri()+"?mode=ro",))
            metadata=dict(db.execute("SELECT name,value FROM environment.environment_metadata"))
            if metadata.get("method_version")!=METHOD:
                raise ValueError("Unsupported paired minute source.")
            columns=[]
            for field in (*BASE_FIELDS,*PAIRED_FIELDS):
                kind=("TEXT" if field.endswith('_frame') else "INTEGER"
                      if field in ['minute_time_us','usable','l2_sample_count','paired_sample_count'] else "REAL")
                columns.append(field+" "+kind+(" PRIMARY KEY" if field=='minute_time_us' else ""))
            db.execute("CREATE TABLE swarm_a_minute_features ("+",".join(columns)+")")
            db.execute("INSERT INTO swarm_a_minute_features "+unified_query()+" ORDER BY b.minute_time_us")
            count,first,last=db.execute("SELECT count(*),min(minute_time_us),max(minute_time_us) FROM swarm_a_minute_features").fetchone()
            if (count,first,last)!=((STOP_US-START_US)//MINUTE_US,START_US,STOP_US-MINUTE_US):
                raise ValueError("Incomplete unified minute clock.")
            actual="SELECT * FROM swarm_a_minute_features"
            expected=unified_query()
            for left,right in [(actual,expected),(expected,actual)]:
                if db.execute("SELECT * FROM ("+left+" EXCEPT "+right+") LIMIT 1").fetchone():
                    raise ValueError("Unified minute payload changed.")
            verify_environment(db,"swarm_a_minute_features")
            if db.execute("PRAGMA main.integrity_check").fetchone()[0]!='ok':
                raise ValueError("Unified SQLite integrity failed.")
            metadata['model_method_version']=metadata['method_version']
            metadata['method_version']=UNIFIED_METHOD
            metadata.update({key+'_sha256':value for key,value in hashes.items()})
            db.execute("CREATE TABLE feature_metadata (name TEXT PRIMARY KEY,value TEXT NOT NULL)")
            db.executemany("INSERT INTO feature_metadata VALUES (?,?)",metadata.items())
            db.commit()
        if hashes!={"base":sha256_file(base),"environment":sha256_file(environment)}:
            raise ValueError("A minute source changed during unification.")
        if output.exists():
            raise FileExistsError(output)
        os.rename(temporary,output)
    finally:
        temporary.unlink(missing_ok=True)
    return {"minute_rows":count,"columns":len(columns)}


def main():
    """Input: new output and optional verified paired cache. Output: unified three-year feature SQLite."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    parser.add_argument("--environment",type=Path,help="Reuse an existing paired minute cache.")
    args=parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".phase1_minutes_", dir=args.output.parent) as folder:
        base = Path(folder) / "orbit_weather.sqlite"
        build_minute_features(MEAN, RAW, base, (START_US, STOP_US))
        environment = args.environment
        if environment is None:
            environment = Path(folder) / "environment.sqlite"
            build_environment(environment)
        print(build_features(args.output, base, environment))


if __name__ == "__main__":
    main()
