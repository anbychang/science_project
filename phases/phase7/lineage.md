# Phase 7 早期磁暴外部驗證的血緣

狀態：[done: descriptive]，2026-12-27。方法、篩選與限制見[執行規格](execution_plan.md)。

- 輸入：`phases/phase7/data/raw/` 的原始檔（從十二年工作區複製），十二年工作區的十秒平均軌道，Phase 4、5、6 的凍結參數。
- 輸出：`phases/phase7/data/sqlite/swarm_a_phase7_minutes_2014_2023.sqlite`（P7.1）與 `phases/phase7/data/sqlite/swarm_a_phase7_storm_scores_2014_2023.sqlite`（P7.2）。兩者都在本機重建，不納入 Git。

#### [P7.1] 早期原始檔 -> 分段分鐘表 [done]

```text
prep_phase7_minutes.py -> main()

24 場磁暴的資料段（窗口前 45 天至窗口後 1 天）的 POD、DNSAPOD、SME、SYM-H/AE、ap、F10.7
-> Phase 0 原始庫與驅動庫 -> Phase 1 分鐘表，逐段建置後合併
```

```text
SME_20150317.csv（原始；UTC，1 min；POD、DNSAPOD 等其他來源的格式同 Phase 0）
{
  tval: 1426550400.0 (s),
  SME: 76.607445 (nT),
  SMEnum: 149
}
```

```text
swarm_a_minute_features（derived；UTC；欄位節錄）
{
  minute_time_us: 1426636020000000 (us),
  usable: 1,
  u_rad: 1.428 (rad),
  mean_semi_major_axis_m: 6.829565e+6 (m),
  rho_l2_kg_m3: 2.786e-12 (kg/m^3),
  rho_msis_kg_m3: 1.911e-12 (kg/m^3),
  sme_nt: 2118.6 (nT),
  sym_h_nt: -197.0 (nT)
}
```

此例是 2015-03-17T23:47Z，位於 `segment_id = 1`。

#### [P7.2] 分段分鐘表與凍結參數 -> 每場總下降誤差 [done]

```text
prep_phase7_scores.py -> build()

各段分鐘表 + G、τ、Kalman q/r、Ridge（由 Phase 5 pseudo_sample 重建）、B_eff
-> Phase 2 窗口 -> 平靜 MSIS 與 H -> 一圈平均 -> ln R_ridge -> M0、Ridge 的總下降誤差
decay_diff = 1 - mean|Ridge 誤差| / mean|M0 誤差|
```

```text
pseudo_sample（Phase 5；凍結 Ridge 的訓練樣本；欄位節錄）
[
  {
    cutoff_time_us: 1691755200000000 (us),
    target_log_r: 0.02574,
    log_r_near2: 0.03628,
    near2_age_days: 0.0 (d),
    ...
  },
  ... 共 2,640 列
]
```

```text
storm_score（derived；UTC）
[
  {
    storm_id: S20150317T2247,
    t0_time_us: 1426632420000000 (us),
    symh_min_nt: -234.0 (nT),
    log_r_near2: 0.0110,
    log_r_ridge: 0.0159,
    orbit_count: 85,
    observed_delta_a_m: -222.95 (m),
    m0_error_m: -16.36 (m),
    ridge_error_m: -14.09 (m),
    scored: 1
  },
  ... 共 24 列
]
```
