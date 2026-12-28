# Phase 4 B 共同 tau 資料血緣

變數定義見[報告的變數表](../../reports/shared_tau_grid_report.md#變數)。SQLite 欄名 `r_fit` 與 `r_k_tau_fixed` 都是 Phase 4 B 的逐場倍率 `R_4B[k]`，不是 Phase 4 A 的 `R_4A[k]`。

狀態：[done]。2026-12-26 改讀正式 Phase 4 的一圈平均、tau 格點每 0.25 h 後重建。Phase 4 B 唯讀開啟 `phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite`、`phases/phase3/data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite` 與 `phases/phase4/data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite`，另寫本目錄的兩個衍生 SQLite：`data/sqlite/swarm_a_phase4_b_tau_grid.sqlite`、`data/sqlite/swarm_a_phase4_b_shared_tau.sqlite`。讀取用 Phase 4 A 的 `load_storm_orbit_inputs.py`；兩者的參數及輸出互不依賴。25 場、214,912 個 UTC 分鐘沿用 Phase 4 `storm_orbit_minute` 的 `{storm_id, minute_time_us}`；密度與 SME 響應都是這一分鐘以前一整圈的平均，窗口規則見 [Phase 4 交接規格](../../../phase4/sqlite_handoff.md#一圈平均固定規則)。

2026-12-28 註：Phase 1 分鐘表現為 `phases/phase1/data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite`；Phase 2–6 仍只讀 2023-07-01 至 2026-07-01。本段為當時的路徑。

#### [P4.B.1] 共同 tau 格點搜尋 [done]

```text
prep_shared_tau_grid.py -> fit_shared_tau_grid()

0–15 h、每 0.25 h，共 61 格；每格對 SME 做該 tau 的記憶平均減 65 nT，再用 Phase 4 的窗口取一圈平均。
每格直接解出共同 G 與各場 R[k]（R>0，不設上限）。
損失先算各場對數密度 MSE，再對 25 場等權平均。
```

```text
swarm_a_minute_features (Phase 1 唯讀；欄位節錄)
[
  {
    minute_time_us: 1691044620000000 (us),
    sme_nt: 1.627e+2 (nT),
    u_rad: 1.536e+0 (rad),
    paired_sample_count: 2
  },
  ...
]

storm_orbit_minute (Phase 4 唯讀；欄位節錄)
[
  {
    storm_id: S20230805T0546,
    minute_time_us: 1691044620000000 (us),
    h_orbit_nt: 1.319e+2 (nT),
    rho_l2_orbit_kg_m3: 6.920e-13 (kg/m^3),
    rho_msis_quiet_orbit_kg_m3: 6.530e-13 (kg/m^3)
  },
  ...
]
```

```text
shared_tau_grid (derived；欄位節錄)
[
  {
    tau_hours: 4.750e+0 (h),
    gain_per_nt: 6.898e-4 (1/nT),
    event_equal_rmse_log_density: 1.130e-1,
    algorithm_version: shared_tau_grid
  },
  ...
]
```

`1691044620000000` 是 2023-08-03T06:37:00Z，這場第一個有完整一圈的結束分鐘；格點輸出以候選 `tau_hours` 為 key，不是逐分鐘表。共 61 筆，最小誤差就在 4.75 h。這個格點只檢查敏感度；tau_4B 固定為 Phase 4 的 4.75 h。

#### [P4.B.2] 固定共同 tau -> 一圈平均密度 [done]

```text
prep_phase4_b_density.py -> fitted_density() -> main()

tau_4B 固定為 Phase 4 的 4.75 h（讀 prep_storm_fit.TAU_HOURS），重新擬合 25 個 R_4B[k] 與共同 G_4B。
rho_4B = rho_quiet_orbit * R_4B[k] * exp(G_4B * H_4B)。
```

```text
swarm_a_minute_features、storm_orbit_minute
(同 P4.B.1 的來源與 key；唯讀)
```

```text
phase4_b_minute (derived；欄位節錄)
[
  {
    storm_id: S20230805T0546,
    time_us: 1691044620000000 (us),
    h_orbit_nt: 1.319e+2 (nT),
    rho_phase4_b_orbit_kg_m3: 6.682e-13 (kg/m^3),
    residual_log_density: 3.502e-2,
    r_fit: 9.343e-1,
    tau_hours: 4.750e+0 (h),
    gain_per_nt: 6.898e-4 (1/nT),
    algorithm_version: phase4_b_shared_tau
  },
  ...
]
```

輸出 key 是 `{storm_id, time_us}`，`time_us` 就是 Phase 4 `storm_orbit_minute` 的 `minute_time_us`；`time_us` 仍是同一 UTC 分鐘錨點。`phase4_b_events` 保存每場 `R_4B[k]`、筆數、RMSE；`tau_hours` 均為固定值 4.75 h，不是 Phase 4 A 的逐場 `tau_4A[k]`。metadata 保存選模與回溯界線。214,912 筆分鐘列、25 場，`PRAGMA integrity_check=ok`；逐分鐘重算的事件等權 RMSE 0.113043556076 與格點在 4.75 h 的分數一致；25 個 R 與 G 和正式 Phase 4 相同。Phase 5／6 既有結果是用重建前的 Phase 4 A 算的，尚未重建。

#### [P4.B.3] 固定 tau 的每場 R 表 [done]

```text
prep_tau_fixed_r.py -> save_tau_fixed_r()

從 Phase 4 B events 與 minute 驗證 25 場參數一致，寫入獨立的 R 表。
固定共同 tau_4B=4.75 h 只在 metadata 記一次；不複製 Phase 4 A 的 tau_4A[k]。
```

```text
phase4_b_events (derived；欄位節錄)
[
  {
    storm_id: S20230805T0546,
    r_fit: 9.343e-1,
    tau_hours: 4.750e+0 (h)
  },
  ...
]
```

```text
phase4_b_tau_fixed_r (derived；欄位節錄)
[
  {
    storm_id: S20230805T0546,
    r_k_tau_fixed: 9.343e-1,
    algorithm_version: phase4_b_tau_fixed_r
  },
  ...
]
```

輸出以 `storm_id` 對應同一場事件；`phase4_b_metadata.tau_fixed_hours=4.75`。每個 `R_4B[k]` 是同場 L2 回溯擬合值，不是可預報的物理參數。
