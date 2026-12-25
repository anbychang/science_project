"""Fit the four Phase 4 A models (A to D) to the orbit-phase density of the 25 storms."""

import math
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import numpy as np

from calc_trial4_joint_fit import (
    MAX_R_VALUE,
    EventFitData,
    FitResult,
    FitState,
    fit_variable_tau,
    initial_state,
    model_score,
    shared_tau_at_fixed_r,
    tau_grid_hours,
    update_gain_at_fixed_r,
    update_offsets_and_gain,
)
from load_orbit_phase_inputs import load_orbit_phase_inputs, phase_response


FIT_OUTPUT = Path("phases/phase4-a/data/sqlite/swarm_a_phase4_a_storm_tau.sqlite")
SHARED_TAU_MODELS = ("A_phase3_baseline", "B_free_r")


def prepare_events() -> tuple[list, list[EventFitData]]:
    """Input: Phase 1 and Phase 3 SQLite. Output: [storm phase data], [event data with 0.1-hour H grid]."""
    sme, storms = load_orbit_phase_inputs()
    grid = tau_grid_hours()
    response_grids = [np.empty((len(grid), int(storm.valid.sum()))) for storm in storms]
    for tau_index, tau_hours in enumerate(grid):
        for response_grid, response in zip(
            response_grids, phase_response(sme, storms, float(tau_hours)), strict=True
        ):
            response_grid[tau_index] = response
    events = [
        EventFitData(storm_id=storm.storm_id, log_density_anomaly=storm.log_density_anomaly,
                     r_rq=storm.r_quiet, h_tau_grid_nt=response_grid)
        for storm, response_grid in zip(storms, response_grids, strict=True)
    ]
    if not all(np.isfinite(grid_values).all() for grid_values in response_grids):
        raise ValueError("Every valid phase minute needs a warmed SME response.")
    return storms, events


def fit_models(events: list[EventFitData]) -> dict[str, FitResult]:
    """Input: [event fit data]. Output: {model name: fit result}."""
    baseline = shared_tau_at_fixed_r(events)
    gain_per_nt = baseline.gain_per_nt
    offsets = update_offsets_and_gain(events, baseline)
    tau_fixed_r = fit_variable_tau(events, initial_state(events, gain_per_nt),
                                    update_gain_at_fixed_r)
    joint = fit_variable_tau(events, initial_state(events, gain_per_nt),
                             update_offsets_and_gain)
    return {
        "A_phase3_baseline": FitResult(baseline, [], True),
        "B_free_r": FitResult(offsets, [{"iteration": 1,
                                          "gain_per_nt": offsets.gain_per_nt,
                                          "changed_tau_count": 0}], True),
        "C_free_tau": tau_fixed_r,
        "D_free_r_tau": joint,
    }


def tau_range_within_one_percent(event: EventFitData, log_r: float,
                                 gain_per_nt: float) -> tuple[float, float]:
    """Input: event data, fitted log R and G. Output: tau range within 1% loss."""
    residual = event.log_density_anomaly - log_r - gain_per_nt * event.h_tau_grid_nt
    loss = np.mean(residual * residual, axis=1)
    accepted = tau_grid_hours()[loss <= float(np.min(loss)) * 1.01]
    return float(accepted[0]), float(accepted[-1])


def event_rows(events: list[EventFitData], fits: dict[str, FitResult]) -> list[dict]:
    """Input: [event fit data], {model: fit result}. Output: per-event result rows."""
    rows = []
    grid = tau_grid_hours()
    for model_name, result in fits.items():
        state = result.state
        for event, log_r, tau_index in zip(
            events, state.log_r_by_event, state.tau_index_by_event, strict=True
        ):
            r_fit = math.exp(log_r)
            tau_hours = float(grid[tau_index])
            if model_name in SHARED_TAU_MODELS:
                tau_low, tau_high = tau_hours, tau_hours
            else:
                tau_low, tau_high = tau_range_within_one_percent(
                    event, log_r, state.gain_per_nt
                )
            rows.append({
                "model": model_name,
                "storm_id": event.storm_id,
                "r_rq": event.r_rq,
                "r_fit": r_fit,
                "r_fit_over_r_rq": r_fit / event.r_rq,
                "r_fit_near_upper_bound": int(r_fit >= MAX_R_VALUE * 0.99),
                "tau_hours": tau_hours,
                "tau_within_1pct_low_hours": tau_low,
                "tau_within_1pct_high_hours": tau_high,
            })
    return rows


def model_rows(events: list[EventFitData], fits: dict[str, FitResult]) -> list[dict]:
    """Input: [event fit data], {model: fit result}. Output: model comparison rows."""
    rows = []
    for model_name, result in fits.items():
        rows.append({
            "model": model_name,
            "converged": int(result.converged),
            "outer_iterations": len(result.iteration_rows),
            "gain_per_nt": result.state.gain_per_nt,
            **model_score(events, result.state),
        })
    return rows


def iteration_rows(fits: dict[str, FitResult]) -> list[dict]:
    """Input: {model: fit result}. Output: joint-fit iteration rows."""
    return [
        {"model": model_name, **row}
        for model_name, result in fits.items()
        for row in result.iteration_rows
    ]


def save_fit_tables(models: list[dict], events: list[dict], iterations: list[dict]) -> None:
    """Input: model, event, and iteration rows. Output: atomic fit-parameter SQLite."""
    FIT_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary_name = tempfile.mkstemp(
        prefix="trial4_joint_fit_tau15.", suffix=".building", dir=FIT_OUTPUT.parent
    )
    os.close(handle)
    temporary = Path(temporary_name)
    try:
        with closing(sqlite3.connect(temporary)) as database:
            database.executescript("""
                CREATE TABLE trial4_joint_fit_models (
                    model TEXT PRIMARY KEY,
                    converged INTEGER NOT NULL,
                    outer_iterations INTEGER NOT NULL,
                    gain_per_nt REAL NOT NULL,
                    event_equal_mse_log_density REAL NOT NULL,
                    event_equal_rmse_log_density REAL NOT NULL
                );
                CREATE TABLE trial4_joint_fit_events (
                    model TEXT NOT NULL,
                    storm_id TEXT NOT NULL,
                    r_rq REAL NOT NULL,
                    r_fit REAL NOT NULL,
                    r_fit_over_r_rq REAL NOT NULL,
                    r_fit_near_upper_bound INTEGER NOT NULL,
                    tau_hours REAL NOT NULL,
                    tau_within_1pct_low_hours REAL NOT NULL,
                    tau_within_1pct_high_hours REAL NOT NULL,
                    PRIMARY KEY (model,storm_id)
                );
                CREATE TABLE trial4_joint_fit_iterations (
                    model TEXT NOT NULL,
                    iteration INTEGER NOT NULL,
                    gain_per_nt REAL NOT NULL,
                    changed_tau_count INTEGER NOT NULL,
                    PRIMARY KEY (model,iteration)
                );
            """)
            database.executemany(
                "INSERT INTO trial4_joint_fit_models VALUES (?,?,?,?,?,?)",
                ((row["model"], row["converged"], row["outer_iterations"],
                  row["gain_per_nt"], row["event_equal_mse_log_density"],
                  row["event_equal_rmse_log_density"])
                 for row in models),
            )
            database.executemany(
                "INSERT INTO trial4_joint_fit_events VALUES (?,?,?,?,?,?,?,?,?)",
                ((row["model"], row["storm_id"], row["r_rq"], row["r_fit"],
                  row["r_fit_over_r_rq"], row["r_fit_near_upper_bound"],
                  row["tau_hours"], row["tau_within_1pct_low_hours"],
                  row["tau_within_1pct_high_hours"])
                 for row in events),
            )
            database.executemany(
                "INSERT INTO trial4_joint_fit_iterations VALUES (?,?,?,?)",
                ((row["model"], row["iteration"], row["gain_per_nt"],
                  row["changed_tau_count"])
                 for row in iterations),
            )
            database.commit()
            if database.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Trial4 joint-fit SQLite integrity check failed.")
        os.replace(temporary, FIT_OUTPUT)
    finally:
        temporary.unlink(missing_ok=True)


def validate_fits(events: list[EventFitData], fits: dict[str, FitResult]) -> None:
    """Input: [event fit data], {model: fit result}. Output: raises on invalid fit."""
    if set(fits) != {"A_phase3_baseline", "B_free_r", "C_free_tau", "D_free_r_tau"}:
        raise ValueError("Joint fit did not produce all four planned models.")
    for result in fits.values():
        state = result.state
        r_values = np.exp(state.log_r_by_event)
        if (not np.isfinite(r_values).all() or np.any(r_values <= 0)
                or np.any(r_values >= MAX_R_VALUE) or state.gain_per_nt <= 0):
            raise ValueError("Joint fit produced invalid R or G.")
    if len(events) != 25:
        raise ValueError("Joint fit event count changed.")


def main() -> None:
    """Input: Phase 1 and Phase 3 SQLite. Output: Phase 4 A fit-parameter SQLite."""
    _, events = prepare_events()
    fits = fit_models(events)
    validate_fits(events, fits)
    models = model_rows(events, fits)
    save_fit_tables(models, event_rows(events, fits), iteration_rows(fits))
    score = next(row for row in models
                 if row["model"] == "D_free_r_tau")
    print("Saved Trial4 joint fit: "
          f"RMSE={score['event_equal_rmse_log_density']:.6f}, "
          f"G={score['gain_per_nt']:.9f}")



def model_a_curves() -> tuple[list, dict[str, dict]]:
    """Input: Phase 1 and 3 SQLite and the fit SQLite. Output: storms, {storm_id: model A H and density}."""
    uri = f"file:{FIT_OUTPUT.resolve().as_posix()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as database:
        gain, = database.execute(
            "SELECT gain_per_nt FROM trial4_joint_fit_models WHERE model='A_phase3_baseline'"
        ).fetchone()
        tau_hours = {tau for tau, in database.execute(
            "SELECT tau_hours FROM trial4_joint_fit_events WHERE model='A_phase3_baseline'")}
    if len(tau_hours) != 1:
        raise ValueError("Model A must use one shared tau.")
    sme, storms = load_orbit_phase_inputs()
    responses = phase_response(sme, storms, tau_hours.pop())
    return storms, {
        storm.storm_id: {"h_phase_nt": response,
                         "rho_model_a_kg_m3": storm.rho_msis_quiet_phase_kg_m3 * storm.r_quiet
                         * np.exp(gain * response)}
        for storm, response in zip(storms, responses, strict=True)
    }

if __name__ == "__main__":
    main()
