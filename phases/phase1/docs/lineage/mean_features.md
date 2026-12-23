# Phase 1 mean features 血緣

狀態：[done]。此表供重建與查核，主交付見[分鐘血緣](minute_features.md)。三年輸出是 `phases/phase1/data/sqlite/swarm_a_mean_features_2023_2026.sqlite`，內有一張 `swarm_a_mean_features` 表，共 9,469,438 列、34 欄。時間鍵沿用原始 POD 時刻。

輸入為同期間 Phase 0 raw SQLite 的 `swarm_a_states`，路徑見[固定對接契約](../../../phase0/README.md)。Raw 與可選歷史 cache 都唯讀；cache 只加速，不是必要來源。實際驗證與限制見[交付報告](../../reports/phase_1_feature_handoff.md)。

#### [Phase 1.1] 10 秒 POD -> mean 查核資料 [done]

```text
Phase 0 swarm_a_states -> swarm_a_mean_features

ITRF 原始 POD -> GCRF 標記的 Brouwer-Lyddane mean。
u_rad = (mean_argument_of_perigee_rad + mean_anomaly_rad) mod 2π。
```

```text
swarm_a_states (Phase 0 raw；ITRF 標記；UTC；欄位節錄)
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
```

```text
swarm_a_mean_features (derived；欄位節錄)
[
  {
    time_us: 1715385602000000 (us),
    pod_frame: ITRF,
    x_m: 6.609e5 (m),
    mean_frame: GCRF,
    mean_semi_major_axis_m: 6.845e6 (m),
    mean_argument_of_perigee_rad: 5.178e0 (rad),
    mean_anomaly_rad: -3.133e0 (rad),
    u_rad: 2.045e0 (rad),
    usable: 1
  },
  ...
]
```

範例 `time_us` 是 2024-05-11 00:00:02 UTC 的原始 POD 觀測時刻。輸出沿用此 key。分鐘資料見[分鐘血緣](minute_features.md)；座標假設、快取、失敗列與有效性定義見[執行計畫](../plans/phase_1_execution_plan.md)。
