# Phase 1 十秒平均軌道血緣

狀態：[done]。這張表只供 Phase 1 重建與查核，下游不讀。正式交付見[分鐘血緣](lineage.md)。

- **輸入**：Phase 0 原始庫的 `swarm_a_states`，唯讀，見 [Phase 0 交接規格](../phase0/sqlite_handoff.md)。
- **輸出**：`phases/phase1/data/sqlite/swarm_a_mean_features_2014_2026.sqlite` 的 `swarm_a_mean_features`，34 欄，範圍與 Phase 0 相同。2026-12-27 重建後共 38,577,598 列：37,782,718 列從 seed 複製，794,880 列用 Orekit 計算。擴大範圍前的三年表共 9,469,438 列。時間鍵沿用原始 POD 時刻。
- **seed**：加 `--seed` 時，時間與六個 POD 狀態值都和 `swarm_a_states` 相同的列從較早的 mean 庫複製，其餘列用 Orekit 計算。2026-12-27 的 seed 是十二年工作區的 `swarm_a_mean_features_2014_2026.sqlite`（到 2026-06-30）。
- **計算環境**：見[驗收環境](report.md#驗收環境)。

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

範例 `time_us` 是 2024-05-11 00:00:02 UTC 的原始 POD 觀測時刻，輸出沿用同一個鍵。平均根數的意義與限制見[執行計畫](execution_plan.md#方法選擇)。
