# Phase 7 SQLite 交接規格

三個 SQLite 都在 `phases/phase7/data/sqlite/`，本機重建，不納入 Git。以 `mode=ro` 讀取。

## 檔案與鍵

| SQLite | 資料表 | 鍵 | 粒度 |
| --- | --- | --- | --- |
| `swarm_a_phase7_raw_2014_2023.sqlite` | 同 [Phase 0 原始庫](../phase0/sqlite_handoff.md) | 同 Phase 0 | 2014-11-21 至 2023-05-12；只有資料段內的日子有 POD 與 L2 |
| `swarm_a_phase7_minutes_2014_2023.sqlite` | `swarm_a_minute_features` | `minute_time_us` | 每個資料段的每一分鐘 |
| | `segment` | `segment_id` | 每個資料段 |
| | `analysis_metadata` | `name` | 建置紀錄 |
| `swarm_a_phase7_storm_scores_2014_2023.sqlite` | `storm_score` | `storm_id` | 每場磁暴 |
| | `analysis_metadata` | `name` | 總分與凍結參數 |

## 分鐘庫

`swarm_a_minute_features` 的 46 欄與型別同現行 [Phase 1 程式](../phase1/sqlite_handoff.md)的輸出，共 1,451,520 列。不同資料段之間沒有分鐘列；讀取時依 `segment` 的範圍切開，每段是一個沒有缺分鐘的時鐘。

| 欄位 | 型別 | 單位 | 說明 |
| --- | --- | --- | --- |
| `segment_id` | INTEGER | - | 0 到 14，依時間排序 |
| `start_time_us` | INTEGER | UTC Unix us | 資料段起點，含 |
| `stop_time_us` | INTEGER | UTC Unix us | 資料段終點，不含 |

## 磁暴分數庫

`storm_score` 每場一列，共 24 列。

| 欄位 | 型別 | 單位 | 說明 |
| --- | --- | --- | --- |
| `storm_id` | TEXT | - | `SYYYYMMDDTHHMM`，SYM-H 最低點 |
| `segment_id` | INTEGER | - | 所在資料段 |
| `t0_time_us` | INTEGER | UTC Unix us | SYM-H 最低點 |
| `symh_min_nt` | REAL | nT | SYM-H 最低值 |
| `window_start_time_us`、`window_end_time_us` | INTEGER | UTC Unix us | Phase 2 窗口 [起, 終) |
| `log_r_near2` | REAL | - | 截止點前第一段安靜 3 圈的 `ln R` |
| `log_r_ridge` | REAL | - | 凍結 Ridge 的 `ln R_est` |
| `orbit_count` | INTEGER | - | 計分用的相鄰完整圈對數 |
| `observed_delta_a_m` | REAL | m | POD 總下降 |
| `m0_error_m`、`ridge_error_m` | REAL | m | 模型總下降 - POD 總下降 |
| `scored` | INTEGER | - | 1 = 計入總分 |
| `reason` | TEXT | - | 剔除原因；計分場為 NULL |

剔除的場次（`scored = 0`）只保留到算得出的欄位，其餘為 NULL。目前 24 場都計分。

`analysis_metadata` 的主要鍵：`decay_diff`、`decay_diff_95`、`decay_mae_m`、`ridge_closer_storms`、`storms`、`three_year_check`、`frozen`、`kalman_start`、`status`，以及輸入庫的 `*_sha256`。
