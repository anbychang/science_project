# Phase 7 SQLite 交接規格

磁暴分數庫在 `phases/phase7/data/sqlite/swarm_a_phase7_storm_scores.sqlite`，本機重建，不納入 Git。以 `mode=ro` 讀取。Phase 7 沒有自己的原始庫或分鐘庫，分鐘資料直接唯讀 [Phase 1 分鐘表](../phase1/sqlite_handoff.md)。

## 檔案與鍵

| SQLite | 資料表 | 鍵 | 粒度 |
| --- | --- | --- | --- |
| `swarm_a_phase7_storm_scores.sqlite` | `storm_score` | `storm_id` | 每場磁暴，`2023h1` 與 `2026` 兩組在同一張表 |
| | `analysis_metadata` | `name` | 總分、逐場摘要與凍結參數 |

## 磁暴分數庫

`storm_score` 每場一列。2026-12-27 共 5 列：`2023h1` 4 列、`2026` 1 列。`2026` 組的列數依 Phase 1 的結束日而定。

| 欄位 | 型別 | 單位 | 說明 |
| --- | --- | --- | --- |
| `storm_id` | TEXT | - | `SYYYYMMDDTHHMM`，SYM-H 最低點 |
| `storm_set` | TEXT | - | `2023h1`：[2023-01-01, 2023-07-01)；`2026`：[2026-07-01, Phase 1 結束) |
| `segment_id` | INTEGER | - | 所在資料段，依時間排序，從 0 起 |
| `t0_time_us` | INTEGER | UTC Unix us | SYM-H 最低點 |
| `symh_min_nt` | REAL | nT | SYM-H 最低值 |
| `window_start_time_us`、`window_end_time_us` | INTEGER | UTC Unix us | Phase 2 窗口 [起, 終) |
| `log_r_near` | REAL | - | 截止點前第一段安靜 3 圈的 `ln R`（原欄名 `log_r_near2`） |
| `log_r_ridge` | REAL | - | 凍結 Ridge 的 `ln R_est` |
| `orbit_count` | INTEGER | - | 計分用的相鄰完整圈對數 |
| `observed_delta_a_m` | REAL | m | POD 總下降 |
| `m0_error_m`、`ridge_error_m` | REAL | m | 模型總下降 - POD 總下降 |
| `scored` | INTEGER | - | 1 = 計入總分 |
| `reason` | TEXT | - | 剔除原因；計分場為 NULL |

剔除的場次（`scored = 0`）只保留到算得出的欄位，其餘為 NULL。2026-12-27 的 5 場都計分。

`analysis_metadata` 的主要鍵：`decay_diff`、`decay_diff_95`、`decay_mae_m`、`ridge_closer_storms`、`per_storm`、`storms`、`three_year_check`、`frozen`、`kalman_start`、`status`，以及輸入庫的 `*_sha256`（`phase1`、`phase4`、`phase5`、`phase6_beff`）。`decay_diff`、`decay_diff_95`、`decay_mae_m`、`ridge_closer_storms` 用兩組全部的計分場。`per_storm` 逐場列出組名、SYM-H 最低值與 M0、Ridge 誤差。`storms` 記各組的計分場數。另有說明用的 `method_version`、`score`。
