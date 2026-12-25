# Phase 2 三年 SQLite 交接規格

檔案為 `phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite`，範圍為 UTC `[2023-07-01, 2026-07-01)`。

## storm_window 與 storm_window_onset

兩張表對同一批 25 場磁暴各給一種起訖。一場一列，欄位相同，`storm_id` 一一對應。

| 表 | 起訖方法 |
| --- | --- |
| `storm_window` | 最深點前 31 圈、後 62 圈，按軌道相位切 |
| `storm_window_onset` | 最深點前 SYM-H 連續低於 −30 nT 那段的第一分鐘，到最深點後連續 6 小時 ≥ −30 nT 的第一分鐘 |

| 欄位 | 型別與定義 |
| --- | --- |
| `storm_id` | TEXT，場次唯一鍵 |
| `start_time_us` | INTEGER，UTC Unix 微秒，包含起始分鐘 |
| `end_time_us` | INTEGER，UTC Unix 微秒，排除結束邊界 |

兩個時間都對齊 UTC 分鐘。Phase 3 讀取 Phase 1 中 `start_time_us <= minute_time_us < end_time_us` 的列。若窗口重疊，同一分鐘可屬於多場，輸出時用場次與分鐘共同識別。

## analysis_metadata

這張表記錄本檔的出處，兩種起訖共用：

| name | 意義 |
| --- | --- |
| `method_version` | 窗口交付方法；下游建置時核對 |
| `phase1_minute_sha256` | 建立窗口時使用的 Phase 1 分鐘庫指紋；下游以相同的分鐘庫取資料 |
| `storm_window_orbits_before_after` | `storm_window` 的前後圈數，`31,62` |
| `storm_window_onset_level_nt` | `storm_window_onset` 的 SYM-H 門檻，`-30` |
| `storm_window_onset_recovery_hold_minutes` | `storm_window_onset` 的恢復須連續維持的分鐘數，`360` |

2026-12-25 加入 `storm_window_onset` 後重建本檔，`storm_window` 的 25 列不變。Phase 3 現行成果記錄的 Phase 2 指紋是重建前的檔案。
