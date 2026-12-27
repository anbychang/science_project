# Phase 3 三年平靜基準血緣

狀態：[done]。本頁用第一場磁暴 `S20230805T0546`，示範兩項輸出各從什麼資料算出。

- 輸入：`phases/phase1/data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite`（只讀 `[2023-07-01, 2026-07-01)` 的列）與 `phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite`。
- 輸出：`phases/phase3/data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite`。

欄位及重跑方式見 [Phase 3 首頁](README.md#正式交付)，方法見[執行規格](execution_plan.md)。

#### Phase 1 三年 SME、ap、SYM-H 與觀測密度 → 平靜期與平靜期 R [done]

```text
prep_quiet_baseline.py -> quiet_period_by_storm(), insert_quiet_r()

Phase 1 全部分鐘的 SME、ap_now、SYM-H，Phase 2 的場次
-> 每場第一個強 SYM-H 低點之前最近的平靜期
-> 平靜期內 ln(觀測密度 ÷ 平靜密度) 的平均，再取指數
```

```text
swarm_a_minute_features（Phase 1；平靜期第一分鐘；欄位節錄）
{
  minute_time_us: 1689823920000000 (us)
  sme_nt: 8.812e1 (nT)
  ap_now: 4.000e0
  sym_h_nt: -1.000e0 (nT)
  rho_l2_kg_m3: 3.940e-13 (kg/m^3)
}

quiet_r
{
  storm_id: S20230805T0546
  quiet_start_time_us: 1689823920000000 (us)
  quiet_end_time_us: 1689839880000000 (us)
  quiet_minute_count: 266
  quiet_density_multiplier: 8.137e-1
}
```

`quiet_density_multiplier` 就是平靜期 R。輸入範例是平靜期的第一分鐘，所以 `minute_time_us` 等於 `quiet_start_time_us`。`quiet_end_time_us` 不包含在平靜期內。

#### Phase 2 磁暴窗口與 Phase 1 分鐘資料 → 平靜密度 [done]

```text
prep_quiet_baseline.py -> quiet_density_by_minute(), insert_quiet_density()

Phase 2 磁暴起訖、Phase 1 的分鐘位置與太陽資料
-> 每個磁暴分鐘與平靜期分鐘的平靜模型密度（ap 固定為 4）
```

```text
storm_window（Phase 2）
{
  storm_id: S20230805T0546
  start_time_us: 1691038920000000 (us)
  end_time_us: 1691565300000000 (us)
}

swarm_a_minute_features（Phase 1；欄位節錄）
{
  minute_time_us: 1691038920000000 (us)
  pod_frame: ITRF
  x_m: 1.006e5 (m)
  y_m: 6.158e5 (m)
  z_m: 6.824e6 (m)
  f107_sfu: 1.729e2 (sfu)
  f107a_sfu: 1.624e2 (sfu)
}

quiet_density
{
  storm_id: S20230805T0546
  minute_time_us: 1691038920000000 (us)
  rho_msis_quiet_kg_m3: 8.396e-13 (kg/m^3)
}
```

範例是這場窗口的第一分鐘。輸出沿用 Phase 1 的 UTC 分鐘標籤，再加上 `storm_id` 作為鍵。平靜期分鐘的平靜密度只用來算 R，不寫入 `quiet_density`。
