# Phase 2：找出 25 場磁暴的起訖

狀態：[done]。

## 這個階段做什麼

用 SYM-H 地磁指數找磁暴。每場從最深的 SYM-H 低點往前取 31 圈、往後取 62 圈，定為分析窗口。

## SQLite 交接

**輸入**是 [Phase 1 的正式分鐘表](../phase1/README.md#正式交付)（只讀 2023-07-01 至 2026-07-01 的列），使用 SYM-H、`usable` 與軌道相位 `u_rad`。

### 正式交付

| SQLite | 交接表 | 讀取方 |
| --- | --- | --- |
| [磁暴窗口庫](data/sqlite/swarm_a_storm_windows_2023_2026.sqlite) | `storm_window`、`analysis_metadata` | Phase 3、5、6 |

窗口表每場一列，共 25 列。

## 使用前要知道

- 依 `start_time_us <= minute_time_us < end_time_us` 取 Phase 1 分鐘。
- 場數受門檻影響。部分窗口截掉恢復期，部分窗口開頭已有地磁活動。影響見[審查報告](report.md#7-沿用現行窗口的影響)。

## 重跑

從專案根目錄執行。新檔驗證通過後，取代原輸出。輸出路徑須與 Phase 1 分鐘庫不同。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase2.code.prep_storm_windows
```

## 測試

```powershell
python -m pytest phases/phase2/tests -q
```

## 檔案入口

| 類別 | 入口 |
| --- | --- |
| 程式與測試 | [找磁暴](code/calc_symh_storm_events.py)、[取窗口](code/calc_storm_window.py)、[建庫](code/prep_storm_windows.py)、[測試](tests/) |
| 圖 | [程式關係圖](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md) |
| SQLite | [正式交付](#正式交付) |
| Markdown | [交接規格](sqlite_handoff.md)、[執行規格](execution_plan.md)、[資料血緣](lineage.md)、[審查報告](report.md) |
