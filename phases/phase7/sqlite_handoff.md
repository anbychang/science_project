# Phase 7 SQLite 交接規格

磁暴分數庫在 `phases/phase7/data/sqlite/swarm_a_phase7_storm_scores.sqlite`。它在本機重建，不納入 Git，以 `mode=ro` 讀取。

Phase 7 沒有自己的原始庫或分鐘庫。分鐘資料直接唯讀 [Phase 1 分鐘表](../phase1/sqlite_handoff.md)。

## 檔案與鍵

| SQLite | 資料表 | 鍵 | 粒度 |
| --- | --- | --- | --- |
| `swarm_a_phase7_storm_scores.sqlite` | `storm_score` | `storm_id` | 每場磁暴，`2023h1` 與 `2026` 兩組在同一張表 |
| | `orbit_score` | `storm_id`、`orbit_end_time_us` | 每場每個相鄰完整圈對 |
| | `storm_minute` | `storm_id`、`minute_time_us` | 每場 Phase 2 窗口內每分鐘 |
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
| `log_r_est` | REAL | - | 凍結 Ridge 的 `ln R_est` |
| `orbit_count` | INTEGER | - | 計分用的相鄰完整圈對數 |
| `observed_delta_a_m` | REAL | m | POD 總下降 |
| `m0_error_m`、`ridge_error_m` | REAL | m | 模型總下降 - POD 總下降 |
| `scored` | INTEGER | - | 1 = 計入總分 |
| `reason` | TEXT | - | 剔除原因；計分場為 NULL |

剔除的場次（`scored = 0`）只保留到算得出的欄位，其餘為 NULL。2026-12-27 的 5 場都計分。

`orbit_score` 與 [Phase 6 同名表](../phase6/sqlite_handoff.md#orbit_score)同欄位。每場各列加總等於 `storm_score` 的總下降與誤差。2026-12-27 共 444 列。

- `previous_orbit_end_time_us`、`orbit_end_time_us`：圈對前後兩圈的結束時刻，UTC Unix us。
- `pod_mean_a_m`：後一圈的 POD 平均半長軸，m。
- `observed_delta_a_m`：兩圈之間的 POD 變化，m。
- `m0_error_m`、`ridge_error_m`：該圈對的模型變化 - POD 變化，m。

`storm_minute` 供報告算窗口內的密度比值，也供檢查；出圖程式不讀它。欄位是 `sym_h_nt`（nT），以及截至該分鐘一整圈的平均密度 `rho_l2_orbit_kg_m3`（L2）、`rho_m0_orbit_kg_m3`（MSIS）、`rho_ridge_orbit_kg_m3`（Ridge），單位 kg/m³。該分鐘沒有有效的一圈平均時，密度為 NULL；SYM-H 缺值時 `sym_h_nt` 為 NULL。2026-12-27 共 43,561 列。

`analysis_metadata` 共 16 個鍵：

- 總分：`decay_diff`、`decay_diff_95`、`decay_mae_m`、`ridge_closer_storms`。這四個用兩組全部的計分場。
- 逐場與場數：`per_storm` 逐場列出組名、SYM-H 最低值與 M0、Ridge 誤差；`storms` 記各組的計分場數。
- 方法與核對：`three_year_check`、`frozen`、`kalman_start`、`status`、`method_version`、`score`。
- 輸入庫雜湊：`phase1_sha256`、`phase4_sha256`、`phase5_sha256`、`phase6_beff_sha256`。
