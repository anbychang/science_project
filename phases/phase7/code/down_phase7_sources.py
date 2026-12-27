"""Copy the raw files the Phase 7 storms need from the twelve-year workspace, with SHA-256 manifests.

Run from the project root: python -B -m phases.phase7.code.down_phase7_sources
The twelve-year workspace is only read. No derived file of it is used.
"""

import json
import re
import shutil
from datetime import date
from pathlib import Path

from phases.phase0.code.data.database.source_manifest import write_inventory_manifest
from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase0.code.data.geomagnetic.prep_raw_geomagnetic import geomagnetic_rows
from phases.phase7.code.calc_phase7_segments import segment_days, segments, storm_events, utc_us

SOURCE = Path("../science_project_3y_12y/phases/phase0/data/raw")
OUTPUT = Path("phases/phase7/data/raw")
FIRST_DAY, STOP_DAY = date(2014, 7, 1), date(2023, 7, 1)
GFZ_AP = "gfz_ap_2014-07-01_2026-06-30.json"
DAILY = {  # folder: (file-name pattern with the data day, manifest name)
    "swarm_a_pod": (r"SW_OPER_SP3ACOM_2__\d{8}T\d{6}_(\d{8})T\d{6}_\d{4}\.ZIP", "manifest_swarm_a_pod.json"),
    "swarm_density_pod": (r"SW_OPER_DNSAPOD_2__(\d{8})T\d{6}_\d{8}T\d{6}_\d{4}\.ZIP",
                          "manifest_dnsapod.json"),
    "sme": (r"SME_(\d{8})\.csv", "manifest_sme.json"),
}
HALF_YEAR = re.compile(r"(sym_h|ae)_(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})\.csv")


def phase7_storms(source: Path = SOURCE) -> list[dict]:
    """Output: Phase 2 storms in [2014-07-01, 2023-07-01) from the source SYM-H files."""
    sym_h = {}
    for path in sorted((source / "geomagnetic").glob("sym_h_*.csv")):
        sym_h.update((t, v) for t, v, _ in geomagnetic_rows(path, (utc_us(FIRST_DAY), utc_us(STOP_DAY))))
    return storm_events(sym_h, utc_us(FIRST_DAY), utc_us(STOP_DAY))


def copy_file(source: Path, target: Path) -> None:
    """Copy one file; an existing target must already be identical."""
    if target.exists():
        if sha256_file(target) != sha256_file(source):
            raise ValueError(f"Target differs from source: {target}")
        return
    shutil.copy2(source, target)


def daily_files(folder: Path, pattern: str, days: set[date]) -> dict[date, Path]:
    """Output: the latest-version file of each needed day; error if a day has none."""
    chosen = {}
    for path in sorted(folder.iterdir()):
        match = re.fullmatch(pattern, path.name)
        if match:
            day = date(int(match[1][:4]), int(match[1][4:6]), int(match[1][6:]))
            if day in days:
                chosen[day] = path  # sorted names: the higher version comes last
    missing = sorted(days - set(chosen))
    if missing:
        raise ValueError(f"{folder.name}: {len(missing)} days missing, first {missing[0]}")
    return chosen


def write_sme_manifest(folder: Path) -> None:
    """Write the Phase 0 SME manifest form: {files: [{file_name, row_count, sha256}]}."""
    files = [{"file_name": p.name, "row_count": sum(1 for _ in p.open()) - 1, "downloaded_at_utc": None,
              "sha256": sha256_file(p)} for p in sorted(folder.glob("SME_*.csv"))]
    manifest = {"source": "copied from science_project_3y_12y/phases/phase0/data/raw/sme",
                "collection": "SuperMAG SME", "requested_indices": ["sme", "num"], "time_system": "UTC",
                "files": files}
    (folder / "manifest_sme.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def copy_sources(source: Path = SOURCE, output: Path = OUTPUT) -> dict:
    """Copy every needed raw file and write the manifests. Output: counts for the run log."""
    events = phase7_storms(source)
    ranges = segments(events)
    days = set(segment_days(ranges))
    for folder, (pattern, manifest) in DAILY.items():
        (output / folder).mkdir(parents=True, exist_ok=True)
        for path in daily_files(source / folder, pattern, days).values():
            copy_file(path, output / folder / path.name)
        if folder == "sme":
            write_sme_manifest(output / folder)
        else:
            write_inventory_manifest(output / folder, ["*.ZIP"], manifest)
    geomagnetic = output / "geomagnetic"
    geomagnetic.mkdir(parents=True, exist_ok=True)
    for path in sorted((source / "geomagnetic").glob("*.csv")):
        match = HALF_YEAR.fullmatch(path.name)
        if match and any(date.fromisoformat(match[2]) < stop and first <= date.fromisoformat(match[3])
                         for first, stop in ranges):
            copy_file(path, geomagnetic / path.name)
    copy_file(source / "geomagnetic" / GFZ_AP, geomagnetic / GFZ_AP)
    write_inventory_manifest(geomagnetic, ["*.csv", GFZ_AP], "manifest_geomagnetic.json")
    (output / "space_weather").mkdir(parents=True, exist_ok=True)
    copy_file(source / "space_weather" / "SW-All.csv", output / "space_weather" / "SW-All.csv")
    write_inventory_manifest(output / "space_weather", ["SW-All.csv"], "manifest_space_weather.json")
    return {"storms": len(events), "segments": len(ranges), "days": len(days)}


if __name__ == "__main__":
    print(copy_sources())
