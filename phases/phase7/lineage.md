# Phase 7 三年以外磁暴外部驗證的血緣

狀態：[done: descriptive]，2026-12-27。方法、篩選與限制見[執行規格](execution_plan.md)。

- 輸入：`phases/phase1/data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite`（兩組磁暴資料段的列；三年核對另讀三年的列），Phase 4、5、6 的凍結參數。
- 輸出：`phases/phase7/data/sqlite/swarm_a_phase7_storm_scores.sqlite`。本機重建，不納入 Git。

#### [P7.1] Phase 1 分鐘表與凍結參數 -> 每場總下降誤差 [done]

```text
prep_phase7_scores.py -> build()

Phase 1 SYM-H -> Phase 2 規則找 2023h1 [2023-01-01, 2023-07-01) 與 2026 [2026-07-01, Phase 1 結束) 的磁暴
-> 資料段（窗口前 45 天至窗口後 2 天）的 Phase 1 分鐘
+ G、τ、Kalman q/r、Ridge（由 Phase 5 pseudo_sample 重建）、B_eff
-> Phase 2 窗口 -> 平靜 MSIS 與 H -> 一圈平均 -> ln R_est -> M0、Ridge 的總下降誤差
decay_diff = 1 - mean|Ridge 誤差| / mean|M0 誤差|（兩組全部計分場）
```

```text
swarm_a_minute_features（Phase 1；UTC；欄位節錄）
{
  minute_time_us: 1783149180000000 (us),
  usable: 1,
  u_rad: 4.766e+0 (rad),
  mean_semi_major_axis_m: 6.788e+6 (m),
  rho_l2_kg_m3: 2.149e-12 (kg/m^3),
  rho_msis_kg_m3: 1.770e-12 (kg/m^3),
  sme_nt: 8.000e+2 (nT),
  sme_station_count: NULL,
  sym_h_nt: -1.790e+2 (nT)
}
```

此例是 2026-07-04T07:13Z 的分鐘，也就是 S20260704T0713 的 SYM-H 最低點。這天的 SME 來自 CDPP，所以 `sme_station_count` 是 NULL。

```text
pseudo_sample（Phase 5；凍結 Ridge 的訓練樣本；UTC；欄位節錄）
[
  {
    cutoff_time_us: 1691755200000000 (us),
    target_log_r: 2.574e-2,
    log_r_near: 3.628e-2,
    near_age_days: 0.000e+0 (d),
    ...
  },
  ... 共 2,640 列
]
```

此例的 `cutoff_time_us` 是 2023-08-11T12:00Z 的截止點。

```text
storm_score（derived；UTC；欄位節錄）
[
  {
    storm_id: S20260704T0713,
    storm_set: 2026,
    t0_time_us: 1783149180000000 (us),
    symh_min_nt: -1.790e+2 (nT),
    log_r_near: -2.992e-1,
    log_r_est: -1.948e-1,
    orbit_count: 91,
    observed_delta_a_m: -3.597e+2 (m),
    m0_error_m: -6.152e+1 (m),
    ridge_error_m: -1.558e+1 (m),
    scored: 1
  },
  ... 共 5 列：2023h1 4 列、2026 1 列
]
```

`t0_time_us` 和上面分鐘範例的 `minute_time_us` 是同一分鐘。
