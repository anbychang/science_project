"""Draw the four Phase 6 report figures from the Phase 6 SQLite files and the Phase 1, 4 inputs.

Run from the project root with: python -B phases/phase6/code/prep_figures.py
"""

import os
import sys
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from phases.phase6.code.calc_decay import block_starts, blocks, cumulative_kernel  # noqa: E402
from phases.phase6.code.load_phase6_inputs import (START_US, MINUTE_US, minute_index, read_only,  # noqa: E402
                                                   read_phase1, read_storms)
from phases.phase6.code.prep_beff import L2_SAMPLES  # noqa: E402
from phases.phase6.code.prep_storm_decay import BEFF, OUTPUT as DECAY  # noqa: E402

FIGURES = Path("phases/phase6/figures")
INK, GRID, MUTED = "#191919", "#e5e5e5", "#666666"
COLOR = {"POD": INK, "L2": INK, "m0": "#257de0", "ridge": "#f47230"}  # validated default slots 1 and 2
LABEL = {"POD": "POD", "L2": "L2", "m0": "M0 (MSIS)", "ridge": "Phase 5 Ridge"}


def style(ax):
    ax.grid(color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=7)


def days(time_us, t0_us):
    return (np.asarray(time_us, dtype=float) - t0_us) / 86_400e6


def t0_us(storm_id: str) -> int:
    return int(datetime.strptime(storm_id[1:], "%Y%m%dT%H%M").replace(tzinfo=timezone.utc).timestamp()) * 1_000_000


def beff_scatter(b_eff: float):
    x = read_phase1(("minute_time_us", "usable", "mean_semi_major_axis_m", "rho_l2_kg_m3", "l2_sample_count"))
    keep = (x[:, 1] == 1) & np.isfinite(x[:, 2]) & np.isfinite(x[:, 3]) & (x[:, 4] == L2_SAMPLES)
    a, rho = x[keep, 2], x[keep, 3]
    block = blocks(minute_index(x[keep, 0]))
    kernel = cumulative_kernel(rho, a, block)
    drop = -(a - a[block_starts(block)])
    pick = np.random.default_rng(0).choice(len(a), 20_000, replace=False)
    fig, ax = plt.subplots(figsize=(6, 4.2), dpi=150)
    ax.scatter(kernel[pick] / 1e3, drop[pick] / 1e3, s=2, color=COLOR["m0"], alpha=0.35, linewidths=0,
               label="Minutes (random 20,000)")
    line = np.array([0, kernel.max()])
    ax.plot(line / 1e3, b_eff * line / 1e3, color=INK, linewidth=2, label=f"B_eff = {b_eff:.5f} m²/kg")
    ax.set_xlabel("Density integral K from block start (10³ kg/m)", fontsize=8)
    ax.set_ylabel("POD drop of a from block start (km)", fontsize=8)
    ax.legend(fontsize=7, frameon=False)
    style(ax)
    fig.tight_layout()
    fig.savefig(FIGURES / "phase6_1_beff_fit_scatter.png")
    plt.close(fig)


def storm_grid(title: str, ylabel: str, draw, name: str, keys):
    storms = read_storms()["storms"]
    fig, axes = plt.subplots(5, 5, figsize=(15, 12), dpi=120, sharex=True)
    for ax, (storm_id, s) in zip(axes.flat, storms.items()):
        draw(ax, storm_id, s)
        ax.set_title(storm_id, fontsize=8, color=INK)
        style(ax)
    for ax in axes[-1]:
        ax.set_xlabel("Days from t0", fontsize=8)
    for ax in axes[:, 0]:
        ax.set_ylabel(ylabel, fontsize=8)
    handles = [plt.Line2D([], [], color=COLOR[k], linewidth=2, linestyle=":" if k == "POD" else "-",
                          marker="o" if k == "POD" else None, markersize=3) for k in keys]
    fig.legend(handles, [LABEL[k] for k in keys], loc="upper center", bbox_to_anchor=(0.5, 0.975), ncol=len(keys), frameon=False,
               fontsize=9)
    fig.suptitle(title, y=0.995, fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(FIGURES / name)
    plt.close(fig)


def decay_time(db):
    def draw(ax, storm_id, s):
        t0 = t0_us(storm_id)
        m = np.array(db.execute("SELECT minute_time_us,block_index,predicted_m0_delta_a_m,predicted_ridge_delta_a_m"
                                " FROM storm_decay_minute WHERE storm_id=? ORDER BY minute_time_us",
                                (storm_id,)).fetchall(), dtype=float)
        o = np.array(db.execute("SELECT orbit_end_time_us,observed_delta_a_m FROM orbit_score WHERE storm_id=?"
                                " ORDER BY orbit_end_time_us", (storm_id,)).fetchall(), dtype=float)
        block = m[:, 1].astype(int)  # chain the blocks: each starts where the last one ended
        total = {"m0": 0.0, "ridge": 0.0}
        curve = {"m0": np.empty(len(m)), "ridge": np.empty(len(m))}
        for b in np.unique(block):
            i = block == b
            for k, col in (("m0", 2), ("ridge", 3)):
                curve[k][i] = total[k] + m[i, col]
                total[k] = curve[k][i][-1]
        for k in ("m0", "ridge"):
            ax.plot(days(m[:, 0], t0), curve[k] / 1e3, color=COLOR[k], linewidth=1.5)
        ax.plot(days(o[:, 0], t0), np.cumsum(o[:, 1]) / 1e3, color=INK, linewidth=1, linestyle=":",
                marker="o", markersize=1.5)
    storm_grid("Semi-major-axis drop through each storm window (fixed B_eff)", "Δa (km)", draw,
               "phase6_4_decay_time_25_storms.png", ("POD", "m0", "ridge"))


def density_time(gain: float):
    def draw(ax, storm_id, s):
        t = days(START_US + s["minute"] * MINUTE_US, t0_us(storm_id))
        ridge = s["rho_quiet"] * np.exp(s["log_r_ridge"] + gain * s["h_nt"])
        for k, v in (("L2", s["rho_l2"]), ("m0", s["rho_msis"]), ("ridge", ridge)):
            ax.plot(t, v * 1e12, color=COLOR[k], linewidth=1.2 if k == "L2" else 1.5)
    storm_grid("One-orbit mean density through each storm window", "ρ (10⁻¹² kg/m³)", draw,
               "phase6_4_density_time_25_storms.png", ("L2", "m0", "ridge"))


def symh_error(db):
    storms = read_storms()["storms"]
    rows = db.execute("SELECT storm_id,abs(m0_error_m),abs(ridge_error_m) FROM storm_decay ORDER BY storm_id").fetchall()
    sym = read_phase1(("minute_time_us", "sym_h_nt"))
    symh = {s: np.nanmin(sym[slice(*minute_index(v["window"])), 1]) for s, v in storms.items()}
    fig, ax = plt.subplots(figsize=(6.5, 4.2), dpi=150)
    for k, col in (("m0", 1), ("ridge", 2)):
        ax.scatter([symh[r[0]] for r in rows], [r[col] for r in rows], s=28, color=COLOR[k], label=LABEL[k],
                   edgecolors="white", linewidths=1)
    for r in rows:
        ax.plot([symh[r[0]]] * 2, [r[1], r[2]], color=GRID, linewidth=1, zorder=0)
    ax.set_xlabel("Lowest SYM-H in the storm window (nT)", fontsize=8)
    ax.set_ylabel("|Total decay error| (m)", fontsize=8)
    ax.legend(fontsize=7, frameon=False)
    style(ax)
    fig.tight_layout()
    fig.savefig(FIGURES / "phase6_4_symh_absolute_error.png")
    plt.close(fig)


def build():
    with closing(read_only(BEFF)) as db:
        b_eff = float(dict(db.execute("SELECT name,value FROM analysis_metadata"))["b_eff_m2_kg"])
    beff_scatter(b_eff)
    with closing(read_only(DECAY)) as db:
        decay_time(db)
        density_time(float(dict(db.execute("SELECT name,value FROM analysis_metadata"))["gain_per_nt"]))
        symh_error(db)


if __name__ == "__main__":
    os.chdir(ROOT)
    build()
