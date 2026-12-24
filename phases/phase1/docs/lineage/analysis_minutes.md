# Phase 1 三年合併分鐘血緣

狀態：[done]。三年只有一張正式分鐘特徵表。原始 POD 時刻的 mean 供 Phase 1 重建使用。

最原始輸入為 `phases/phase0/data/sqlite/swarm_a_raw_2023_2026.sqlite` 四表，以及 `phases/phase0/data/sqlite/swarm_a_drivers_2023_2026.sqlite` 的 `supermag_sme`、`gfz_ap`、`solar_daily`。Phase 1 不直接讀 Phase 0 原始檔。來源路徑及模型慣例見[執行計畫](../plans/phase_1_execution_plan.md)，Phase 0 保持封存。

唯一輸出為 `phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite`，`swarm_a_minute_features` 共 1,578,240 列、51 欄，另有 `feature_metadata`。既有十秒 mean 提供軌道輸入。欄位見[規格](../sqlite_handoff.md)，驗收見[報告](../../reports/analysis_minutes_validation.md)。

#### [Phase 1 三年] 原始軌道與環境 -> 單一分鐘特徵 [done]

```text
Phase 0四表 + Phase 0驅動三表
  -> swarm_a_minute_features + feature_metadata
```

```text
swarm_a_states (Phase 0 raw；ITRF；UTC；欄位節錄)
[
  {
    time_us: 1715385602000000 (us),
    x_m: 6.609e5 (m),
    y_m: -3.087e6 (m),
    z_m: 6.069e6 (m),
    vx_m_s: 1.937e3 (m/s),
    vy_m_s: -6.478e3 (m/s),
    vz_m_s: -3.498e3 (m/s)
  },
  ...
]

geomagnetic (Phase 0 raw；UTC；欄位節錄)
[
  {
    time_us: 1715385600000000 (us),
    sym_h_nt: -3.200e2 (nT),
    ae_nt: 6.740e2 (nT)
  },
  ...
]

space_weather (Phase 0 raw；UTC；欄位節錄)
[
  {
    time_us: 1715385600000000 (us),
    f107_sfu: 2.234e2 (sfu),
    ap_now: 4.000e2
  },
  ...
]

swarm_a_density (Phase 0 raw；UTC；欄位節錄)
[
  {
    time_us: 1715385600000000 (us),
    latitude_deg: 6.279e1 (deg),
    rho_l2_kg_m3: 3.971e-12 (kg/m^3)
  },
  ...
]

supermag_sme（Phase 0 raw；UTC；完整欄位）
[
  {
    time_us: 1691038920000000 (us),
    sme_nt: 2.200e2 (nT)
  },
  ...
]

gfz_ap（Phase 0 raw；UTC；完整欄位）
[
  {
    time_us: 1688169600000000 (us),
    ap: 7.000e0
  },
  ...
]

solar_daily（Phase 0 raw；UTC day；欄位節錄）
[
  {
    time_us: 1690934400000000 (us),
    f107_obs_sfu: 1.729e2 (sfu),
    f107_obs_center81_sfu: 1.626e2 (sfu)
  },
  ...
]
```

```text
swarm_a_minute_features（derived；欄位節錄）
[
  {
    minute_time_us: 1715385600000000 (us),
    x_m: 6.609e+05 (m),
    mean_semi_major_axis_m: 6.845e+06 (m),
    u_rad: 2.045e+00 (rad),
    sym_h_nt: -3.200e+02 (nT),
    ae_nt: 6.740e+02 (nT),
    sme_nt: 1.032e+03 (nT),
    f107_sfu: 2.234e+02 (sfu),
    ap_now: 4.000e+02,
    rho_l2_kg_m3: 3.930e-12 (kg/m^3),
    rho_msis_kg_m3: 3.857e-12 (kg/m^3),
    l2_sample_count: 2,
    paired_sample_count: 2,
    usable: 1,
  },
  ...
]

feature_metadata（derived；欄位節錄）
[
  {
    name: "method_version",
    value: "phase1_unified_paired_minutes_3y_v2",
  },
  ...
]
```

分鐘範例為 2024-05-11 00:00 UTC，POD 原時刻是 00:00:02。分鐘標籤不是觀測 epoch；密度先在各自原生時刻跑 MSIS，再以 `[t−30秒,t+30秒)` 成功配對平均。原單筆與 orbitmean 密度、該單筆的經緯高不再輸出，缺配對也不退回單筆補值。其他來源範例以各自日期／時間鍵查回。
