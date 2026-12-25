# Phase 4 B 共同 tau 資料血緣

變數定義見[報告的變數表](../../reports/shared_tau_grid_report.md#變數)。SQLite 欄名 `r_fit` 與 `r_k_tau_fixed` 都是 Phase 4 B 的逐場倍率 `R_4B[k]`，不是 Phase 4 A 的 `R_4A[k]`。

狀態：[done]。2026-12-26 改用每分鐘資料（不做一圈軌道平均）、tau 格點每 0.25 h 後重建。Phase 4 B 唯讀開啟 `phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite` 與 `phases/phase3/data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite`，另寫本目錄的兩個衍生 SQLite：`data/sqlite/swarm_a_phase4_b_tau_grid.sqlite`、`data/sqlite/swarm_a_phase4_b_shared_tau.sqlite`。讀取用 Phase 4 A 的 `load_storm_minute_inputs.py`；兩者的參數及輸出互不依賴。25 場、217,613 個 UTC 分鐘沿用 Phase 3 `quiet_density` 的 `{storm_id, minute_time_us}`，和正式 Phase 4 相同；密度與 SME 響應都是該分鐘的值。

#### [P4.B.1] 共同 tau 格點搜尋 [done]

```text
prep_shared_tau_grid.py -> fit_shared_tau_grid()

0–15 h、每 0.25 h，共 61 格；每格對 SME 做該 tau 的記憶平均減 65 nT。
每格直接解出共同 G 與各場 R[k]（R>0，不設上限）。
損失先算各場對數密度 MSE，再對 25 場等權平均。
```

```text
swarm_a_minute_features (Phase 1 唯讀；欄位節錄)
[
  {
    minute_time_us: 1691041800000000 (us),
    rho_l2_kg_m3: 3.615e-13 (kg/m^3),
    sme_nt: 1.523e+2 (nT)
  },
  ...
]

quiet_density (Phase 3 唯讀；欄位節錄)
[
  {
    storm_id: S20230805T0546,
    minute_time_us: 1691041800000000 (us),
    rho_msis_quiet_kg_m3: 3.665e-13 (kg/m^3)
  },
  ...
]
```

```text
shared_tau_grid (derived；欄位節錄)
[
  {
    tau_hours: 5.000e+0 (h),
    gain_per_nt: 7.436e-4 (1/nT),
    event_equal_rmse_log_density: 1.819e-1,
    algorithm_version: shared_tau_grid_v1
  },
  ...
]
```

`1691041800000000` 是 2023-08-03T05:50:00Z 的來源分鐘；格點輸出以候選 `tau_hours` 為 key，不是逐分鐘表。共 61 筆，最小誤差對應 5.00 h；這是同資料選模，不能當成物理時間常數或未見事件的最佳值。

#### [P4.B.2] 固定共同 tau -> 逐分鐘密度 [done]

```text
prep_phase4_v2_density.py -> fitted_density() -> main()

讀格點最低誤差的 tau（5.00 h）為 tau_4B，重新擬合 25 個 R_4B[k] 與共同 G_4B。
rho_4B = rho_quiet * R_4B[k] * exp(G_4B * H_4B)。
```

```text
swarm_a_minute_features、quiet_density
(同 P4.B.1 的來源與 key；唯讀)
```

```text
phase4_v2_minute (derived；欄位節錄)
[
  {
    storm_id: S20230805T0546,
    time_us: 1691041800000000 (us),
    h_nt: 1.373e+2 (nT),
    rho_phase4_v2_kg_m3: 3.755e-13 (kg/m^3),
    residual_log_density: -3.802e-2,
    r_fit: 9.252e-1,
    tau_hours: 5.000e+0 (h),
    gain_per_nt: 7.436e-4 (1/nT),
    algorithm_version: phase4_b_shared_tau
  },
  ...
]
```

輸出 key 是 `{storm_id, time_us}`，`time_us` 就是 Phase 3 的 `minute_time_us`；`time_us` 仍是同一 UTC 分鐘錨點。`phase4_v2_events` 保存每場 `R_4B[k]`、筆數、RMSE；`tau_hours` 均為 Phase 4 B 固定值 5.00 h，不是 Phase 4 A 的逐場 `tau_4A[k]`。metadata 保存選模與回溯界線。217,613 筆分鐘列、25 場，`PRAGMA integrity_check=ok`；逐分鐘重算的事件等權 RMSE 0.181875261340 與格點一致。Phase 5／6 既有結果是用重建前的 Phase 4 A 算的，尚未重建。

#### [P4.B.3] 固定 tau 的每場 R 表 [done]

```text
prep_tau_fixed_r.py -> save_tau_fixed_r()

從 Phase 4 B events 與 minute 驗證 25 場參數一致，寫入獨立的 R 表。
固定共同 tau_4B=5.00 h 只在 metadata 記一次；不複製 Phase 4 A 的 tau_4A[k]。
```

```text
phase4_v2_events (derived；欄位節錄)
[
  {
    storm_id: S20230805T0546,
    r_fit: 9.252e-1,
    tau_hours: 5.000e+0 (h)
  },
  ...
]
```

```text
phase4_v2_tau_fixed_r_v1 (derived；欄位節錄)
[
  {
    storm_id: S20230805T0546,
    r_k_tau_fixed: 9.252e-1,
    algorithm_version: phase4_b_tau_fixed_r
  },
  ...
]
```

輸出以 `storm_id` 對應同一場事件；`phase4_v2_metadata.tau_fixed_hours=5.0`。每個 `R_4B[k]` 是同場 L2 回溯擬合值，不是可預報的物理參數。
