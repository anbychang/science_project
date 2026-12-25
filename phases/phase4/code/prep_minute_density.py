"""Fit one shared SME response time to the current Phase 3 minute densities."""

import argparse
import math
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file
from phases.phase1.code.minute_limits import check_minute_use
from phases.phase3.code.calc_sme_filter_and_orbit_average import filtered_sme


OUTPUT = Path("phases/phase4/data/sqlite/swarm_a_phase4_minute_density_2023_2026.sqlite")
METHOD = "phase4_shared_tau_minute"
# Expected Phase 1 and Phase 3 contracts; build checks them against the SQLite inputs.
PHASE1 = Path("phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite")
PHASE1_METHOD = "phase1_unified_paired_minutes_3y_v2"
PHASE3 = Path("phases/phase3/data/sqlite/swarm_a_phase3_minute_density_2023_2026.sqlite")
PHASE3_METHOD = "phase3_minute_pod_quiet_3y"
START_US, STOP_US = 1_688_169_600_000_000, 1_782_864_000_000_000
MINUTE_US = 60_000_000
EVENT_COUNT = 25
SME_REFERENCE_NT = 65.0
WARMUP_MINUTES = 3 * 1440
MAX_TAU_HOURS = 15
MAX_LOG_MULTIPLIER = math.log(np.nextafter(2.0, 0.0))


def minute_sme(db):
    """Read the complete Phase 1 clock and locate warmed, continuous SME segments."""
    # The SME filter only runs forward, and every storm window ends before 2026-04-30,
    # so the few-station SME at the end never reaches a storm minute.
    check_minute_use(("minute_time_us", "sme_nt"), START_US, STOP_US, allowed=("sme_few_stations",))
    rows = db.execute("""
        SELECT minute_time_us,sme_nt FROM p1.swarm_a_minute_features ORDER BY minute_time_us
    """)
    sme = np.empty((STOP_US - START_US) // MINUTE_US)
    count = 0
    for time_us, value in rows:
        if count >= len(sme) or time_us != START_US + count * MINUTE_US:
            raise ValueError("Phase 1 minute clock is incomplete.")
        sme[count] = np.nan if value is None else value
        count += 1
    if count != len(sme):
        raise ValueError("Phase 1 minute clock is incomplete.")
    starts_and_ends = np.flatnonzero(np.diff(np.r_[False, np.isfinite(sme), False]))
    segments = [(start, stop) for start, stop in zip(
        starts_and_ends[::2], starts_and_ends[1::2], strict=True,
    ) if stop - start > WARMUP_MINUTES]
    return sme, segments


def collect_minutes(db, segments):
    """Read every event minute and identify rows eligible to fit."""
    rows = db.execute("""
        SELECT storm_id,minute_time_us,rho_l2_kg_m3,rho_msis_quiet_kg_m3
        FROM p3.phase3_minute_density ORDER BY storm_id,minute_time_us
    """).fetchall()
    if not rows or any(not START_US <= t < STOP_US or t % MINUTE_US for _, t, _, _ in rows):
        raise ValueError("Phase 3 minute keys are empty or out of scope.")
    storm_names, storm_index = np.unique([row[0] for row in rows], return_inverse=True)
    if len(storm_names) != EVENT_COUNT:
        raise ValueError(f"Expected {EVENT_COUNT} Phase 3 storms.")
    clock = (np.array([row[1] for row in rows], dtype=np.int64) - START_US) // MINUTE_US
    observed, quiet = np.array([(row[2], row[3]) for row in rows], dtype=float).T
    for values in (observed, quiet):
        if np.any(~np.isnan(values) & (~np.isfinite(values) | (values <= 0))):
            raise ValueError("Nonpositive or invalid Phase 3 density.")
    ready = np.zeros(len(rows), dtype=bool)
    for start, stop in segments:
        ready |= (clock >= start + WARMUP_MINUTES) & (clock < stop)
    eligible = ready & np.isfinite(observed) & np.isfinite(quiet)
    return rows, storm_names, storm_index, clock, observed, quiet, eligible


def response_at_tau(sme, segments, clock, tau_hours):
    """Evaluate the continuous SME filter at the requested minute labels."""
    response = np.full(len(clock), np.nan)
    for start, stop in segments:
        matching = (clock >= start + WARMUP_MINUTES) & (clock < stop)
        if matching.any():
            filtered = filtered_sme(sme[start:stop], tau_hours)
            response[matching] = filtered[clock[matching] - start] - SME_REFERENCE_NT
    return response


def fit_gain(x_mean, y_mean, x_var, xy_cov):
    """Minimize the equal-storm squared loss with bounded storm offsets."""
    def gradient(gain):
        offset = y_mean - gain * x_mean
        excess = np.maximum(offset - MAX_LOG_MULTIPLIER, 0)
        return float(np.sum(gain * x_var - xy_cov - x_mean * excess))

    if gradient(0.0) >= 0:
        gain = 0.0
    else:
        upper = 0.001
        while gradient(upper) < 0 and upper < 1.0:
            upper *= 2
        gain = brentq(gradient, 0.0, upper, xtol=1e-15)
    offset = np.minimum(y_mean - gain * x_mean, MAX_LOG_MULTIPLIER)
    return gain, offset


def fit_tau_grid(sme, segments, clock, storm_index, observed, quiet, storm_count):
    """Search coarse and fine tau values with equal weight for each event."""
    counts = np.bincount(storm_index, minlength=storm_count)
    if not np.all(counts):
        raise ValueError("Each storm needs at least one fit minute.")
    y = np.log(observed / quiet)
    y_mean = np.bincount(storm_index, weights=y, minlength=storm_count) / counts
    y_centered = y - y_mean[storm_index]
    scores = {}

    def score(tau):
        x = response_at_tau(sme, segments, clock, tau)
        x_mean = np.bincount(storm_index, weights=x, minlength=storm_count) / counts
        x_centered = x - x_mean[storm_index]
        x_var = np.bincount(storm_index, weights=x_centered ** 2, minlength=storm_count) / counts
        xy_cov = np.bincount(storm_index, weights=x_centered * y_centered, minlength=storm_count) / counts
        gain, offsets = fit_gain(x_mean, y_mean, x_var, xy_cov)
        residual = y - offsets[storm_index] - gain * x
        event_mse = np.bincount(storm_index, weights=residual ** 2, minlength=storm_count) / counts
        return float(np.sqrt(event_mse.mean())), gain, offsets, event_mse

    for hundredths in range(0, MAX_TAU_HOURS * 100 + 1, 10):
        scores[hundredths] = score(hundredths / 100)
    coarse = min(scores, key=lambda key: (scores[key][0], key))
    for hundredths in range(max(0, coarse - 10), min(MAX_TAU_HOURS * 100, coarse + 10) + 1):
        if hundredths not in scores:
            scores[hundredths] = score(hundredths / 100)
    best = min(scores, key=lambda key: (scores[key][0], key))
    rmse, gain, offsets, event_mse = scores[best]
    if not math.isfinite(rmse) or gain <= 0:
        raise ValueError("The selected fit has an invalid score or nonpositive common gain.")
    return best / 100, gain, offsets, rmse, event_mse, counts, len(scores)


def write_fit(db, rows, storm_names, storm_index, observed, quiet, eligible, response, fit):
    """Save one minute result and one set of event factors in the same SQLite."""
    tau, gain, offsets, rmse, event_mse, counts, candidates = fit
    predicted = quiet * np.exp(offsets[storm_index] + gain * response)
    residual = np.full(len(rows), np.nan)
    residual[eligible] = np.log(observed[eligible] / predicted[eligible])
    measured_mse = np.bincount(storm_index[eligible], weights=residual[eligible] ** 2) / counts
    if not np.allclose(measured_mse, event_mse, rtol=1e-12, atol=1e-15):
        raise ValueError("Minute residuals do not reproduce the event fit scores.")
    if np.any(~np.isnan(predicted) & (~np.isfinite(predicted) | (predicted <= 0))):
        raise ValueError("Invalid fitted density.")
    db.executescript("""
        CREATE TABLE phase4_event_fit (
            storm_id TEXT PRIMARY KEY NOT NULL,
            density_multiplier REAL NOT NULL CHECK(density_multiplier > 0 AND density_multiplier < 2),
            fit_minute_count INTEGER NOT NULL CHECK(fit_minute_count > 0),
            rmse_log_density REAL NOT NULL
        ) WITHOUT ROWID;
        CREATE TABLE phase4_minute_density (
            storm_id TEXT NOT NULL REFERENCES phase4_event_fit(storm_id),
            minute_time_us INTEGER NOT NULL,
            sme_response_nt REAL,
            rho_phase4_kg_m3 REAL,
            residual_log_density REAL,
            PRIMARY KEY(storm_id,minute_time_us)
        ) WITHOUT ROWID;
        CREATE TABLE phase4_metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL);
    """)
    db.executemany("INSERT INTO phase4_event_fit VALUES (?,?,?,?)", (
        (str(storm), math.exp(offset), int(count), math.sqrt(mse))
        for storm, offset, count, mse in zip(storm_names, offsets, counts, event_mse, strict=True)
    ))
    db.executemany("INSERT INTO phase4_minute_density VALUES (?,?,?,?,?)", (
        (storm, minute, float(h), float(density), float(error))
        for (storm, minute, _, _), h, density, error in zip(
            rows, response, predicted, residual, strict=True,
        )
    ))
    return {
        "method": METHOD, "tau_hours": tau, "gain_per_nt": gain,
        "event_equal_rmse_log_density": rmse, "tau_candidates": candidates,
        "sme_reference_nt": SME_REFERENCE_NT, "sme_warmup_minutes": WARMUP_MINUTES,
        "fit_minutes": int(eligible.sum()), "predicted_minutes": int(np.isfinite(predicted).sum()),
    }


def build(output, phase1=PHASE1, phase3=PHASE3):
    """Publish a verified result without changing either minute input."""
    if output.exists():
        raise FileExistsError(output)
    sources = {"phase1": Path(phase1), "phase3": Path(phase3)}
    hashes = {name: sha256_file(path) for name, path in sources.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix=output.stem + ".", suffix=".building", dir=output.parent)
    os.close(handle)
    temporary = Path(name)
    try:
        with closing(sqlite3.connect(temporary, uri=True)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            for alias, path in (("p1", sources["phase1"]), ("p3", sources["phase3"])):
                db.execute(f"ATTACH DATABASE ? AS {alias}", (path.resolve().as_uri() + "?mode=ro",))
            p1 = dict(db.execute("SELECT name,value FROM p1.feature_metadata"))
            p3 = dict(db.execute("SELECT name,value FROM p3.phase3_metadata"))
            if (p1.get("method_version") != PHASE1_METHOD or p3.get("method_version") != PHASE3_METHOD
                    or p3.get("phase1_sha256") != hashes["phase1"]):
                raise ValueError("Phase 3 and the Phase 1 minute source do not match.")
            if (p3.get("sme_reference_nt") != str(SME_REFERENCE_NT)
                    or p3.get("sme_warmup_minutes_per_segment") != str(WARMUP_MINUTES)):
                raise ValueError("Phase 3 SME response parameters differ from Phase 4.")
            sme, segments = minute_sme(db)
            rows, storms, indices, clock, observed, quiet, eligible = collect_minutes(db, segments)
            fit = fit_tau_grid(sme, segments, clock[eligible], indices[eligible],
                               observed[eligible], quiet[eligible], len(storms))
            response = response_at_tau(sme, segments, clock, fit[0])
            metadata = write_fit(db, rows, storms, indices, observed, quiet, eligible, response, fit)
            metadata.update({name + "_sha256": digest for name, digest in hashes.items()})
            db.executemany("INSERT INTO phase4_metadata VALUES (?,?)", (
                (key, str(value)) for key, value in metadata.items()
            ))
            source_keys = "SELECT storm_id,minute_time_us FROM p3.phase3_minute_density"
            result_keys = "SELECT storm_id,minute_time_us FROM phase4_minute_density"
            for left, right in ((source_keys, result_keys), (result_keys, source_keys)):
                if db.execute(f"{left} EXCEPT {right} LIMIT 1").fetchone():
                    raise ValueError("Phase 4 minute keys differ from Phase 3.")
            if (db.execute("PRAGMA main.foreign_key_check").fetchone()
                    or db.execute("PRAGMA main.integrity_check").fetchone()[0] != "ok"):
                raise ValueError("Phase 4 SQLite integrity check failed.")
            db.commit()
        if any(sha256_file(path) != hashes[name] for name, path in sources.items()):
            raise ValueError("An input changed during the fit.")
        if os.name == "nt":
            temporary.rename(output)
        else:
            os.link(temporary, output)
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
