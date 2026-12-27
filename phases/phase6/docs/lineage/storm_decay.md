# Phase 6 密度轉半長軸下降的血緣

狀態：[done: descriptive]，2026-12-27。方法、篩選與限制見[執行規格](../plans/phase_6_execution_plan.md)。

- 輸入：Phase 1 分鐘庫、Phase 2 磁暴窗口庫、Phase 4 磁暴密度擬合庫、Phase 5 R 估計庫。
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
  mean_semi_major_axis_m: 6.845435e+6 (m),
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
    observed_delta_a_m: -1.0584e+4 (m),
    predicted_delta_a_m: -1.0597e+4 (m)
  },
  ...
]
analysis_metadata：b_eff_m2_kg = 0.009232101544958073
```

#### [P6.2–P6.4] M0 與 Phase 5 Ridge 密度 -> 下降與逐圈分數 [done: descriptive]

```text
prep_storm_decay.py -> build()

Phase 4 一圈平均密度 + Phase 5 ln R_est + P6.1 B_eff + Phase 1 POD a 與 u
-> 兩個模型的 Δa_model = -B_eff * K；整窗下降與相鄰完整圈的下降誤差
```

```text
storm_orbit_minute（Phase 4；欄位節錄）
{
  storm_id: "S20240511T0214",
  minute_time_us: 1715224380000000 (us),
  h_orbit_nt: 2.102e+1 (nT),
  rho_msis_quiet_orbit_kg_m3: 1.055e-12 (kg/m^3),
  rho_msis_orbit_kg_m3: 1.740e-12 (kg/m^3)
}
storm_history_test（Phase 5；storm_id、log_r_ridge = -3.297e-1）
storm_window（Phase 2；storm_id、start_time_us、end_time_us）
swarm_a_minute_features（Phase 1；usable、mean_semi_major_axis_m、u_rad）
```

```text
storm_decay（derived）
[
  {
    storm_id: "S20240511T0214",
    minute_count: 8654,
    block_count: 1,
    observed_delta_a_m: -4.820e+2 (m),
    predicted_m0_delta_a_m: -6.011e+2 (m),
    predicted_ridge_delta_a_m: -4.961e+2 (m)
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

storm_orbit_score（derived）：S20240511T0214，91 圈，m0_mae_m 6.018，ridge_mae_m 5.729，winner "ridge"
storm_decay_minute（derived；每場每分鐘的 Δa_POD 與兩個 Δa_model）
```

`1715224380000000` 是 2024-05-09T03:13Z，`S20240511T0214` 在 Phase 4 的第一個一圈平均分鐘（窗口從 t0 - 2 天開始，再扣掉第一圈）。
