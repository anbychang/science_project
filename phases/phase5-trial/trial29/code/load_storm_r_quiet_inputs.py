"""Read the three-year inputs and select quiet windows for the saved Ridge research."""

import json
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from phases.phase0.code.data.geomagnetic.down_gfz_ap import validate_ap
from phases.phase3.code.calc_sme_filter_and_orbit_average import filtered_sme


AP_SOURCE = Path("phases/phase0/data/raw/geomagnetic/gfz_ap_2023-06-28_2026-06-30.json")
SOURCE = Path("phases/phase2/data/sqlite/swarm_a_phase2_sme_p2_2_v2.sqlite")
FIRST_DAY = date(2023, 7, 1)
LAST_DAY = date(2026, 6, 30)
FIRST_TIME = datetime(2023, 7, 1, tzinfo=timezone.utc)
LAST_TIME = datetime(2026, 7, 1, tzinfo=timezone.utc)
FIRST_MINUTE_US = int(FIRST_TIME.timestamp() * 1_000_000)
EXPECTED_MINUTES = int((LAST_TIME - FIRST_TIME).total_seconds() // 60)
MINUTE_US = 60_000_000
MINUTES_PER_AP_SLOT = 180
SME_REFERENCE_NT = 65.0
NEAR_ZERO_NT = 25.0
MIN_RUN_MINUTES = 90
WARMUP_MINUTES = 3 * 1440


def read_ap_minutes(path: Path) -> tuple[np.ndarray, datetime]:
    """Input: definitive GFZ JSON covering [FIRST_DAY, LAST_DAY]. Output: [one ap per minute], first UTC time.
    The file may start earlier; only the slots from FIRST_DAY to LAST_DAY are used."""
    payload = path.read_bytes()
    source = json.loads(payload)
    file_days = [datetime.fromisoformat(source["datetime"][i].replace("Z", "+00:00")).date() for i in (0, -1)]
    validate_ap(payload, *file_days)
    start = (FIRST_DAY - file_days[0]).days * 8
    stop = start + ((LAST_DAY - FIRST_DAY).days + 1) * 8
    if start < 0 or stop > len(source["ap"]):
        raise ValueError("GFZ ap file does not cover the Phase 5 V2 days.")
    first_time = datetime.fromisoformat(source["datetime"][start].replace("Z", "+00:00"))
    values = np.asarray(source["ap"][start:stop], dtype=float)
    return np.repeat(values, MINUTES_PER_AP_SLOT), first_time


def read_source(path: Path) -> tuple[np.ndarray, list[tuple[str, int]]]:
    """Input: frozen P2.2 SQLite. Output: [1-minute SME], [(storm_id, t0_us)]."""
    uri = f"file:{path.resolve().as_posix()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as database:
        count, first, last = database.execute(
            "SELECT COUNT(*), MIN(time_us), MAX(time_us) FROM geomag_1min_v2"
        ).fetchone()
        if (count, first, last) != (
            EXPECTED_MINUTES,
            int(FIRST_TIME.timestamp() * 1_000_000),
            int((LAST_TIME - timedelta(minutes=1)).timestamp() * 1_000_000),
        ):
            raise ValueError("P2.2 SME minute grid is incomplete.")
        sme = np.fromiter(
            (float(value) if valid else np.nan for value, valid in database.execute(
                "SELECT sme_nt, sme_valid FROM geomag_1min_v2 ORDER BY time_us"
            )),
            dtype=float,
            count=EXPECTED_MINUTES,
        )
        events = database.execute(
            "SELECT storm_id, t0_time_us FROM storm_event_v2 ORDER BY t0_time_us"
        ).fetchall()
    if len(events) != 25:
        raise ValueError(f"Expected 25 events, found {len(events)}.")
    return sme, events


def source_symh_and_extrema(events: list[tuple[str, int]], size: int) -> tuple:
    """Input: events, minute count. Output: [SYM-H], {storm_id: (first, last) indices}."""
    uri = f"file:{SOURCE.resolve().as_posix()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as database:
        symh = np.fromiter(
            (float(value) if value is not None else np.nan
             for (value,) in database.execute(
                 "SELECT symh_nt FROM geomag_1min_v2 ORDER BY time_us")),
            dtype=float, count=size,
        )
        extrema = {}
        for storm_id, _ in events:
            first_us, last_us = database.execute(
                "SELECT MIN(minimum_time_us), MAX(minimum_time_us) "
                "FROM storm_minimum_v2 WHERE storm_id=?", (storm_id,),
            ).fetchone()
            extrema[storm_id] = ((first_us - FIRST_MINUTE_US) // MINUTE_US,
                                 (last_us - FIRST_MINUTE_US) // MINUTE_US)
    return symh, extrema


def near_zero_runs(sme: np.ndarray, ap: np.ndarray) -> list[tuple[int, int]]:
    """Input: [valid 1-minute SME], [ap]. Output: [(start, end) quiet runs]."""
    eligible = (ap <= 4) & (sme <= 100)
    eligible[:WARMUP_MINUTES] = False
    for tau_hours in np.arange(0, 10.00001, 0.25):
        response = filtered_sme(sme, float(tau_hours)) - SME_REFERENCE_NT
        eligible &= abs(response) <= NEAR_ZERO_NT
    edges = np.diff(np.r_[False, eligible, False].astype(int))
    starts = np.flatnonzero(edges == 1)
    ends = np.flatnonzero(edges == -1)
    return [(int(start), int(end)) for start, end in zip(starts, ends)
            if end - start >= MIN_RUN_MINUTES]


def nearest_pre_runs(events: list[tuple[str, int]], runs: list[tuple[int, int]],
                     first_minima: dict) -> dict[str, tuple[int, int]]:
    """Input: [events], [runs], {storm: minimum bounds}. Output: {storm: run}."""
    return {
        storm_id: max((run for run in runs if run[1] <= first_minima[storm_id][0]),
                      key=lambda run: run[1])
        for storm_id, _ in events
    }
