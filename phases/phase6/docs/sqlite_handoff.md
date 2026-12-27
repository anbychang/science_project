# Phase 6 SQLite 交接規格

狀態：[done: descriptive]。本頁定義 Phase 6 兩個 SQLite 的每個欄位與變數。方法與理由見[執行規格](plans/phase_6_execution_plan.md)。

檔案（本機重建，不納入 Git）：

- `phases/phase6/data/sqlite/swarm_a_phase6_beff_2023_2026.sqlite`（步驟 1）
- `phases/phase6/data/sqlite/swarm_a_phase6_storm_decay_2023_2026.sqlite`（步驟 2、3）

## 變數

| 名稱 | 意思 | 單位 | 存在哪裡 |
| --- | --- | --- | --- |
| `B_eff` | 密度積分換成半長軸下降的比例，三年一個 | m^2/kg | 步驟 1 `analysis_metadata.b_eff_m2_kg` |
| `K` | 從 block 起點累積的 `rho * sqrt(mu * a)` 梯形積分 | kg/m | 不保存 |
| `Δa_POD` | POD 半長軸相對 block 起點的變化 | m | `storm_decay_minute.observed_delta_a_m` |
| `Δa_model` | `-B_eff * K` | m | `predicted_m0_delta_a_m`、`predicted_ridge_delta_a_m` |
| M0 | 完整 MSIS 的一圈平均密度 | kg/m^3 | Phase 4，不另存 |
| Ridge | 平靜 MSIS 一圈平均 * `R_est` * `exp(G * H_orbit)` | kg/m^3 | 由 Phase 4、5 重算，不另存 |
| 總下降改善率 | `1 - (Ridge 每場總下降誤差的平均絕對值) / (M0 的)`，25 場等權；Phase 6 唯一的評分 | 無因次 | `analysis_metadata.decay_diff` |

### 完整算一次

`S20240511T0214`，數字都在步驟 2 的 SQLite：

```text
第一圈平均 -> 最後一圈平均（91 對相鄰圈）
POD 總下降   = -426.2 m
M0 誤差      = -170.1 m（高估下降）
Ridge 誤差   =  -66.6 m
25 場合起來：M0 平均絕對誤差 63.7 m，Ridge 37.2 m
總下降改善率 = 1 - 37.2 / 63.7 = 0.42
```

### 容易誤解的地方

- `storm_decay_minute.observed_delta_a_m` 是單一分鐘的值，帶約 60 m 的短週期殘差，不要逐分鐘和模型比。評分用一圈平均，已消掉它。
- 誤差都是「模型 - POD」。下降是負值，所以誤差大於 0 表示模型低估下降。
- `B_eff` 不是量到的 `C_D A / m`。

## beff_block

步驟 1 的每個連續 block 一列，共 35 列。鍵是 `block_index`。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `block_index` | INTEGER | 0 起的 block 序號 |
| `start_time_us`、`stop_time_us` | INTEGER | block 第一與最後一分鐘，UTC 微秒 |
| `minute_count` | INTEGER | block 的分鐘數 |
| `observed_delta_a_m` | REAL | block 結尾的 `Δa_POD`，m |
| `predicted_delta_a_m` | REAL | block 結尾的 `-B_eff * K`（L2 密度），m |

## storm_decay_minute

一場的一個分鐘一列，共 214,912 列。鍵是 `(storm_id, minute_time_us)`。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `storm_id` | TEXT | 磁暴場次 |
| `minute_time_us` | INTEGER | Phase 4 一圈平均的結束分鐘，UTC 微秒 |
| `block_index` | INTEGER | 該場內 0 起的 block 序號 |
| `observed_delta_a_m` | REAL | `Δa_POD`，m |
| `predicted_m0_delta_a_m`、`predicted_ridge_delta_a_m` | REAL | `Δa_model`，m |

## storm_decay

一場一列，共 25 列。鍵是 `storm_id`。總下降是該場 `orbit_score` 相鄰圈變化的加總，等於第一圈平均到最後一圈平均的下降。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `orbit_count` | INTEGER | 加總的相鄰圈數，85 至 91 |
| `observed_delta_a_m` | REAL | POD 總下降，m |
| `m0_error_m`、`ridge_error_m` | REAL | 模型總下降 - POD 總下降，m |

## orbit_score

相鄰兩個完整圈一列，共 2,262 列。鍵是 `(storm_id, orbit_end_time_us)`。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `orbit_end_time_us` | INTEGER | 後一圈的最後一分鐘，UTC 微秒 |
| `previous_orbit_end_time_us` | INTEGER | 前一圈的最後一分鐘 |
| `pod_mean_a_m` | REAL | 後一圈的 POD 平均 `a`（`u` 加權），m |
| `observed_delta_a_m` | REAL | 後一圈平均 - 前一圈平均，m |
| `m0_error_m`、`ridge_error_m` | REAL | 模型在兩個結尾分鐘之間的下降 - POD，m |

## analysis_metadata

兩個檔都有，`name`、`value` 兩欄。

| 檔 | 重要的 `name` |
| --- | --- |
| 步驟 1 | `b_eff_m2_kg`、`minute_count`、`point_count`、`block_count`、擬合殘差（`mean_absolute_error_m` 等）、來源指紋 |
| 步驟 2 | `b_eff_m2_kg`、`gain_per_nt`、`decay_diff`、`decay_diff_95`、`decay_mae_m`、`beff_sha256` 與來源指紋 |

實際範例見[資料血緣](lineage/storm_decay.md)。
