"""Download raw F10.7 and Ap data."""

from pathlib import Path
from os import replace
from urllib.request import urlretrieve

SOURCE_URL = "https://celestrak.org/SpaceData/SW-All.csv"
DEFAULT_FILE = Path("phases/phase0/data/raw/space_weather/SW-All.csv")


def download_space_weather(file_path=DEFAULT_FILE):
    """Input: file path
    Output: existing or newly downloaded raw CSV path"""
    file_path = Path(file_path)

    if file_path.exists():
        return file_path

    file_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = file_path.with_name(file_path.name + ".part")
    try:
        urlretrieve(SOURCE_URL, temporary_path)
        if temporary_path.stat().st_size == 0:
            raise ValueError("Downloaded space-weather file is empty.")
        replace(temporary_path, file_path)
    finally:
        temporary_path.unlink(missing_ok=True)
    return file_path
