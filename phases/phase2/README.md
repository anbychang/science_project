# Phase 2 三年磁暴窗口

Phase 2 讀取 [Phase 1 的一分鐘表](../phase1/docs/sqlite_handoff.md)，找出 25 場磁暴及各自的分析窗口。

## 現行交付

[三年磁暴窗口 SQLite](data/sqlite/swarm_a_storm_windows_2023_2026.sqlite) 有兩張窗口表，各 25 列，欄位相同，`storm_id` 一一對應：

- `storm_window`：最深點前 31 圈、後 62 圈。Phase 3 讀這張。
- `storm_window_onset`：SYM-H 低於 −30 nT 的第一分鐘，到連續 6 小時恢復到 −30 nT 以上的第一分鐘。目前沒有下游讀它。

兩張表的欄位：

| 欄位 | 用途 |
| --- | --- |
| `storm_id` | 場次編號，主鍵 |
| `start_time_us` | UTC 起始分鐘，包含 |
| `end_time_us` | UTC 結束邊界，不包含 |

Phase 3 按 `storm_window` 從 Phase 1 取所需的分鐘資料。25 場起訖與原先一致，可對齊 217,912 個場次分鐘。

[SQLite 交接規格](docs/sqlite_handoff.md) · [執行規格](docs/plans/phase_2_execution_plan.md) · [資料血緣](docs/lineage/storm_windows.md) · [Graphify](graphify-out/graph.html)

現行交接的唯讀驗證見[工作狀態](../../docs/work_state.md#三年-phase-03-唯讀複查)。疑點審查見[Phase 2 審查](reports/phase2_audit.md)。

## 重跑

從專案根目錄執行。新檔驗證通過後，直接取代同名的舊檔；輸出不可指到 Phase 1 分鐘庫。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase2.code.prep_storm_windows
```
