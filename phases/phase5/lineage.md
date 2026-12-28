# Phase 5 用平常日子學 R 的血緣

狀態：[done: partial]，2026-12-28。方法、篩選與限制見[執行規格](execution_plan.md)。

- 輸入：Phase 1 分鐘庫（只讀 2023-07-01 至 2026-07-01 的列）、Phase 2 磁暴窗口庫、Phase 3 平靜基準庫、Phase 4 磁暴密度擬合庫。檔案入口見 [Phase 5 首頁](README.md#sqlite-交接)。
- 輸出：`phases/phase5/data/sqlite/swarm_a_phase5_orbit_r_2023_2026.sqlite`（步驟 1）與 `phases/phase5/data/sqlite/swarm_a_phase5_r_history_2023_2026.sqlite`（步驟 2）。兩者都在本機重建，不納入 Git。

#### [P5.1] Phase 1 分鐘與 Phase 4 參數 -> 三年每分鐘的一圈 `ln R` [done]

```text
prep_orbit_r.py -> build()

Phase 1 分鐘（只取 [2023-07-01, 2026-07-01)）的位置、F10.7、SME、L2 與軌道角 + Phase 4 G、tau
-> 每分鐘平靜 MSIS；以每分鐘為結尾的一圈 ln R = ln(L2 / 平靜 MSIS) - G * H
```

```text
swarm_a_minute_features（Phase 1；UTC；欄位節錄）
{
  minute_time_us: 1715393640000000 (us),
  u_rad: 4.712e+0 (rad),
  paired_sample_count: 2,
  rho_l2_kg_m3: 4.047e-12 (kg/m^3),
  f107_sfu: 2.234e+2 (sfu),
  sme_nt: 1.665e+3 (nT)
}
analysis_metadata（Phase 4；gain_per_nt、tau_hours 與來源指紋）
storm_orbit_minute（Phase 4；逐場分鐘鍵；供核對一圈平均）
```

```text
minute_quiet_msis（derived；UTC）
[
  {
    time_us: 1715393640000000 (us),
    rho_msis_quiet_kg_m3: 8.799e-13 (kg/m^3)
  },
  ...
]

minute_orbit_r（derived；UTC；time_us 是一圈的結束分鐘）
[
  {
    time_us: 1707523200000000 (us),
    log_r_orbit: 6.803e-2,
    quiet_orbit_100nt: 1
  },
  ...
]
```

`1715393640000000` 是 2024-05-11T02:14Z，即 `S20240511T0214` 的 t0；`1707523200000000` 是 2024-02-10T00:00Z。

#### [P5.2] 每分鐘的一圈 `ln R` -> 練習題與 25 場考試 [done: partial]

```text
prep_r_history.py -> build()

P5.1 一圈 ln R + Phase 1 分鐘資料 + Phase 2 磁暴窗口、Phase 3 平靜期與 Phase 4 擬合和評分分鐘
-> 遠離磁暴的假截止點：12 個截止點前特徵與之後約 5 天的平均 ln R
-> 在練習題上選模型，再在 25 場截止點（t0 - 24 h）考一次
```

```text
minute_orbit_r（P5.1；見上）
minute_quiet_msis（P5.1；見上）
swarm_a_minute_features（Phase 1；分鐘資料）
storm_window（Phase 2；storm_id 與起訖）
storm_orbit_minute（Phase 4；storm_id + minute_time_us；截止點 + 95 分鐘以後是評分分鐘）
storm_fit（Phase 4；storm_id；R_fit）
analysis_metadata（Phase 4；gain_per_nt、tau_hours 與來源指紋）
quiet_r（Phase 3；storm_id；R_quiet 與平靜期）
```

```text
pseudo_sample（derived；UTC；欄位節錄）
[
  {
    cutoff_time_us: 1717524000000000 (us),
    month: 653,
    target_log_r: -1.776e-1,
    log_r_near: -5.836e-1,
    near_age_days: 2.249e+0 (d),
    quiet_mean_1d: null,
    quiet_mean_27d: -2.779e-1,
    f107_1d_sfu: 1.844e+2 (sfu),
    sme_mean_1d_nt: 2.549e+2 (nT)
  },
  ...
]

storm_history_test（derived；欄位節錄）
[
  {
    storm_id: "S20240511T0214",
    quiet_group: 7,
    log_r_after: -4.665e-1,
    log_r_near: -4.612e-1,
    log_r_est: -3.297e-1,
    rmse_near: 2.245e-1,
    rmse_est: 2.628e-1
  },
  ...
]
```

`1717524000000000` 是 2024-06-04T18:00Z。`month` 是從 1970-01-01 起、每 30.4375 天一個月的編號，只用來分組驗證。`quiet_mean_1d` 為 null 表示截止點前 1 天的安靜圈少於 94 個。`log_r_near`、`near_age_days` 在 2026-12-27 以前叫 `log_r_near2`、`near2_age_days`。`log_r_est`、`rmse_est` 在 2026-12-28 以前叫 `log_r_ridge`、`rmse_ridge`。
