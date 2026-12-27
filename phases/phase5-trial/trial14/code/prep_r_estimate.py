"""Build Phase 5 Trial 14: estimate each storm's R from R_quiet and weather, no storm L2."""

import math
import os
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from calc_r_features import BASE_FEATURES, storm_features
from phases.phase5.code.calc_storm_score import MinuteStats, quiet_groups
from calc_r_selection import StormSet, candidate_list, event_rmse, final_model, fit_gain, outer_scores
from phases.phase5.code.load_r_estimate_inputs import load_inputs

EXPECTED_GROUPS = 20
STATUS = "retrospective post-storm estimate from R_quiet and weather; no storm L2; not a forecast"


@dataclass(frozen=True)
class TrialSpec:
    method_version: str
    output: Path
    features: tuple[str, ...]
    refit_gain: bool


TRIAL14 = TrialSpec("phase5_trial14_r_estimate",
                    Path("phases/phase5-trial/trial14/data/sqlite/swarm_a_phase5_trial14_r_estimate.sqlite"),
                    BASE_FEATURES, refit_gain=False)


def check_phase4(stats: list[MinuteStats], inputs) -> None:
    """Stop unless the minute sums reproduce Phase 4 G, every R_fit and the Phase 4 RMSE."""
    gain = inputs.gain_per_nt
    log_r_fit = np.log([s.r_fit for s in inputs.storms])
    if (abs(fit_gain(stats) - gain) > 1e-12 * gain
            or not np.allclose([s.log_r_fit(gain) for s in stats], log_r_fit, rtol=0, atol=1e-9)
            or abs(event_rmse(stats, gain, log_r_fit) - inputs.phase4_rmse) > 1e-12):
        raise ValueError("Phase 4 minutes do not reproduce Phase 4 G, R_fit or RMSE.")


def selection_summary(results) -> str:
    """Output: how often each model and feature set was chosen across outer groups."""
    chosen = Counter((r.outer_group, r.candidate) for r in results)
    counts = Counter(candidate for _, candidate in chosen)
    return "; ".join(f"{c.model} {list(c.features)} alpha={c.alpha:g}: {n}"
                     for c, n in counts.most_common())


def write_sqlite(spec: TrialSpec, inputs, storms: StormSet, results, model, metadata) -> None:
    """Write all tables to a temporary file, check it, then replace the output."""
    spec.output.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(suffix=".sqlite", dir=spec.output.parent)
    os.close(handle)
    feature_columns = ",".join(f"{name} REAL NOT NULL" for name in spec.features)
    y_fixed = storms.targets(inputs.gain_per_nt)
    try:
        with closing(sqlite3.connect(temp_name)) as db:
            db.executescript(f"""
                CREATE TABLE storm_r_feature (
                    storm_id TEXT PRIMARY KEY NOT NULL, quiet_group INTEGER NOT NULL,
                    r_fit REAL NOT NULL CHECK(r_fit > 0), r_quiet REAL NOT NULL CHECK(r_quiet > 0),
                    log_r_ratio REAL NOT NULL, {feature_columns}) WITHOUT ROWID;
                CREATE TABLE storm_r_outer (
                    storm_id TEXT PRIMARY KEY NOT NULL, outer_group INTEGER NOT NULL,
                    model TEXT NOT NULL, features TEXT NOT NULL, ridge_alpha REAL NOT NULL,
                    gain_per_nt REAL NOT NULL, log_r_ratio_est REAL NOT NULL,
                    r_est REAL NOT NULL CHECK(r_est > 0), rmse_log_density REAL NOT NULL
                ) WITHOUT ROWID;
                CREATE TABLE final_model (term TEXT PRIMARY KEY NOT NULL, value REAL NOT NULL) WITHOUT ROWID;
                CREATE TABLE analysis_metadata (name TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL) WITHOUT ROWID;
            """)
            db.executemany(
                f"INSERT INTO storm_r_feature VALUES ({','.join('?' * (5 + len(spec.features)))})",
                [(s.storm_id, int(storms.groups[i]), s.r_fit, s.r_quiet, float(y_fixed[i]),
                  *map(float, storms.x[i])) for i, s in enumerate(inputs.storms)])
            db.executemany("INSERT INTO storm_r_outer VALUES (?,?,?,?,?,?,?,?,?)", [
                (inputs.storms[r.row].storm_id, r.outer_group, r.candidate.model,
                 ",".join(spec.features[i] for i in r.candidate.features), r.candidate.alpha,
                 r.gain, r.y_est, inputs.storms[r.row].r_quiet * math.exp(r.y_est), r.rmse)
                for r in results])
            names = [spec.features[i] for i in model.candidate.features]
            terms = [("intercept", model.intercept)]
            for name, center, scale, coef in zip(names, model.center, model.scale, model.coef):
                terms += [(f"center:{name}", center), (f"scale:{name}", scale), (f"coef:{name}", coef)]
            db.executemany("INSERT INTO final_model VALUES (?,?)", [(t, float(v)) for t, v in terms])
            metadata["final_model"] = (f"{model.candidate.model} {names} "
                                       f"alpha={model.candidate.alpha:g}")
            db.executemany("INSERT INTO analysis_metadata VALUES (?,?)",
                           [(k, str(v)) for k, v in metadata.items()])
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Trial SQLite integrity check failed.")
        os.replace(temp_name, spec.output)
    finally:
        if os.path.exists(temp_name):
            os.remove(temp_name)


def build(spec: TrialSpec) -> dict[str, str]:
    """Input: trial settings. Output: metadata written to the trial SQLite."""
    inputs = load_inputs()
    stats = [MinuteStats.from_minutes(s.log_density_ratio, s.h_orbit_nt) for s in inputs.storms]
    check_phase4(stats, inputs)
    groups = quiet_groups([s.quiet_period_us for s in inputs.storms])
    if len(np.unique(groups)) != EXPECTED_GROUPS:
        raise ValueError(f"Expected {EXPECTED_GROUPS} quiet groups, found {len(np.unique(groups))}.")
    x = np.array([storm_features(s, spec.features) for s in inputs.storms])
    storms = StormSet(x, np.log([s.r_quiet for s in inputs.storms]), stats, groups)
    candidates = candidate_list(len(spec.features))
    results = outer_scores(storms, inputs.gain_per_nt, spec.refit_gain, candidates)
    model = final_model(storms, inputs.gain_per_nt, candidates)
    gain = inputs.gain_per_nt
    log_r_est = storms.log_r_quiet + np.array([r.y_est for r in results])
    log_r_fit = np.log([s.r_fit for s in inputs.storms])
    outer_rmse = math.sqrt(float(np.mean([r.rmse ** 2 for r in results])))
    metadata = {
        "method_version": spec.method_version,
        "status": STATUS,
        "features": ",".join(spec.features),
        "gain": "refit on the 19 training groups of each outer fold" if spec.refit_gain
                else "fixed at Phase 4 gain_per_nt",
        "gain_per_nt": repr(gain),
        "tau_hours": repr(inputs.tau_hours),
        "quiet_groups": str(EXPECTED_GROUPS),
        "selection": "inner leave-one-group-out; simplest candidate within one SE of the best",
        "outer_rmse_log_density": repr(outer_rmse),
        "r_one_rmse_log_density": repr(event_rmse(stats, gain, np.zeros(len(stats)))),
        "r_quiet_rmse_log_density": repr(event_rmse(stats, gain, storms.log_r_quiet)),
        "r_fit_rmse_log_density": repr(event_rmse(stats, gain, log_r_fit)),
        "r_quiet_rmse_log_density_outer_gain": repr(math.sqrt(float(np.mean(
            [stats[r.row].mse(r.gain, storms.log_r_quiet[r.row]) for r in results])))),
        "outer_rmse_log_r": repr(float(np.sqrt(np.mean((log_r_est - log_r_fit) ** 2)))),
        "r_quiet_rmse_log_r": repr(float(np.sqrt(np.mean((storms.log_r_quiet - log_r_fit) ** 2)))),
        "outer_selection_counts": selection_summary(results),
        **inputs.sources,
    }
    write_sqlite(spec, inputs, storms, results, model, metadata)
    return metadata


def main() -> None:
    for name, value in build(TRIAL14).items():
        print(f"{name}: {value}")


if __name__ == "__main__":
    main()
