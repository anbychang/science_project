"""Phase 2-6 methods with frozen parameters, on one gap-free minute clock (one Phase 7 segment).

Each step calls the Phase 2-6 calculation functions. Only the time range differs: the upstream
build scripts fix the three-year range, so the orchestration is repeated here.
"""

import math
from dataclasses import dataclass

import numpy as np
from astropy import units as u
from astropy.coordinates import EarthLocation

from phases.phase0.code.calculation.density.calc_msis_density import calculate_msis_density
from phases.phase2.code.calc_storm_window import FETCH_AFTER_US, FETCH_BEFORE_US, storm_window
from phases.phase2.code.calc_symh_storm_events import find_local_minima, merge_minima
from phases.phase3.code.calc_quiet_period import QUIET_AP
from phases.phase3.code.calc_sme_filter_and_orbit_average import sme_response
from phases.phase4.code.calc_orbit_average import orbit_mean, orbit_support_ending_at
from phases.phase5.code.calc_r_history import ORBIT_STEP, History, kalman_levels
from phases.phase5.code.calc_storm_score import CUTOFF_US
from phases.phase5.code.prep_orbit_r import orbit_log_r
from phases.phase6.code.calc_decay import (blocks, complete_orbits, cumulative_kernel,
                                           orbit_scores)

MINUTE_US = 60_000_000


@dataclass(frozen=True)
class Frozen:
    """Parameters fixed by Phase 4-6 on the three-year data."""
    gain_per_nt: float
    tau_hours: float
    kalman_q_per_day: float
    kalman_r: float
    b_eff_m2_kg: float
    ridge: object  # callable: feature matrix -> Ridge correction to ln R_near


def ridge_model(x: np.ndarray, y: np.ndarray, alpha: float):
    """Phase 5 Ridge (same as prep_r_history.ridge_fit): standardized, unpenalized intercept,
    missing features become the training median."""
    center = np.nanmedian(x, axis=0)
    z0 = np.where(np.isfinite(x), x, center)
    mu, sd = z0.mean(axis=0), z0.std(axis=0)
    sd[sd == 0] = 1
    z = (z0 - mu) / sd
    coef = np.linalg.solve(z.T @ z + alpha * np.eye(z.shape[1]), z.T @ (y - y.mean()))
    return lambda nx: y.mean() + ((np.where(np.isfinite(nx), nx, center) - mu) / sd) @ coef


def quiet_msis(m: dict) -> np.ndarray:
    """Phase 3 quiet MSIS (ap = QUIET_AP for all seven ap inputs) at each minute with an ITRF
    position and positive F10.7; NaN elsewhere. Same rule as prep_quiet_baseline."""
    quiet = np.full(len(m["time_us"]), np.nan)
    ok = (m["pod_frame"] == "ITRF") & np.all(np.isfinite(m["xyz"]), axis=1) & (m["f107"] > 0) & (m["f107a"] > 0)
    index = np.flatnonzero(ok)
    if not len(index):
        return quiet
    lon, lat, height = EarthLocation.from_geocentric(*m["xyz"][index].T, unit=u.m).to_geodetic("WGS84")
    height = height.to_value(u.m)
    good = np.isfinite(height) & (height > 0)
    index, lon, lat, height = index[good], lon.deg[good], lat.deg[good], height[good]
    samples = [{"time_us": int(m["time_us"][i]), "longitude_deg": a, "latitude_deg": b, "altitude_m": c}
               for i, a, b, c in zip(index, lon, lat, height)]
    drivers = [{"f107_sfu": float(m["f107"][i]), "f107a_sfu": float(m["f107a"][i]), "ap_values": [QUIET_AP] * 7}
               for i in index]
    quiet[index] = calculate_msis_density(samples, drivers)
    return quiet


def storms_in_clock(m: dict) -> list[dict]:
    """Phase 2 events on this clock, each with its window [start, end) or None if incomplete."""
    rows = ((int(t), None if math.isnan(v) else float(v), None, None) for t, v in zip(m["time_us"], m["sym_h"]))
    events = merge_minima(find_local_minima(rows))[1]
    t = m["time_us"]
    for event in events:
        t0 = event["t0_time_us"]
        part = slice(np.searchsorted(t, t0 - FETCH_BEFORE_US), np.searchsorted(t, t0 + FETCH_AFTER_US, "right"))
        window_rows = ({"minute_time_us": int(a), "usable": int(b), "u_rad": None if math.isnan(c) else float(c)}
                       for a, b, c in zip(t[part], m["usable"][part], m["u_rad"][part]))
        event["window"] = storm_window(window_rows, t0)
    return events


def ridge_features(m: dict, quiet: np.ndarray, h: np.ndarray, cuts: np.ndarray, frozen: Frozen) -> np.ndarray:
    """Phase 5 features at each cutoff minute index. The Kalman filter starts at the clock start."""
    log_r, quiet_orbit = orbit_log_r(m["u"], m["pairs"], m["rho_l2"], quiet, h, frozen.gain_per_nt)
    history = History(m["pairs"], m["rho_l2"], quiet, h, log_r, quiet_orbit, m["f107"], m["sme"],
                      frozen.gain_per_nt)
    obs = np.flatnonzero(np.isfinite(history.quiet_r))
    obs = obs[obs % ORBIT_STEP == 0]
    levels = kalman_levels(obs, history.log_r[obs], frozen.kalman_q_per_day, frozen.kalman_r, cuts)
    return np.array([history.features(int(c), lv) for c, lv in zip(cuts, levels)])


def storm_decay(m: dict, quiet: np.ndarray, h: np.ndarray, window: tuple[int, int], log_r_est: float,
                frozen: Frozen) -> dict:
    """Phase 4 one-orbit means on the window minutes, then Phase 6 total-decay errors of M0 and Ridge.
    Also returns the per-orbit scores and the window minutes (SYM-H, one-orbit densities) for figures."""
    t = m["time_us"]
    lo, hi = np.searchsorted(t, window[0]), np.searchsorted(t, window[1])
    w = np.arange(lo, hi)
    pairs = m["pairs_raw"][w]
    support = orbit_support_ending_at(np.unwrap(m["u_rad"][w]), pairs)
    means = [orbit_mean(v, pairs, support) for v in (h[w], m["rho_l2"][w], quiet[w], m["rho_msis"][w])]
    valid = support["valid"] & np.all(np.isfinite(means), axis=0)
    h_orbit, _, quiet_orbit, msis_orbit = (v[valid] for v in means)
    minute = w[valid]
    pod_ok = (m["usable"] == 1) & np.isfinite(m["a"]) & np.isfinite(m["u_rad"])
    keep = pod_ok[minute]
    minute, a = minute[keep], m["a"][minute[keep]]
    block = blocks(minute)
    density = {"m0": msis_orbit[keep],
               "ridge": quiet_orbit[keep] * np.exp(log_r_est + frozen.gain_per_nt * h_orbit[keep])}
    predicted = {k: -frozen.b_eff_m2_kg * cumulative_kernel(v, a, block) for k, v in density.items()}
    ws = w[pod_ok[w]]
    scores = orbit_scores(complete_orbits(ws, m["u_rad"][ws], m["a"][ws]), minute, block, predicted)
    ridge_all = quiet[w] * np.nan
    ridge_all[valid] = quiet_orbit * np.exp(log_r_est + frozen.gain_per_nt * h_orbit)
    l2_all, msis_all = (np.where(valid, v, np.nan) for v in (means[1], means[3]))
    window_minutes = [(int(t[i]), float(m["sym_h"][i]), float(l2_all[j]), float(msis_all[j]), float(ridge_all[j]))
                      for j, i in enumerate(w)]
    orbits = [(int(t[e0]), int(t[e1]), float(a1), float(d), float(p["m0"] - d), float(p["ridge"] - d))
              for e0, e1, a1, d, p in scores]
    return {"orbit_count": len(scores), "observed_delta_a_m": float(sum(d for *_, d, _ in scores)),
            **{f"{k}_error_m": float(sum(p[k] - d for *_, d, p in scores)) for k in ("m0", "ridge")},
            "orbits": orbits, "window_minutes": window_minutes}


def segment_results(m: dict, frozen: Frozen, quiet: np.ndarray | None = None) -> list[dict]:
    """All Phase 2 storms on one clock. Output: one dict per storm; `reason` is set when it is dropped.
    `quiet` can pass a precomputed quiet MSIS array for the same clock."""
    quiet = quiet_msis(m) if quiet is None else quiet
    h = sme_response(m["sme"], frozen.tau_hours)
    events = storms_in_clock(m)
    cuts = np.searchsorted(m["time_us"], [e["t0_time_us"] - CUTOFF_US for e in events])
    features = ridge_features(m, quiet, h, cuts, frozen) if events else np.empty((0, 0))
    results = []
    for event, x in zip(events, features):
        row = {"storm_id": event["storm_id"], "t0_time_us": event["t0_time_us"], "symh_min_nt": event["symh_min_nt"]}
        if event["window"] is None:
            results.append({**row, "reason": "no complete Phase 2 window"})
            continue
        row["window_start_time_us"], row["window_end_time_us"] = event["window"]
        row["log_r_near"], row["log_r_est"] = float(x[0]), float(x[0] + frozen.ridge(x[None, :])[0])
        if not math.isfinite(row["log_r_est"]):
            results.append({**row, "reason": "no quiet block before the cutoff (R_near missing)"})
            continue
        row.update(storm_decay(m, quiet, h, event["window"], row["log_r_est"], frozen))
        if row["orbit_count"] == 0:
            row["reason"] = "no complete orbit pair"
        results.append(row)
    return results
