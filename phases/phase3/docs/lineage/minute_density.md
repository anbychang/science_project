# Phase 3 三年分鐘密度血緣

輸出為 `phases/phase3/data/sqlite/swarm_a_phase3_minute_density_2023_2026.sqlite`。
欄位及重跑方式見 [Phase 3 首頁](../../README.md#現行交付)。

#### Phase 2 磁暴窗口與 Phase 1 分鐘資料 → 分鐘密度

```text
prep_storm_minute_density.py -> build()

Phase 2 磁暴起訖、Phase 1 的分鐘密度、位置、太陽資料與 SME 時序
-> 一分鐘觀測密度、完整模型密度、平靜模型密度及地磁響應
```

```text
storm_window（Phase 2）
{
  storm_id: S20230805T0546
  start_time_us: 1691038920000000 (us)
  end_time_us: 1691565300000000 (us)
}

swarm_a_minute_features（Phase 1 三年合併分鐘庫；欄位節錄）
{
  minute_time_us: 1691038920000000 (us)
  pod_frame: ITRF
  x_m: 1.006e+5 (m)
  y_m: 6.158e+5 (m)
  z_m: 6.824e+6 (m)
  f107_sfu: 1.729e+2 (sfu)
  f107a_sfu: 1.624e+2 (sfu)
  sme_nt: 2.200e+2 (nT)
  rho_l2_kg_m3: 1.011e-12 (kg/m^3)
  rho_msis_kg_m3: 8.967e-13 (kg/m^3)
  paired_sample_count: 2
}
```

```text
phase3_minute_density（欄位節錄）
{
  storm_id: S20230805T0546
  minute_time_us: 1691038920000000 (us)
  sme_response_nt: 1.330e+2 (nT)
  rho_l2_kg_m3: 1.011e-12 (kg/m^3)
  rho_msis_kg_m3: 8.967e-13 (kg/m^3)
  rho_msis_quiet_kg_m3: 8.396e-13 (kg/m^3)
  paired_sample_count: 2
}
```
