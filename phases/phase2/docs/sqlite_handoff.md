# Phase 2 三年 SQLite 交接規格

檔案為 `phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite`，範圍為 UTC `[2023-07-01, 2026-07-01)`。

## storm_window

一場一列，共 25 列。

| 欄位 | 型別與定義 |
| --- | --- |
| `storm_id` | TEXT，場次唯一鍵 |
| `start_time_us` | INTEGER，UTC Unix 微秒，包含起始分鐘 |
| `end_time_us` | INTEGER，UTC Unix 微秒，排除結束邊界 |

兩個時間都對齊 UTC 分鐘。Phase 3 讀取 Phase 1 中 `start_time_us <= minute_time_us < end_time_us` 的列。若窗口重疊，同一分鐘可屬於多場，輸出時用場次與分鐘共同識別。

## analysis_metadata

`method_version` 指定窗口交付方法，`phase1_minute_sha256` 指定建立窗口時使用的 Phase 1 分鐘庫。下游以相同的 Phase 1 分鐘庫取資料。
