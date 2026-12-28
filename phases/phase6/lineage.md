# Phase 6 密度轉半長軸下降的血緣

狀態：[done: descriptive]，2026-12-28。方法、篩選與限制見[執行規格](execution_plan.md)。

- 輸入：Phase 1 分鐘庫（只讀 `[2023-07-01, 2026-07-01)` 的列）、Phase 2 磁暴窗口庫、Phase 4 磁暴密度擬合庫、Phase 5 R 估計庫。
- 輸出：`phases/phase6/data/sqlite/swarm_a_phase6_beff_2023_2026.sqlite`（P6.1）與 `phases/phase6/data/sqlite/swarm_a_phase6_storm_decay_2023_2026.sqlite`（P6.2 至 P6.4）。兩者都在本機重建，不納入 Git。

#### [P6.1] Phase 1 三年 L2 與 POD -> 一個 `B_eff` [done]

```text
prep_beff.py -> build()

Phase 1 三年分鐘的 L2 與 POD 半長軸
-> 連續 block 內 K = ∫ rho_L2 * sqrt(mu * a) dt；-Δa_POD = B_eff * K，通過原點的最小平方
```

```text
swarm_a_minute_features（Phase 1；UTC；欄位節錄）
{
  minute_time_us: 1715224380000000 (us),
  usable: 1,
  mean_semi_major_axis_m: 6.845e+6 (m),
  rho_l2_kg_m3: 5.239e-13 (kg/m^3),
  l2_sample_count: 2
}
```

```text
beff_block（derived；UTC）
[
  {
    block_index: 4,
    start_time_us: 1693501260000000 (us),
    stop_time_us: 1713149940000000 (us),
    minute_count: 327479,
    observed_delta_a_m: -1.058e+4 (m),
    predicted_delta_a_m: -1.060e+4 (m)
  },
  ...
]
analysis_metadata：b_eff_m2_kg = 0.009232116322189492
```

#### [P6.2–P6.4] M0 與 Phase 5 Ridge 密度 -> 每場總下降誤差與總下降改善率 [done: descriptive]

```text
prep_storm_decay.py -> build()

Phase 4 一圈平均密度 + Phase 5 ln R_est + P6.1 B_eff + Phase 1 POD a 與 u
-> 兩個模型的 Δa_model = -B_eff * K；只加總可評分的相鄰完整圈變化；總下降改善率 = 1 - MAE_Ridge / MAE_M0
```

```text
storm_orbit_minute（Phase 4；欄位節錄）
{
  storm_id: "S20240511T0214",
  minute_time_us: 1715224380000000 (us),
  h_orbit_nt: 2.102e+1 (nT),
  rho_msis_quiet_orbit_kg_m3: 1.716e-12 (kg/m^3),
  rho_msis_orbit_kg_m3: 1.740e-12 (kg/m^3)
}
storm_history_test（Phase 5；storm_id、log_r_est = -3.297e-1）
analysis_metadata（Phase 5；gain_per_nt）
analysis_metadata（P6.1；b_eff_m2_kg）
storm_window（Phase 2；storm_id、start_time_us、end_time_us）
swarm_a_minute_features（Phase 1；usable、mean_semi_major_axis_m、u_rad）
```

```text
storm_decay（derived）
[
  {
    storm_id: "S20240511T0214",
    orbit_count: 91,
    observed_delta_a_m: -4.262e+2 (m),
    m0_error_m: -1.701e+2 (m),
    ridge_error_m: -6.660e+1 (m)
  },
  ...
]

orbit_score（derived；UTC）
[
  {
    storm_id: "S20240511T0214",
    orbit_end_time_us: 1715231340000000 (us),
    previous_orbit_end_time_us: 1715225700000000 (us),
    observed_delta_a_m: -8.570e+0 (m),
    m0_error_m: 3.850e+0 (m),
    ridge_error_m: 5.140e+0 (m)
  },
  ...
]

analysis_metadata：decay_diff = 0.4164，decay_diff_95 = 0.2302 to 0.5731
storm_decay_minute（derived；每場每分鐘的 Δa_POD 與兩個 Δa_model）
```

`1715224380000000` 是 2024-05-09T03:13Z，`S20240511T0214` 在 Phase 4 的第一個一圈平均分鐘。Phase 2 窗口從 t0 前 31 圈（約 2 天）的 2024-05-09T01:38Z 開始；第一個一圈平均在 95 分鐘後。
