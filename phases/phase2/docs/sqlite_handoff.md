# Phase 2 三年 SQLite 交接規格

狀態：[done]。

## 檔案與鍵

正式交付為[磁暴窗口庫](../data/sqlite/swarm_a_storm_windows_2023_2026.sqlite)。

| 資料表 | 鍵 | 粒度 |
| --- | --- | --- |
| `storm_window` | `storm_id` | 每場一列，共 25 場 |
| `analysis_metadata` | `name` | 每項建庫資訊一列 |

範圍為 UTC `[2023-07-01, 2026-07-01)`。

## storm_window

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `storm_id` | TEXT | 場次唯一鍵。格式是 `S` 加 `t0` 的 UTC 時間；`S20230805T0546` 表示 `t0` 是 2023-08-05 05:46 |
| `start_time_us` | INTEGER | 起始分鐘，UTC Unix 微秒，包含 |
| `end_time_us` | INTEGER | 結束邊界，UTC Unix 微秒，不包含 |

`t0` 是一場磁暴中 SYM-H 最低的分鐘。它只寫在 `storm_id` 裡，沒有自己的欄位。它不是磁暴開始的時刻，也不等於 `start_time_us`。

使用規則：

- 兩個時間都對齊 UTC 分鐘。
- Phase 3 讀取 Phase 1 中 `start_time_us <= minute_time_us < end_time_us` 的列。
- 若窗口重疊，同一分鐘可屬於多場。所以輸出時，用場次與分鐘共同識別一列。現有 25 場的窗口沒有重疊。

## analysis_metadata

`name`、`value` 兩欄，共 2 列。`value` 都是文字。

| 名稱 | 內容 |
| --- | --- |
| `method_version` | 產生窗口的方法，值為 `phase2_storm_windows_3y`；Phase 3 用它核對輸入 |
| `phase1_minute_sha256` | 建立窗口時使用的 Phase 1 分鐘庫指紋 |

下游必須用同一份 Phase 1 分鐘庫取資料。
