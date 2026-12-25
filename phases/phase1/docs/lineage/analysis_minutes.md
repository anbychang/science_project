# Phase 1 三年合併分鐘血緣

狀態：[done]。本頁用一筆實際資料，示範 Phase 0 的七張表怎麼變成一列分鐘資料。欄位意義見[交接規格](../sqlite_handoff.md)，方法見[執行計畫](../plans/phase_1_execution_plan.md)，驗收見[報告](../../reports/analysis_minutes_validation.md)。

- **輸入**：`phases/phase0/data/sqlite/swarm_a_raw_2023_2026.sqlite` 的四張表，以及 `phases/phase0/data/sqlite/swarm_a_drivers_2023_2026.sqlite` 的 `supermag_sme`、`gfz_ap`、`solar_daily`。
- **輸出**：`phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite`。`swarm_a_minute_features` 共 1,578,240 列、51 欄，另有 `feature_metadata`。

正式表建立時直接讀 SME、GFZ ap 與太陽資料的原始檔。現行程式改讀驅動庫；兩者的輸入已核對相同。 [整理與複查紀錄](../../../../reports/three_year_chain_check.md#sqlite-交接整理2026-12-24)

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

supermag_sme（Phase 0 raw；UTC；欄位節錄）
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

怎麼讀這個範例：

- 輸出的分鐘是 2024-05-11 00:00 UTC，實際採用的 POD 時刻是 00:00:02。分鐘標籤不是觀測時刻。
- 輸入的密度是 00:00:00 的單筆觀測，輸出的密度是 `[t−30秒,t+30秒)` 內配對樣本的平均，所以兩個值不同。
- `supermag_sme`、`gfz_ap`、`solar_daily` 的範例取自其他時間，只用來展示格式。各筆可用自己的時間鍵查回。
