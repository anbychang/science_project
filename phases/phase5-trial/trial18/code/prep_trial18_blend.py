"""Build Phase 5 Trial 18: blend our model (R_quiet) with full MSIS, weight chosen by group CV."""

import math
import os
import sqlite3
import sys
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "trial14/code"))

from calc_blend import Blend, Storm, candidate_list, choose, group_errors, outer_scores  # noqa: E402
from calc_r_features import quiet_groups  # noqa: E402
from calc_r_selection import MinuteStats  # noqa: E402
from load_r_estimate_inputs import PHASE4, load_inputs  # noqa: E402
from prep_r_estimate import EXPECTED_GROUPS, check_phase4  # noqa: E402

METHOD = "phase5_trial18_msis_blend"
OUTPUT = Path("phases/phase5-trial/trial18/data/sqlite/swarm_a_phase5_trial18_msis_blend.sqlite")
STATUS = "retrospective post-storm estimate from R_quiet, SME and full MSIS; no storm L2; not a forecast"


def read_msis_ratio() -> dict[str, np.ndarray]:
    """Output: storm_id -> ln(full MSIS / quiet MSIS) orbit means, in Phase 4 minute order."""
    rows: dict[str, list[float]] = {}
    with closing(sqlite3.connect(f"file:{PHASE4.as_posix()}?mode=ro", uri=True)) as db:
        for storm_id, msis, quiet in db.execute(
                "SELECT storm_id,rho_msis_orbit_kg_m3,rho_msis_quiet_orbit_kg_m3"
                " FROM storm_orbit_minute ORDER BY storm_id,minute_time_us"):
            rows.setdefault(storm_id, []).append(math.log(msis / quiet))
    return {k: np.array(v) for k, v in rows.items()}


def event_rmse(storms: list[Storm], blend: Blend, gain: float) -> float:
    return math.sqrt(float(np.mean([s.mse(blend, gain) for s in storms])))


def write_sqlite(storm_ids, storms, results, final, metadata) -> None:
    """Write to a temporary file, check it, then replace the output."""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(suffix=".sqlite", dir=OUTPUT.parent)
    os.close(handle)
    try:
        with closing(sqlite3.connect(temp_name)) as db:
            db.executescript("""
                CREATE TABLE storm_blend_outer (
                    storm_id TEXT PRIMARY KEY NOT NULL, outer_group INTEGER NOT NULL,
                    weight_center REAL NOT NULL, weight_slope_per_nt REAL NOT NULL,
                    rmse_log_density REAL NOT NULL, rmse_log_density_our_model REAL NOT NULL,
                    rmse_log_density_msis REAL NOT NULL) WITHOUT ROWID;
                CREATE TABLE final_model (term TEXT PRIMARY KEY NOT NULL, value REAL NOT NULL) WITHOUT ROWID;
                CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
            """)
            gain = float(metadata["gain_per_nt"])
            db.executemany("INSERT INTO storm_blend_outer VALUES (?,?,?,?,?,?,?)", [
                (storm_ids[r.row], r.outer_group, r.blend.center, r.blend.slope_per_nt, r.rmse,
                 math.sqrt(storms[r.row].mse(Blend(1.0), gain)),
                 math.sqrt(storms[r.row].mse(Blend(0.0), gain))) for r in results])
            db.executemany("INSERT INTO final_model VALUES (?,?)",
                           [("weight_center", final.center), ("weight_slope_per_nt", final.slope_per_nt)])
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)", metadata.items())
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Trial 18 SQLite integrity check failed.")
        os.replace(temp_name, OUTPUT)
    finally:
        Path(temp_name).unlink(missing_ok=True)


def build() -> dict[str, str]:
    """Output: metadata written to the Trial 18 SQLite."""
    inputs = load_inputs()
    stats = [MinuteStats.from_minutes(s.log_density_ratio, s.h_orbit_nt) for s in inputs.storms]
    check_phase4(stats, inputs)
    groups = quiet_groups([s.quiet_period_us for s in inputs.storms])
    if len(np.unique(groups)) != EXPECTED_GROUPS:
        raise ValueError("Expected 20 quiet groups.")
    msis = read_msis_ratio()
    storms = []
    for s, group in zip(inputs.storms, groups):
        if len(msis[s.storm_id]) != len(s.log_density_ratio):
            raise ValueError(f"MSIS minutes do not match Phase 4 minutes: {s.storm_id}")
        storms.append(Storm(s.log_density_ratio, s.h_orbit_nt, msis[s.storm_id],
                            math.log(s.r_quiet), int(group)))
    gain = inputs.gain_per_nt
    candidates = candidate_list()
    results = outer_scores(storms, gain, candidates)
    final = choose(candidates, group_errors(storms, np.arange(len(storms)), gain, candidates))
    counts = Counter(r.blend for r in {r.outer_group: r for r in results}.values())
    log_r_fit = np.log([s.r_fit for s in inputs.storms])
    ceiling = math.sqrt(float(np.mean([s.mse(gain, lr) for s, lr in zip(stats, log_r_fit)])))
    outer = math.sqrt(float(np.mean([r.rmse ** 2 for r in results])))
    msis_rmse = event_rmse(storms, Blend(0.0), gain)
    metadata = {
        "method_version": METHOD,
        "status": STATUS,
        "prediction": "ln(rho/quiet) = w(h)*(ln R_quiet + G*h) + (1 - w(h))*ln(MSIS full/quiet)",
        "candidates": "; ".join(c.label() for c in candidates),
        "selection": "leave one quiet group out; on training groups, simplest blend within one "
                     "paired SE of the best (group-mean storm MSE)",
        "gain_per_nt": repr(gain),
        "tau_hours": repr(inputs.tau_hours),
        "quiet_groups": str(EXPECTED_GROUPS),
        "outer_rmse_log_density": repr(outer),
        "outer_selection_counts": "; ".join(f"{b.label()}: {n}" for b, n in counts.most_common()),
        "msis_rmse_log_density": repr(msis_rmse),
        "our_model_rmse_log_density": repr(event_rmse(storms, Blend(1.0), gain)),
        "r_fit_rmse_log_density": repr(ceiling),
        "gap_closed_msis_to_r_fit": repr((msis_rmse - outer) / (msis_rmse - ceiling)),
        "final_model": final.label(),
        **inputs.sources,
    }
    write_sqlite([s.storm_id for s in inputs.storms], storms, results, final, metadata)
    return metadata


if __name__ == "__main__":
    for name, value in build().items():
        if not name.endswith("sha256") and name != "candidates":
            print(f"{name}: {value}")
