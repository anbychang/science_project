# Phase 4 三年磁暴密度擬合血緣

狀態：[done]。本頁用第一場磁暴 `S20230805T0546`，示範輸入與輸出各長什麼樣子。

- 輸入：`phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite` 與 `phases/phase3/data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite`。
- 輸出：`phases/phase4/data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite`。

變數與欄位的定義見 [SQLite 交接規格](../sqlite_handoff.md)。

#### Phase 1 SME 與觀測密度、Phase 3 平靜密度 → Phase 4 逐場擬合 [done]

```text
prep_storm_fit.py -> build()

Phase 1 完整分鐘 SME 與觀測密度、Phase 3 的平靜模型分鐘密度
-> Phase 4 逐場倍率與誤差、共用參數
```

```text
swarm_a_minute_features（Phase 1；欄位節錄）
{
  minute_time_us: 1691041800000000 (us)
  sme_nt: 1.523e+2 (nT)
  rho_l2_kg_m3: 3.615e-13 (kg/m^3)
}

quiet_density（Phase 3）
{
  storm_id: S20230805T0546
  minute_time_us: 1691041800000000 (us)
  rho_msis_quiet_kg_m3: 3.665e-13 (kg/m^3)
}
```

```text
storm_fit
{
  storm_id: S20230805T0546
  density_multiplier: 9.267e-1
  fit_minute_count: 8773
  rmse_log_density: 1.397e-1
}

analysis_metadata（欄位節錄，value 為文字）
[
  {
    name: tau_hours
    value: "4.75"
  },
  {
    name: gain_per_nt
    value: "0.0007367044338404676"
  }
]
```

兩筆輸入範例的 `minute_time_us` 都是 1691041800000000，也就是 2023-08-03 05:50 UTC 的分鐘標籤。它在這場窗口內，不是窗口的第一分鐘。輸出一場一列，沒有時間欄位。
