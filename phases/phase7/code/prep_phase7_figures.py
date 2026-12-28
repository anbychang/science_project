"""Draw one figure per Phase 7 storm: POD semi-major-axis drop against the M0 and Ridge predictions.

Run from the project root: python -B -m phases.phase7.code.prep_phase7_figures
Reads only the Phase 7 SQLite (storm_score, orbit_score). Writes PNG files to phases/phase7/figures.
"""

from contextlib import closing
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from phases.phase7.code.load_phase7_inputs import read_only  # noqa: E402
from phases.phase7.code.prep_phase7_scores import OUTPUT as SCORES  # noqa: E402

FIGURES = Path("phases/phase7/figures")
INK, GRID, MUTED = "#191919", "#e5e5e5", "#666666"
COLOR = {"POD": INK, "m0": "#257de0", "ridge": "#f47230"}  # same as the Phase 6 figures
LABEL = {"POD": "POD (observed)", "m0": "M0 (MSIS) prediction", "ridge": "Ridge prediction"}
DAY_US = 86_400e6


def storm_curves(db, storm_id: str) -> dict[str, np.ndarray]:
    """Output: orbit end times and cumulative delta a (m) of POD, M0 and Ridge, starting at 0."""
    rows = np.array(db.execute("SELECT orbit_end_time_us,observed_delta_a_m,m0_error_m,ridge_error_m"
                               " FROM orbit_score WHERE storm_id=? ORDER BY orbit_end_time_us",
                               (storm_id,)).fetchall(), dtype=float)
    observed = rows[:, 1]
    return {"time_us": rows[:, 0], "POD": np.cumsum(observed),
            "m0": np.cumsum(observed + rows[:, 2]), "ridge": np.cumsum(observed + rows[:, 3])}


def style(ax):
    ax.grid(color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=8)


def draw(ax, storm: dict, curves: dict, small: bool = False):
    days = (curves["time_us"] - storm["t0_time_us"]) / DAY_US
    for key in ("m0", "ridge"):
        ax.plot(days, curves[key], color=COLOR[key], linewidth=1.8, label=LABEL[key])
    ax.plot(days, curves["POD"], color=COLOR["POD"], linewidth=1.2, linestyle=":", marker="o",
            markersize=2 if small else 2.5, label=LABEL["POD"])
    ends = sorted(((curves[k][-1], k) for k in ("POD", "m0", "ridge")), reverse=True)
    span = max(max(np.max(curves[k]) for k in curves if k != "time_us") - min(e for e, _ in ends), 1.0)
    gap, placed = 0.06 * span, []
    for value, key in ends:  # top to bottom, pushed apart so the end labels do not overlap
        y = value if not placed or placed[-1] - value >= gap else placed[-1] - gap
        placed.append(y)
        ax.annotate(f"{value:.0f} m", (days[-1], value), xytext=(days[-1] + 0.08, y), textcoords="data",
                    fontsize=7 if small else 8, color=INK, va="center")
    ax.axvline(0, color=MUTED, linewidth=0.8, linestyle="--")
    note = (f"POD total {storm['observed_delta_a_m']:.1f} m\n"
            f"M0 error {storm['m0_error_m']:+.1f} m\nRidge error {storm['ridge_error_m']:+.1f} m")
    ax.text(0.02, 0.04, note, transform=ax.transAxes, fontsize=7 if small else 8, color=INK, va="bottom",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=GRID))
    ax.margins(x=0.08)
    style(ax)


def title(storm: dict) -> str:
    return f"{storm['storm_id']} ({storm['storm_set']}), SYM-H min {storm['symh_min_nt']:.0f} nT"


def build() -> list[Path]:
    FIGURES.mkdir(parents=True, exist_ok=True)
    with closing(read_only(SCORES)) as db:
        db.row_factory = __import__("sqlite3").Row
        storms = [dict(r) for r in db.execute("SELECT * FROM storm_score WHERE scored=1 ORDER BY t0_time_us")]
        curves = {s["storm_id"]: storm_curves(db, s["storm_id"]) for s in storms}
    paths = []
    for s in storms:
        fig, ax = plt.subplots(figsize=(7, 4.2), dpi=150)
        draw(ax, s, curves[s["storm_id"]])
        ax.set_title(title(s), fontsize=10, color=INK)
        ax.set_xlabel("Days from the SYM-H minimum", fontsize=9)
        ax.set_ylabel("Cumulative semi-major-axis change (m)", fontsize=9)
        ax.legend(loc="upper right", fontsize=8, frameon=False)
        fig.tight_layout()
        path = FIGURES / f"phase7_decay_{s['storm_id']}.png"
        fig.savefig(path)
        plt.close(fig)
        paths.append(path)
    cols = min(3, len(storms))
    rows = -(-len(storms) // cols)
    fig, axes = plt.subplots(rows, cols, figsize=(5 * cols, 3.6 * rows), dpi=130, squeeze=False)
    for ax, s in zip(axes.flat, storms):
        draw(ax, s, curves[s["storm_id"]], small=True)
        ax.set_title(title(s), fontsize=8, color=INK)
    for ax in axes.flat[len(storms):]:
        ax.set_visible(False)
    for ax in axes[-1]:
        ax.set_xlabel("Days from the SYM-H minimum", fontsize=8)
    for ax in axes[:, 0]:
        ax.set_ylabel("Δa (m)", fontsize=8)
    handles = [plt.Line2D([], [], color=COLOR[k], linewidth=2, linestyle=":" if k == "POD" else "-",
                          marker="o" if k == "POD" else None, markersize=3) for k in ("POD", "m0", "ridge")]
    fig.legend(handles, [LABEL[k] for k in ("POD", "m0", "ridge")], loc="upper center", ncol=3, frameon=False,
               fontsize=9, bbox_to_anchor=(0.5, 0.995))
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    path = FIGURES / "phase7_decay_all_storms.png"
    fig.savefig(path)
    plt.close(fig)
    return paths + [path]


if __name__ == "__main__":
    for p in build():
        print(p)
