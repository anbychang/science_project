# Phase 4 三年磁暴密度擬合血緣

輸出為 `phases/phase4/data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite`。變數與欄位的定義見 [SQLite 交接規格](../sqlite_handoff.md)。

#### Phase 1 SME 與觀測密度、Phase 3 平靜密度 → Phase 4 逐場擬合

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
    value: "0.0007367044338404675"
  }
]
```
