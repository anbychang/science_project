"""Fit one shared gain and one multiplier per storm to one-orbit means of observed and quiet density."""

import argparse
import math
import os
import sqlite3
import tempfile
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase1.code.minute_limits import LIMITS, check_minute_use
from phases.phase3.code.calc_sme_filter_and_orbit_average import (
    SME_REFERENCE_NT, WARMUP_MINUTES, sme_response,
)
from phases.phase4.code.calc_orbit_average import (
    MIN_PAIRED_COVERAGE, orbit_mean, orbit_support_ending_at,
)


OUTPUT = Path("phases/phase4/data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite")
METHOD = "phase4_storm_fit_3y"
# Expected Phase 1 and Phase 3 contracts; build checks them against the SQLite inputs.
PHASE1 = Path("phases/phase1/data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite")
PHASE1_METHOD = "phase1_unified_paired_minutes_3y_v2"
PHASE3 = Path("phases/phase3/data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite")
PHASE3_METHOD = "phase3_quiet_baseline_3y"
START_US, STOP_US = 1_688_169_600_000_000, 1_782_864_000_000_000  # three years; Phase 1 holds more
MINUTE_US = 60_000_000
EVENT_COUNT = 25
TAU_HOURS = 4.75
# SME from 2026-04-30 uses few stations, so it is treated as missing, as in Phase 3.
SME_STOP_US = next(limit.start_us for limit in LIMITS if limit.name == "sme_few_stations")


def minute_sme(db):
    """Read the complete Phase 1 SME clock; few-station SME becomes NaN."""
    check_minute_use(("minute_time_us", "sme_nt"), START_US, STOP_US, allowed=("sme_few_stations",))
    rows = db.execute("""
        SELECT minute_time_us,sme_nt FROM p1.swarm_a_minute_features
        WHERE minute_time_us >= ? AND minute_time_us < ? ORDER BY minute_time_us
    """, (START_US, STOP_US))
    sme = np.empty((STOP_US - START_US) // MINUTE_US)
    count = 0
    for time_us, value in rows:
        if count >= len(sme) or time_us != START_US + count * MINUTE_US:
            raise ValueError("Phase 1 minute clock is incomplete.")
        sme[count] = np.nan if value is None else value
        count += 1
    if count != len(sme):
        raise ValueError("Phase 1 minute clock is incomplete.")
    sme[(SME_STOP_US - START_US) // MINUTE_US:] = np.nan
    return sme


@dataclass(frozen=True)
class StormWindow:
    """One storm's consecutive minutes, their orbit windows and minute densities."""

    storm_id: str
    time_us: np.ndarray
    minute_index: np.ndarray
    pair_count: np.ndarray
    support: dict
    rho_l2_kg_m3: np.ndarray
    rho_msis_quiet_kg_m3: np.ndarray
    rho_msis_kg_m3: np.ndarray

    def orbit_mean(self, minute_values: np.ndarray) -> np.ndarray:
        """Return the one-orbit mean that ends at each minute; NaN where the window is invalid."""
        return orbit_mean(minute_values, self.pair_count, self.support)


def read_storm_windows(db):
    """Read each storm's minutes, unwrap the orbit angle and build its one-orbit windows."""
    check_minute_use(("minute_time_us", "u_rad", "paired_sample_count", "rho_l2_kg_m3",
                      "rho_msis_kg_m3"), START_US, STOP_US)
    rows = db.execute("""
        SELECT q.storm_id,q.minute_time_us,p.u_rad,p.paired_sample_count,p.rho_l2_kg_m3,
               q.rho_msis_quiet_kg_m3,p.rho_msis_kg_m3
        FROM p3.quiet_density q JOIN p1.swarm_a_minute_features p USING(minute_time_us)
        ORDER BY q.storm_id,q.minute_time_us
    """).fetchall()
    if not rows or any(not START_US <= row[1] < STOP_US or row[1] % MINUTE_US for row in rows):
        raise ValueError("Phase 3 minute keys are empty or out of scope.")
    grouped = {}
    for row in rows:
        grouped.setdefault(row[0], []).append(row[1:])
    if len(grouped) != EVENT_COUNT:
        raise ValueError(f"Expected {EVENT_COUNT} Phase 3 storms.")
    windows = []
    for storm_id, storm_rows in grouped.items():
        values = np.array(storm_rows, dtype=float)
        time_us = np.array([row[0] for row in storm_rows], dtype=np.int64)
        if np.any(np.diff(time_us) != MINUTE_US):
            raise ValueError(f"Storm minutes are not consecutive: {storm_id}")
        densities = values[:, 3:6]
        if np.any(~np.isnan(densities) & (~np.isfinite(densities) | (densities <= 0))):
            raise ValueError(f"Nonpositive or invalid density: {storm_id}")
        pair_count = values[:, 2].astype(np.int16)
        windows.append(StormWindow(
            storm_id=storm_id, time_us=time_us, minute_index=(time_us - START_US) // MINUTE_US,
            pair_count=pair_count, support=orbit_support_ending_at(np.unwrap(values[:, 1]), pair_count),
            rho_l2_kg_m3=densities[:, 0], rho_msis_quiet_kg_m3=densities[:, 1],
            rho_msis_kg_m3=densities[:, 2],
        ))
    return windows


def orbit_minutes(windows, response_by_minute):
    """Return the orbit-mean SME response and densities on every minute with a valid window.
    A window is valid with the three fit means (H, L2, quiet); the full-MSIS mean may be NaN."""
    names, index, time_us, response, observed, quiet, full_msis = [], [], [], [], [], [], []
    for number, window in enumerate(windows):
        means = [window.orbit_mean(values) for values in (
            response_by_minute[window.minute_index], window.rho_l2_kg_m3,
            window.rho_msis_quiet_kg_m3, window.rho_msis_kg_m3)]
        valid = window.support["valid"] & np.all(np.isfinite(means[:3]), axis=0)
        names.append(window.storm_id)
        index.append(np.full(int(valid.sum()), number))
        time_us.append(window.time_us[valid])
        for target, mean in zip((response, observed, quiet, full_msis), means, strict=True):
            target.append(mean[valid])
    return (np.array(names), *(np.concatenate(part) for part in (
        index, time_us, response, observed, quiet, full_msis)))


def fit_shared_gain(response, storm_index, observed, quiet, storm_count):
    """Fit one gain and one multiplier per storm, with equal weight for each storm."""
    counts = np.bincount(storm_index, minlength=storm_count)
    if not np.all(counts):
        raise ValueError("Each storm needs at least one fit minute.")
    if not np.all(np.isfinite(response)):
        raise ValueError("Every fit minute needs a warmed SME response.")
    y, x = np.log(observed / quiet), response
    y_mean = np.bincount(storm_index, weights=y, minlength=storm_count) / counts
    x_mean = np.bincount(storm_index, weights=x, minlength=storm_count) / counts
    x_centered = x - x_mean[storm_index]
    x_var = np.bincount(storm_index, weights=x_centered ** 2, minlength=storm_count) / counts
    xy_cov = np.bincount(storm_index, weights=x_centered * (y - y_mean[storm_index]),
                         minlength=storm_count) / counts
    # Each storm's offset is its mean y - G * mean x, so G is the pooled slope
    # sum(cov) / sum(var); every storm has equal weight.
    gain = float(xy_cov.sum() / x_var.sum())
    offsets = y_mean - gain * x_mean
    residual = y - offsets[storm_index] - gain * x
    event_mse = np.bincount(storm_index, weights=residual ** 2, minlength=storm_count) / counts
    rmse = float(np.sqrt(event_mse.mean()))
    if not math.isfinite(rmse) or gain <= 0:
        raise ValueError("The fit has an invalid score or nonpositive common gain.")
    return gain, offsets, rmse, event_mse, counts


def write_storm_fit(db, storm_names, eligible, fit):
    """Save one row per storm and return the metadata."""
    gain, offsets, rmse, event_mse, counts = fit
    db.executescript("""
        CREATE TABLE storm_fit (
            storm_id TEXT PRIMARY KEY NOT NULL,
            density_multiplier REAL NOT NULL CHECK(density_multiplier > 0),
            fit_minute_count INTEGER NOT NULL CHECK(fit_minute_count > 0),
            rmse_log_density REAL NOT NULL
        ) WITHOUT ROWID;
        CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL);
    """)
    db.executemany("INSERT INTO storm_fit VALUES (?,?,?,?)", (
        (str(storm), math.exp(offset), int(count), math.sqrt(mse))
        for storm, offset, count, mse in zip(storm_names, offsets, counts, event_mse, strict=True)
    ))
    return {
        "method_version": METHOD, "tau_hours": TAU_HOURS, "gain_per_nt": gain,
        "event_equal_rmse_log_density": rmse,
        "sme_reference_nt": SME_REFERENCE_NT, "sme_warmup_minutes": WARMUP_MINUTES,
        "fit_minutes": int(eligible.sum()),
        "orbit_window": "u in (u_end - 2*pi, u_end], labeled at the end minute; pair-weighted",
        "orbit_min_paired_coverage": MIN_PAIRED_COVERAGE,
    }


def write_storm_minutes(db, storm_names, indices, time_us, columns):
    """Save the one-orbit means that the fit used, one row per storm minute."""
    db.execute("""
        CREATE TABLE storm_orbit_minute (
            storm_id TEXT NOT NULL,
            minute_time_us INTEGER NOT NULL,
            h_orbit_nt REAL NOT NULL,
            rho_l2_orbit_kg_m3 REAL NOT NULL CHECK(rho_l2_orbit_kg_m3 > 0),
            rho_msis_quiet_orbit_kg_m3 REAL NOT NULL CHECK(rho_msis_quiet_orbit_kg_m3 > 0),
            rho_msis_orbit_kg_m3 REAL CHECK(rho_msis_orbit_kg_m3 IS NULL OR rho_msis_orbit_kg_m3 > 0),
            PRIMARY KEY (storm_id, minute_time_us)
        ) WITHOUT ROWID
    """)
    db.executemany("INSERT INTO storm_orbit_minute VALUES (?,?,?,?,?,?)", (
        (str(storm_names[index]), int(time), *(float(value) if np.isfinite(value) else None for value in row))
        for index, time, *row in zip(indices, time_us, *columns, strict=True)
    ))


def build(output, phase1=PHASE1, phase3=PHASE3):
    """Replace the output with a verified result without changing either minute input."""
    sources = {"phase1": Path(phase1), "phase3": Path(phase3)}
    if any(Path(output).resolve() == path.resolve() for path in sources.values()):
        raise ValueError("Output would replace its source.")
    hashes = {name: sha256_file(path) for name, path in sources.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix=output.stem + ".", suffix=".building", dir=output.parent)
    os.close(handle)
    temporary = Path(name)
    try:
        with closing(sqlite3.connect(temporary, uri=True)) as db:
            for alias, path in (("p1", sources["phase1"]), ("p3", sources["phase3"])):
                db.execute(f"ATTACH DATABASE ? AS {alias}", (path.resolve().as_uri() + "?mode=ro",))
            p1 = dict(db.execute("SELECT name,value FROM p1.feature_metadata"))
            p3 = dict(db.execute("SELECT name,value FROM p3.analysis_metadata"))
            if (p1.get("method_version") != PHASE1_METHOD or p3.get("method_version") != PHASE3_METHOD
                    or p3.get("phase1_sha256") != hashes["phase1"]
                    or float(p3.get("sme_reference_nt", "nan")) != SME_REFERENCE_NT):
                raise ValueError("Phase 3 and the Phase 1 minute source do not match.")
            response_by_minute = sme_response(minute_sme(db), TAU_HOURS)
            storms, indices, time_us, response, observed, quiet, full_msis = orbit_minutes(
                read_storm_windows(db), response_by_minute)
            fit = fit_shared_gain(response, indices, observed, quiet, len(storms))
            metadata = write_storm_fit(db, storms, np.ones(len(indices), dtype=bool), fit)
            write_storm_minutes(db, storms, indices, time_us, (response, observed, quiet, full_msis))
            metadata.update({name + "_sha256": digest for name, digest in hashes.items()})
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", (
                (key, str(value)) for key, value in metadata.items()
            ))
            source_storms = "SELECT DISTINCT storm_id FROM p3.quiet_density"
            for left, right in ((source_storms, "SELECT storm_id FROM storm_fit"),
                                ("SELECT storm_id FROM storm_fit", source_storms)):
                if db.execute(f"{left} EXCEPT {right} LIMIT 1").fetchone():
                    raise ValueError("Phase 4 storms differ from Phase 3.")
            if db.execute("PRAGMA main.integrity_check").fetchone()[0] != "ok":
                raise ValueError("Phase 4 SQLite integrity check failed.")
            db.commit()
        if any(sha256_file(path) != hashes[name] for name, path in sources.items()):
            raise ValueError("An input changed during the fit.")
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--phase1", type=Path, default=PHASE1)
    parser.add_argument("--phase3", type=Path, default=PHASE3)
    args = parser.parse_args()
    print(build(args.output, args.phase1, args.phase3))


if __name__ == "__main__":
    main()
