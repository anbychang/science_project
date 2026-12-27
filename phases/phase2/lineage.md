# Phase 2 三年磁暴窗口血緣

狀態：[done]。本頁用第一場磁暴 `S20230805T0546`，示範輸入與輸出各長什麼樣子。

- 輸入：`phases/phase1/data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite`，只讀 `[2023-07-01, 2026-07-01)` 的列。
- 輸出：`phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite`。

欄位見[交接規格](sqlite_handoff.md)，方法見[執行規格](execution_plan.md)。

#### Phase 1 一分鐘資料 → 磁暴窗口 [done]

```text
prep_storm_windows.py -> build_storm_windows()

Phase 1 分鐘 SYM-H 與軌道相位 -> 25 場磁暴的起訖分鐘
```

```text
swarm_a_minute_features（欄位節錄）
{
  minute_time_us: 1691038920000000 (us)
  usable: 1
  sym_h_nt: -4.000e0 (nT)
  u_rad: 1.492e0 (rad)
}
```

```text
storm_window
{
  storm_id: S20230805T0546
  start_time_us: 1691038920000000 (us)
  end_time_us: 1691565300000000 (us)
}
```

輸入範例是這場窗口的第一分鐘，所以 `minute_time_us` 等於輸出的 `start_time_us`。兩者都是 UTC 分鐘標籤。`end_time_us` 不包含在窗口內。
