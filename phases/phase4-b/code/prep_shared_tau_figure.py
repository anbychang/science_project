"""Plot how the Phase 4 B score changes with tau, and mark the fixed Phase 4 tau."""

import sqlite3
from contextlib import closing
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter

from phases.phase4.code.prep_storm_fit import TAU_HOURS


DATA_DIR = Path("phases/phase4-b/data/sqlite")
OUTPUT = Path("phases/phase4-b/figures/shared_tau_rmse.png")


def load_scores(database_name: str, table_name: str) -> list[tuple[float, float]]:
    """Input: Phase 4 B SQLite name and table. Output: [(tau h, event-equal log RMSE)]."""
    source = DATA_DIR / database_name
    uri = f"file:{source.resolve().as_posix()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as database:
        return database.execute(f"""
            SELECT tau_hours, event_equal_rmse_log_density
            FROM {table_name} ORDER BY tau_hours
        """).fetchall()


def main() -> None:
    """Input: Phase 4 B tau-grid SQLite. Output: one-panel RMSE PNG under figures/."""
    scores = load_scores("swarm_a_phase4_b_tau_grid.sqlite", "shared_tau_grid")
    if len(scores) != 61:
        raise ValueError("Expected 61 tau candidates, 0.25 h apart.")
    best = min(scores, key=lambda row: row[1])
    fixed = next(row for row in scores if abs(row[0] - TAU_HOURS) < 1e-9)

    plt.rcParams.update({"font.size": 11, "axes.spines.top": False,
                         "axes.spines.right": False})
    figure, axis = plt.subplots(figsize=(8, 4.6), layout="constrained")
    tau, rmse = zip(*scores)
    axis.plot(tau, rmse, color="#2067a7", linewidth=1.8)
    axis.scatter(tau, rmse, color="#2067a7", s=14, zorder=3)
    axis.scatter([fixed[0]], [fixed[1]], color="#c44e25", s=64, zorder=5)
    axis.axvline(fixed[0], color="#c44e25", linewidth=1, linestyle="--", alpha=0.75)
    axis.set_title("Sensitivity: 0 to 15 h, 0.25 h apart", loc="left", fontweight="bold")
    axis.set_xlabel("Shared tau (hours)")
    axis.set_ylabel("Event-equal log-density RMSE")
    axis.grid(color="#d8dfe5", linewidth=0.7, alpha=0.75)
    axis.text(0.97, 0.94, f"used (Phase 4): {fixed[0]:.2f} h, RMSE {fixed[1]:.6f}\n"
              f"grid minimum: {best[0]:.2f} h, RMSE {best[1]:.6f}",
              transform=axis.transAxes, ha="right", va="top",
              bbox={"facecolor": "white", "edgecolor": "#d8dfe5", "alpha": 0.95})
    axis.set_xlim(0, 15)
    axis.yaxis.set_major_formatter(FormatStrFormatter("%.4f"))
    figure.suptitle("Phase 4 B: shared tau fixed at 4.75 h", fontsize=15, fontweight="bold")
    figure.supxlabel("Each candidate refits 25 event R values and one shared G; in-sample score.",
                     fontsize=9, color="#4c5661")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(OUTPUT, dpi=180, facecolor="white")
    plt.close(figure)
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    main()
