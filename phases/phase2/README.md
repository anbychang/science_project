# Phase 2：找出 25 場磁暴的起訖

狀態：[done]。

## 這個階段做什麼

Phase 2 回答一個問題：三年裡有哪幾場磁暴，每場要分析哪一段時間？

它讀 [Phase 1 的一分鐘表](../phase1/docs/sqlite_handoff.md)，用 SYM-H 找磁暴。SYM-H 是地磁指數，磁暴越強，數值越低。三年共找到 25 場。每場以 SYM-H 最低的時刻 `t0` 為基準，取前 31 圈到後 62 圈軌道，作為這場的窗口。

結果只有每場的編號與起訖。Phase 3 依這份起訖，從 Phase 1 取所需的分鐘資料。

```text
Phase 1 分鐘表（SYM-H、軌道相位）
  -> 找出 SYM-H 低於 -100 nT 的低點，合併成 25 場
  -> 每場取 t0 前 31 圈、後 62 圈
  -> storm_window：25 場的編號與起訖
```

## 正式交付

[三年磁暴窗口 SQLite](data/sqlite/swarm_a_storm_windows_2023_2026.sqlite) 的 `storm_window` 表共有 25 列。

| 欄位 | 用途 |
| --- | --- |
| `storm_id` | 場次編號，主鍵；例如 `S20230805T0546` 的 `t0` 是 2023-08-05 05:46 UTC |
| `start_time_us` | UTC 起始分鐘，包含 |
| `end_time_us` | UTC 結束邊界，不包含 |

25 場起訖與原先一致，共對齊 217,912 個場次分鐘。同檔另有 `analysis_metadata` 表，記錄方法與來源指紋。

## 使用前要知道

- **終點不包含。** 取資料時用 `start_time_us <= minute_time_us < end_time_us`。
- **場數對門檻敏感。** 門檻是 −100 nT；改成 −95 nT 會變成 31 場。結論只能寫成「在這 25 場上」。[詳細](reports/phase2_audit.md#1-磁暴數量對門檻很敏感)
- **`S20240511T0214` 的恢復期被切掉。** 它是三年最強的一場。計算每場總量時，這場會偏低。[詳細](reports/phase2_audit.md#7-沿用現行窗口的影響)
- **窗口開頭不一定平靜。** 有 4 場在窗口開始前，已出現低於 −100 nT 的低點。不要把窗口開頭當成磁暴前的平靜狀態。[詳細](reports/phase2_audit.md#7-沿用現行窗口的影響)

## 重跑

從專案根目錄執行。新檔驗證通過後，直接取代同名的舊檔；輸出不可指到 Phase 1 分鐘庫。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase2.code.prep_storm_windows
```

## 要看細節

| 想知道什麼 | 看哪份 |
| --- | --- |
| 怎麼找磁暴、怎麼取窗口 | [執行規格](docs/plans/phase_2_execution_plan.md) |
| 表的欄位、型別與使用規則 | [SQLite 交接規格](docs/sqlite_handoff.md) |
| 輸入與輸出的實際資料範例 | [資料血緣](docs/lineage/storm_windows.md) |
| 疑點、限制與必做的敏感度檢查 | [Phase 2 審查](reports/phase2_audit.md) |
| 現行交接的唯讀驗證 | [整理與複查紀錄](../../reports/three_year_chain_check.md#三年-phase-03-唯讀複查) |
| 程式與文件的關係 | [Graphify](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md) |
