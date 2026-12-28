# Phase 4 三年磁暴密度擬合血緣

狀態：[done]。本頁用第一場磁暴 `S20230805T0546`，示範輸入與輸出各長什麼樣子。

- 輸入：`phases/phase1/data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite`（只讀 `[2023-07-01, 2026-07-01)` 的列）與 `phases/phase3/data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite`。
- 輸出：`phases/phase4/data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite`。

變數與欄位的定義見 [SQLite 交接規格](sqlite_handoff.md)。

#### Phase 1 SME 與觀測密度、Phase 3 平靜密度 → Phase 4 一圈平均與逐場擬合 [done]

```text
prep_storm_fit.py -> build()

Phase 1 完整分鐘 SME、觀測密度與軌道角、Phase 3 的平靜模型分鐘密度
-> 這一分鐘以前一整圈的平均（標在結束分鐘）
-> Phase 4 一圈平均表、逐場倍率與誤差、共用參數
```

```text
swarm_a_minute_features（Phase 1；欄位節錄）
{
  minute_time_us: 1691044620000000 (us)
  sme_nt: 1.627e+2 (nT)
  u_rad: 1.536e+0 (rad)
  paired_sample_count: 2
  rho_l2_kg_m3: 9.599e-13 (kg/m^3)
}

quiet_density（Phase 3）
{
  storm_id: S20230805T0546
  minute_time_us: 1691044620000000 (us)
  rho_msis_quiet_kg_m3: 8.454e-13 (kg/m^3)
}
```

```text
storm_orbit_minute
{
  storm_id: S20230805T0546
  minute_time_us: 1691044620000000 (us)
  h_orbit_nt: 1.319e+2 (nT)
  rho_l2_orbit_kg_m3: 6.920e-13 (kg/m^3)
  rho_msis_quiet_orbit_kg_m3: 6.530e-13 (kg/m^3)
  rho_msis_orbit_kg_m3: 7.047e-13 (kg/m^3)
}

storm_fit
{
  storm_id: S20230805T0546
  density_multiplier: 9.343e-1
  fit_minute_count: 8678
  rmse_log_density: 7.047e-2
}

analysis_metadata（欄位節錄，value 為文字）
[
  {
    name: tau_hours
    value: "4.75"
  },
  {
    name: gain_per_nt
    value: "0.000689834546612883"
  }
]
```

兩筆輸入範例的 `minute_time_us` 都是 1691044620000000，也就是 2023-08-03 06:37 UTC。它是這場第一個有完整一圈的分鐘，所以 `storm_orbit_minute` 的第一列標在這裡，值是 06:37 以前約一整圈（約 94 分鐘）的平均。輸入範例只是這個一圈窗口的最後一分鐘，所以數值和一圈平均不同。`storm_fit` 一場一列，沒有時間欄位。
