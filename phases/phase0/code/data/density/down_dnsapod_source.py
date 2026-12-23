"""Select and download Swarm-A DNSAPOD ZIP sources from ESA."""

import hashlib
import json
import os
import re
from pathlib import Path
from shutil import copyfileobj
from time import sleep
from urllib.parse import quote
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile


SOURCE_FOLDER = "swarm/Level2daily/Entire_mission_data/DNS/POD/Sat_A"
SOURCE_SERVER = "https://swarm-diss.eo.esa.int/"
SOURCE_NAME = re.compile(
    r"SW_OPER_DNSAPOD_2__(\d{8})T\d{6}_\d{8}T\d{6}_(\d{4})\.ZIP"
)
OUTPUT_FOLDER = Path("phases/phase0/data/raw/swarm_density_pod")
MAX_DOWNLOAD_ATTEMPTS = 3


def list_pod_source_files() -> list[dict]:
    """Input: ESA POD directory. Output: source file records from ESA listing."""
    list_url = f"{SOURCE_SERVER}?do=list&maxfiles=10000&file={quote(SOURCE_FOLDER)}"
    with urlopen(list_url, timeout=60) as response:
        return json.load(response)["results"]


def select_source_files(source_files: list[dict], days: set[str]) -> list[dict]:
    """Input: ESA records and required UTC days. Output: latest DNSAPOD ZIP per day."""
    latest_by_day = {}
    for source_file in source_files:
        match = SOURCE_NAME.fullmatch(source_file["name"])
        if match is None or match[1] not in days:
            continue
        previous = latest_by_day.get(match[1])
        if previous is None or match[2] > SOURCE_NAME.fullmatch(previous["name"])[2]:
            latest_by_day[match[1]] = source_file
    missing_days = days - latest_by_day.keys()
    if missing_days:
        raise ValueError(f"ESA has no DNSAPOD ZIP for {sorted(missing_days)}")
    return [latest_by_day[day] for day in sorted(days)]


def verify_zip(path: Path, expected_size: int) -> None:
    """Input: local ZIP path and ESA byte count. Output: valid ZIP or ValueError."""
    if path.stat().st_size != expected_size:
        raise ValueError(f"Wrong byte count: {path}")
    try:
        with ZipFile(path) as archive:
            if not archive.namelist() or archive.testzip() is not None:
                raise ValueError(f"Invalid ZIP contents: {path}")
    except BadZipFile as error:
        raise ValueError(f"Invalid ZIP: {path}") from error


def download_source_file(source_file: dict, output_folder: Path) -> Path:
    """Input: one ESA DNSAPOD record and output folder. Output: verified local ZIP."""
    output_path = output_folder / source_file["name"]
    if output_path.exists():
        verify_zip(output_path, source_file["size"])
        return output_path

    download_url = f"{SOURCE_SERVER}?do=download&file={quote(source_file['path'])}"
    partial_path = output_folder / f"{source_file['name']}.part"
    for attempt in range(MAX_DOWNLOAD_ATTEMPTS):
        try:
            with urlopen(download_url, timeout=90) as response:
                with partial_path.open("wb") as output:
                    copyfileobj(response, output)
            verify_zip(partial_path, source_file["size"])
            os.replace(partial_path, output_path)
            return output_path
        except (OSError, ValueError):
            partial_path.unlink(missing_ok=True)
            if attempt + 1 == MAX_DOWNLOAD_ATTEMPTS:
                raise
            sleep(2)
    raise AssertionError("Unreachable download retry state.")


def sha256_file(path: Path) -> str:
    """Input: local file path. Output: SHA-256 hex digest."""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()
