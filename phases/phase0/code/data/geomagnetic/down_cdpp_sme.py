"""Download daily SuperMAG SME from the CNES/CDPP-AMDA HAPI mirror, for days SuperMAG itself lacks.

Run from the project root: python -B -m phases.phase0.code.data.geomagnetic.down_cdpp_sme [FIRST_DAY LAST_DAY]
CDPP gives SME only; it has no station count.
"""

import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from time import sleep
from urllib.parse import urlencode
from urllib.request import urlopen

from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase0.code.data.project_range import LAST_DAY, SME_CDPP_FIRST_DAY
from phases.phase0.code.data.write_raw_file import write_file

API_URL = "https://amda.irap.omp.eu/service/hapi/data"
DATASET = "ground-based-sme"
OUTPUT_FOLDER = Path("phases/phase0/data/raw/sme_cdpp")
MANIFEST_NAME = "manifest_sme_cdpp.json"
MAX_ATTEMPTS = 3


def day_url(day: date) -> str:
    """Input: UTC day. Output: HAPI CSV URL for its 1440 minutes (time,sme; no header)."""
    query = urlencode({"id": DATASET, "parameters": "sme", "format": "csv",
                       "time.min": f"{day}T00:00:00Z", "time.max": f"{day}T23:59:30Z"})
    return f"{API_URL}?{query}"


def row_count(payload: bytes) -> int:
    """Input: one day of HAPI CSV. Output: 1440, or ValueError."""
    lines = payload.decode("utf-8").splitlines()
    if len(lines) != 1440:
        raise ValueError(f"CDPP SME day has {len(lines)} rows, not 1440.")
    return len(lines)


def download_range(first_day: date, last_day: date, output_folder: Path = OUTPUT_FOLDER) -> Path:
    """Input: inclusive UTC days and folder. Output: manifest path; one CSV per day."""
    output_folder.mkdir(parents=True, exist_ok=True)
    files = []
    for offset in range((last_day - first_day).days + 1):
        day = first_day + timedelta(days=offset)
        path = output_folder / f"SME_{day:%Y%m%d}.csv"
        for attempt in range(MAX_ATTEMPTS):
            try:
                with urlopen(day_url(day), timeout=60) as response:
                    payload = response.read()
                count = row_count(payload)
                break
            except (OSError, ValueError):
                if attempt + 1 == MAX_ATTEMPTS:
                    raise
                sleep(5)
        write_file(path, payload)
        files.append({"file_name": path.name, "row_count": count,
                      "downloaded_at_utc": datetime.now(timezone.utc).isoformat(), "sha256": sha256_file(path)})
    manifest = {"source": API_URL, "dataset": DATASET, "provider": "CNES/CDPP-AMDA",
                "collection": "SuperMAG SME", "parameters": ["sme"], "fill_value": "-1e31",
                "time_system": "UTC", "files": files}
    manifest_path = output_folder / MANIFEST_NAME
    write_file(manifest_path, (json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    return manifest_path


def main() -> None:
    """Input: optional FIRST_DAY LAST_DAY. Output: CDPP SME files and manifest."""
    arguments = sys.argv[1:]
    if len(arguments) not in (0, 2):
        raise SystemExit("Usage: python -m phases.phase0.code.data.geomagnetic.down_cdpp_sme [FIRST_DAY LAST_DAY]")
    first, last = (date.fromisoformat(a) for a in arguments) if arguments else (SME_CDPP_FIRST_DAY, LAST_DAY)
    print(download_range(first, last))


if __name__ == "__main__":
    main()
