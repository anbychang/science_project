"""Draw L2, M0, model A, and model D for the 25 storms."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from prep_trial4_joint_fit import model_a_curves


PHASE4 = Path("phases/phase4-a/data/sqlite/swarm_a_phase4_a_storm_tau.sqlite")
FIGURE = Path("phases/phase4-a/figures/phase4_model_comparison_25storm.png")
EXPECTED_STORM_COUNT = 25
EXPECTED_MINUTE_COUNT = 214_912
MICROSECONDS_PER_DAY = 86_400_000_000
PLOT_STEP_MINUTES = 30


@dataclass(frozen=True)
class ComparisonSeries:
    """Input: one storm's aligned density arrays. Output: one four-curve plot series."""

    storm_id: str
    t0_time_us: int
    time_us: np.ndarray
    rho_l2_orbit_kg_m3: np.ndarray
    rho_m0_kg_m3: np.ndarray
    rho_model_a_kg_m3: np.ndarray
    rho_model_d_kg_m3: np.ndarray


def read_phase4_rows() -> dict[str, list[tuple]]:
    """Input: read-only Phase 4 A SQLite. Output: {storm_id: model D rows}."""
    uri = f"file:{PHASE4.resolve().as_posix()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as database:
        rows = database.execute("""
            SELECT storm_id,time_us,rho_trial4_joint_orbit_kg_m3
            FROM trial4_joint_fit_minute ORDER BY storm_id,time_us
        """).fetchall()
    grouped: dict[str, list[tuple]] = {}
    for storm_id, time_us, density in rows:
        grouped.setdefault(storm_id, []).append((time_us, density))
    if len(grouped) != EXPECTED_STORM_COUNT or len(rows) != EXPECTED_MINUTE_COUNT:
        raise ValueError("Phase 4 comparison input has unexpected storm or minute count.")
    return grouped


def build_comparison_series() -> list[ComparisonSeries]:
    """Input: Phase 1, 3 and 4 SQLite and the Phase 4 A SQLite. Output: [aligned plot series]."""
    storms, model_a = model_a_curves()
    model_d_by_storm = read_phase4_rows()
    if {storm.storm_id for storm in storms} != set(model_d_by_storm):
        raise ValueError("Model A and model D storm IDs differ.")
    series = []
    for storm in storms:
        model_d_rows = model_d_by_storm[storm.storm_id]
        model_d_times = np.array([row[0] for row in model_d_rows], dtype=np.int64)
        if not np.array_equal(storm.valid_time_us, model_d_times):
            raise ValueError(f"Model A and model D time keys differ: {storm.storm_id}")
        series.append(ComparisonSeries(
            storm_id=storm.storm_id,
            t0_time_us=storm.t0_time_us,
            time_us=model_d_times,
            rho_l2_orbit_kg_m3=storm.rho_l2_orbit_kg_m3,
            rho_m0_kg_m3=storm.rho_msis_orbit_kg_m3,
            rho_model_a_kg_m3=model_a[storm.storm_id]["rho_model_a_kg_m3"],
            rho_model_d_kg_m3=np.array([row[1] for row in model_d_rows], dtype=float),
        ))
    return series


def draw_comparison(series: list[ComparisonSeries]) -> None:
    """Input: [four-curve plot series]. Output: saved 25-storm PNG comparison."""
    figure, axes = plt.subplots(5, 5, figsize=(19, 16), sharex=True,
                                constrained_layout=True)
    curves = (
        ("Swarm-A L2 observation", "#111827", "rho_l2_orbit_kg_m3"),
        ("M0 full MSIS", "#64748b", "rho_m0_kg_m3"),
        ("Model A", "#d97706", "rho_model_a_kg_m3"),
        ("Model D", "#2563eb", "rho_model_d_kg_m3"),
    )
    for axis, storm in zip(axes.flat, series, strict=True):
        selected = slice(None, None, PLOT_STEP_MINUTES)
        days_from_t0 = (storm.time_us - storm.t0_time_us) / MICROSECONDS_PER_DAY
        for label, color, attribute in curves:
            axis.plot(days_from_t0[selected], getattr(storm, attribute)[selected] * 1e12,
                      color=color, label=label, linewidth=0.8)
        axis.axvline(0, color="#9ca3af", linewidth=0.6, linestyle="--")
        axis.set_title(storm.storm_id[1:9], fontsize=8)
        axis.grid(alpha=0.15)
    for axis in axes[-1]:
        axis.set_xlabel("Days from t0")
    for axis in axes[:, 0]:
        axis.set_ylabel("Density (1e-12 kg/m3)")
    axes[0, 0].legend(fontsize=7)
    figure.suptitle("L2 observation, M0, model A, and model D")
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(FIGURE, dpi=180)
    plt.close(figure)


def main() -> None:
    """Input: Phase 1, 3, 4 and Phase 4 A SQLite. Output: four-curve comparison PNG."""
    series = build_comparison_series()
    draw_comparison(series)
    print(f"Saved four-curve comparison for {len(series)} storms")


if __name__ == "__main__":
    main()
