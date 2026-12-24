# Phase 2 三年磁暴窗口血緣

來源是 Phase 1 的三年一分鐘 SQLite。輸出是 `phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite`。

#### Phase 1 一分鐘資料 → 磁暴窗口

```text
prep_storm_windows.py -> build_storm_windows()

Phase 1 分鐘 SYM-H 與軌道相位 -> 25 場磁暴的起訖分鐘
```

```text
swarm_a_minute_features（欄位節錄）
{
  minute_time_us: 1691038920000000 (us)
  usable: 1
  sym_h_nt: -4.000e+0 (nT)
  u_rad: 1.492e+0 (rad)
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
