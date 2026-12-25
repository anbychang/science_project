# Phase 4 三年分鐘密度擬合血緣

輸出為 `phases/phase4/data/sqlite/swarm_a_phase4_minute_density_2023_2026.sqlite`。數學符號與欄名見 [模型與變數](../../README.md#模型與變數)。

#### Phase 1 SME 與 Phase 3 分鐘密度 → Phase 4 擬合密度

```text
prep_minute_density.py -> build()

Phase 1 完整分鐘 SME、Phase 3 的觀測與平靜模型分鐘密度
-> Phase 4 擬合分鐘密度、逐場倍率與誤差、共用參數
```

```text
swarm_a_minute_features（Phase 1；欄位節錄）
{
  minute_time_us: 1691041800000000 (us)
  sme_nt: 1.523e+2 (nT)
}

phase3_minute_density（Phase 3；欄位節錄）
{
  storm_id: S20230805T0546
  minute_time_us: 1691041800000000 (us)
  rho_l2_kg_m3: 3.615e-13 (kg/m^3)
  rho_msis_quiet_kg_m3: 3.665e-13 (kg/m^3)
}
```

```text
phase4_minute_density
{
  storm_id: S20230805T0546
  minute_time_us: 1691041800000000 (us)
  sme_response_nt: 1.298e+2 (nT)
  rho_phase4_kg_m3: 3.738e-13 (kg/m^3)
  residual_log_density: -3.354e-2
}

phase4_event_fit
{
  storm_id: S20230805T0546
  density_multiplier: 9.273e-1
  fit_minute_count: 8773
  rmse_log_density: 1.401e-1
}

phase4_metadata（欄位節錄，value 為文字）
[
  {
    name: tau_hours
    value: "4.65"
  },
  {
    name: gain_per_nt
    value: "0.0007337886402458606"
  }
]
```
