"""Create per-storm residual panels of the observed density against model A."""

import math
import sqlite3
from contextlib import closing
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from prep_trial4_joint_fit import model_a_curves


OUTPUT = Path("phases/phase4-a/data/sqlite/swarm_a_phase4_a_storm_tau.sqlite")
FIGURE = Path("phases/phase4-a/figures/trial4_25storm_residual_panels.png")
PLOT_STEP_MINUTES = 30
MICROSECONDS_PER_DAY = 86_400_000_000
BACKGROUND_RATIO_LIMIT = 1.10
RESPONSE_CORRELATION_LIMIT = 0.30


def load_event_series() -> dict[str, dict[str, np.ndarray]]:
    """Input: Phase 1, 3 and Phase 4 A SQLite. Output: {storm_id: model A residual series}."""
    storms, model_a = model_a_curves()
    return {
        storm.storm_id: {
            "time_us": storm.valid_time_us,
            "t0_time_us": np.full(int(storm.valid.sum()), storm.t0_time_us, dtype=np.int64),
            "h_phase_nt": model_a[storm.storm_id]["h_phase_nt"],
            "residual_ln": np.log(storm.rho_l2_phase_kg_m3
                                  / model_a[storm.storm_id]["rho_model_a_kg_m3"]),
        }
        for storm in storms
    }


def summarize_event(storm_id: str, series: dict[str, np.ndarray]) -> dict:
    """Input: storm ID and residual series. Output: one screening summary row."""
    response_nt = series["h_phase_nt"]
    residual_ln = series["residual_ln"]
    centered_response = response_nt - np.mean(response_nt)
    centered_residual = residual_ln - np.mean(residual_ln)
    response_sum_squares = float(centered_response @ centered_response)
    residual_sum_squares = float(centered_residual @ centered_residual)
    if response_sum_squares == 0 or residual_sum_squares == 0:
        raise ValueError(f"No within-storm variation for {storm_id}.")
    mean_residual_ln = float(np.mean(residual_ln))
    residual_correlation = float(
        (centered_response @ centered_residual)
        / math.sqrt(response_sum_squares * residual_sum_squares)
    )
    residual_slope_per_nt = float(
        (centered_response @ centered_residual) / response_sum_squares
    )
    flags = []
    if abs(mean_residual_ln) >= math.log(BACKGROUND_RATIO_LIMIT):
        flags.append("background_offset")
    if abs(residual_correlation) >= RESPONSE_CORRELATION_LIMIT:
        flags.append("response_shape")
    return {
        "storm_id": storm_id,
        "valid_phase_minutes": len(residual_ln),
        "mean_residual_ln": mean_residual_ln,
        "geometric_l2_over_m1": math.exp(mean_residual_ln),
        "residual_slope_per_nt": residual_slope_per_nt,
        "residual_h_correlation": residual_correlation,
        "screening_flags": "+".join(flags) if flags else "none",
    }


def save_summary(rows: list[dict]) -> None:
    """Input: [storm screening row]. Output: Trial4 residual-screen SQLite table."""
    if not OUTPUT.exists():
        raise FileNotFoundError(f"Missing Trial4 SQLite: {OUTPUT}")
    with closing(sqlite3.connect(OUTPUT)) as database:
        existing = database.execute("""
            SELECT 1 FROM sqlite_master
            WHERE type='table' AND name='trial4_25storm_residual_screen'
        """).fetchone()
        if existing:
            raise FileExistsError("Trial4 residual-screen table already exists.")
        database.execute("""
            CREATE TABLE trial4_25storm_residual_screen (
                storm_id TEXT PRIMARY KEY,
                valid_phase_minutes INTEGER NOT NULL,
                mean_residual_ln REAL NOT NULL,
                geometric_l2_over_m1 REAL NOT NULL,
                residual_slope_per_nt REAL NOT NULL,
                residual_h_correlation REAL NOT NULL,
                screening_flags TEXT NOT NULL
            )
        """)
        database.executemany(
            "INSERT INTO trial4_25storm_residual_screen VALUES (?,?,?,?,?,?,?)",
            ((row["storm_id"], row["valid_phase_minutes"], row["mean_residual_ln"],
              row["geometric_l2_over_m1"], row["residual_slope_per_nt"],
              row["residual_h_correlation"], row["screening_flags"])
             for row in rows),
        )
        database.commit()
        if database.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Trial4 residual-screen SQLite integrity check failed.")


def draw_panels(events: dict[str, dict[str, np.ndarray]], rows: list[dict]) -> None:
    """Input: {storm_id: series} and screening rows. Output: 25 residual panels PNG."""
    row_by_storm = {row["storm_id"]: row for row in rows}
    figure, axes = plt.subplots(5, 5, figsize=(19, 16), sharex=True,
                                constrained_layout=True)
    for panel_index, (axis, storm_id) in enumerate(
        zip(axes.flat, events, strict=True)
    ):
        series = events[storm_id]
        summary = row_by_storm[storm_id]
        selected = slice(None, None, PLOT_STEP_MINUTES)
        days_from_t0 = (
            (series["time_us"] - series["t0_time_us"])
            / MICROSECONDS_PER_DAY
        )
        axis.plot(days_from_t0[selected], series["residual_ln"][selected],
                  color="#111827", linewidth=0.8, label="ln(L2 / model A)")
        axis.axhline(0, color="#9ca3af", linewidth=0.6)
        axis.axhline(summary["mean_residual_ln"], color="#dc2626",
                     linewidth=0.8, linestyle="--", label="storm mean")
        axis.axvline(0, color="#9ca3af", linewidth=0.6, linestyle="--")
        response_axis = axis.twinx()
        response_axis.plot(days_from_t0[selected],
                           series["h_phase_nt"][selected] / 1000,
                           color="#2563eb", linewidth=0.7, alpha=0.8,
                           label="H / 1000 nT")
        response_axis.tick_params(axis="y", labelcolor="#2563eb", labelsize=7)
        if panel_index % 5 == 4:
            response_axis.set_ylabel("H (1000 nT)", color="#2563eb")
        axis.set_title(
            f"{storm_id[1:9]}  {summary['screening_flags']}", fontsize=8
        )
        axis.grid(alpha=0.15)
    for axis in axes[-1]:
        axis.set_xlabel("Days from t0")
    for axis in axes[:, 0]:
        axis.set_ylabel("ln(L2 / model A)")
    figure.suptitle(
        "Model A residual (black), storm mean (red), H (blue)",
        fontsize=13,
    )
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(FIGURE, dpi=180)
    plt.close(figure)


def main() -> None:
    """Input: Phase 1, 3 and Phase 4 A SQLite. Output: residual-screen table and PNG."""
    events = load_event_series()
    rows = [summarize_event(storm_id, series)
            for storm_id, series in events.items()]
    if sum(row["valid_phase_minutes"] for row in rows) != 214_907:
        raise ValueError("Residual screening lost valid phase minutes.")
    save_summary(rows)
    draw_panels(events, rows)
    print(f"Saved residual screens for {len(rows)} storms")


if __name__ == "__main__":
    main()
