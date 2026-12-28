# Phase 5 SQLite 交接規格

狀態：[done: partial]。本頁定義 Phase 5 兩個 SQLite 的每個欄位、Phase 5 公式的每個變數，以及一場磁暴的 `R_est` 怎麼算。要讀這兩個檔或重算 `R_est` 時，看這頁。

## 檔案與鍵

正式交付為[倍率估計庫](data/sqlite/swarm_a_phase5_r_history_2023_2026.sqlite)。

| 資料表 | 鍵 | 粒度 |
| --- | --- | --- |
| `pseudo_sample` | `cutoff_time_us` | 每個假截止點一列，共 2,640 列 |
| `storm_history_test` | `storm_id` | 每場一列，共 25 場 |
| `analysis_metadata` | `name` | 每項建庫、驗證或來源資訊一列 |

[一圈倍率庫](data/sqlite/swarm_a_phase5_orbit_r_2023_2026.sqlite)供本階段第二步使用。

| 資料表 | 鍵 | 粒度 |
| --- | --- | --- |
| `minute_quiet_msis` | `time_us` | 每分鐘一列，共 1,578,240 列 |
| `minute_orbit_r` | `time_us` | 每個有效的一圈結束分鐘一列，共 1,480,454 列 |
| `analysis_metadata` | `name` | 每項建庫、驗證或來源資訊一列 |

## Phase 4 交接

Phase 5 以唯讀模式開啟 [Phase 4 磁暴密度擬合庫](../phase4/README.md#正式交付)。

| 資料表 | 使用方式 |
| --- | --- |
| `analysis_metadata` | 讀取方法、來源指紋、`gain_per_nt` 和 `tau_hours` |
| `storm_fit` | 用 `storm_id` 與 Phase 2 的窗口及 Phase 3 的平靜期連接，並讀取 Phase 4 的擬合倍率 |
| `storm_orbit_minute` | 按 `(storm_id, minute_time_us)` 讀取磁暴的一圈平均。第二步直接以這些資料評分 |

第一步只讀 Phase 1 分鐘表 2023-07-01 至 2026-07-01 的列，對這三年沿用 Phase 4 的一圈窗口，建立練習樣本所需的倍率序列。它用 Phase 4 保存的每個磁暴一圈分鐘核對結果。第二步再確認 25 場的評分分鐘重現 `ln R_after`。兩步輸出記錄 Phase 4 的檔案指紋。

## 公式

Phase 5 沿用 Phase 4 的模型，只換掉 `R` 的來源：

```text
rho_est[k,t] = rho_quiet_orbit[k,t] * R_est[k] * exp(G_fit * H_orbit[t])
ln R_est[k]  = ln R_near[k] + Ridge 修正量[k]
```

`k` 是磁暴場次，`t` 是一圈窗口的結束分鐘。`G_fit`、`tau_shared`、一圈平均與 `H_orbit` 的定義見 [Phase 4 交接規格](../phase4/sqlite_handoff.md#變數)。

## 變數

| 名稱 | 意思 | 怎麼得到 | 單位 | 存在哪裡 |
| --- | --- | --- | --- | --- |
| `log_r_orbit[t]` | 每分鐘的一圈 `ln R`：以 `t` 為結尾的一圈，觀測密度比平靜密度高多少，扣掉地磁活動的部分 | `ln(rho_l2_orbit / rho_quiet_orbit) - G_fit * H_orbit` | 無 | `minute_orbit_r.log_r_orbit` |
| 安靜圈 | 這一圈每一分鐘 `|H_shared| <= 100 nT` | 判斷 | 無 | `minute_orbit_r.quiet_orbit_100nt` |
| 截止點 | 能用的資料到這裡為止 | 磁暴：`t0 - 24 h`；練習題：假設的時刻 | UTC | `pseudo_sample.cutoff_time_us` |
| `R_after[k]` | 答案：截止點 + 95 分鐘以後最好的常數 R | 評分分鐘上 `log_r_orbit` 的平均，等於最小平方擬合 | 無 | `storm_history_test.log_r_after`（`ln`） |
| `R_near[k]` | 從截止點往前找到第一段安靜 3 圈的 R（原名 `R_near2`） | [執行規格](execution_plan.md#名稱) | 無 | `storm_history_test.log_r_near`、`pseudo_sample.log_r_near`（`ln`） |
| Ridge 修正量 | 依 12 個特徵把 `R_near` 往上或往下修多少 | 用 2,640 題練習題訓練的 Ridge | 無 | 不保存；`log_r_est - log_r_near` |
| `R_est[k]` | Phase 5 的估計 | `ln R_near + 修正量` | 無 | `storm_history_test.log_r_est`（`ln`） |

`R_quiet`、卡爾曼濾波與梯度提升的估計只當對手，一起存在 `storm_history_test`。卡爾曼濾波另外提供一個特徵：`kalman_minus_near` 是 Ridge 的 12 個特徵之一。

### 一圈 `ln R` 完整算一次

2024-02-10 00:00 UTC（`time_us` 1707523200000000），數字都在步驟 1 的 SQLite：

```text
該分鐘的平靜 MSIS（每分鐘，不是一圈平均） = 2.259e-12 kg/m^3
log_r_orbit                               = 0.0680
quiet_orbit_100nt                         = 1
```

`log_r_orbit = 0.068` 表示：這一圈扣掉地磁活動後，觀測密度比平靜密度高 `exp(0.068) - 1`，約 7%。

### `R_est` 完整算一次

`S20250930T0759`，數字在步驟 2 的 SQLite：

```text
ln R_near   = 0.1175
Ridge 修正  = -0.1056
ln R_est    = 0.1175 - 0.1056 = 0.0119
ln R_after  = -0.0769
評分 RMSE   = 0.244（R_near） -> 0.172（R_est）
```

修正量怎麼由 12 個特徵組成，見[報告](report.md#ridge-怎麼修正-r_near2)（報告沿用舊名 `R_near2`）。

### 容易誤解的地方

- `log_r_orbit` 在磁暴期間也有值。它不是「安靜時的 R」；只有 `quiet_orbit_100nt = 1` 的分鐘才是安靜圈。
- `R_near` 是往前找到的**第一段**安靜 3 圈，不是最安靜的 3 圈，也不限天數。
- `R_est` 不等於 Phase 4 的 `R_fit`。`R_fit` 用整個磁暴窗口擬合；`R_after` 只用截止點 + 95 分鐘以後的分鐘。
- `R_quiet` 不是特徵，也不是 `R_est` 的一部分。

## minute_quiet_msis

三年每分鐘一列，共 1,578,240 列。鍵是 `time_us`。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `time_us` | INTEGER | Phase 1 的 `minute_time_us`，UTC 微秒 |
| `rho_msis_quiet_kg_m3` | REAL | 該分鐘的平靜 MSIS 密度，用 Phase 3 `quiet_density_by_minute` 算，kg/m^3 |

## minute_orbit_r

有一圈平均的分鐘一列，共 1,480,454 列。鍵是 `time_us`，即窗口的結束分鐘。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `time_us` | INTEGER | 窗口的結束分鐘，UTC 微秒 |
| `log_r_orbit` | REAL | `log_r_orbit[t]`。現有範圍 -0.939 至 0.707，平均 -0.088 |
| `quiet_orbit_100nt` | INTEGER | 1 是安靜圈，0 不是。共 546,038 分鐘是 1 |

沒有列的分鐘共 97,786 個。其中 93,582 個是 `H_shared` 不存在（SME 缺值後重新開始，每段前 3 天不用），其餘是窗口內樣本不足 80%。

## pseudo_sample

一題練習題一列，共 2,640 列。鍵是 `cutoff_time_us`。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `cutoff_time_us` | INTEGER | 假截止點，UTC 微秒，每 6 小時一個 |
| `month` | INTEGER | `cutoff_time_us` 除以 30.4375 天取整，按月留一驗證用 |
| `target_log_r` | REAL | 答案：`[截止點 + 95 分鐘, 截止點 + 7,259 分鐘)` 的 `log_r_orbit` 平均 |
| 12 個特徵 | REAL | 定義見[執行規格](execution_plan.md#特徵12-個只用截止點以前的資料)；`quiet_mean_1d`、`_3d`、`_7d` 可為 NULL |

## storm_history_test

一場一列，共 25 列。鍵是 `storm_id`。`log_r_*` 都是自然對數。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `storm_id` | TEXT | 磁暴場次，沿用 [Phase 2](../phase2/sqlite_handoff.md) |
| `quiet_group` | INTEGER | Phase 3 平靜期分組，0 至 19；共用同一平靜期的磁暴同組。只供參考，配對比較是 25 場逐場 |
| `log_r_after` | REAL | `ln R_after` |
| `log_r_quiet` | REAL | `ln R_quiet` |
| `log_r_near` | REAL | `ln R_near`（3 圈版本，原欄名 `log_r_near2`） |
| `log_r_kalman` | REAL | 卡爾曼濾波在截止點的估計 |
| `log_r_est` | REAL | `ln R_est`，即 Ridge 的估計（2026-12-28 前欄名 `log_r_ridge`） |
| `log_r_boosting` | REAL | 梯度提升的估計 |
| `rmse_near`、`rmse_kalman`、`rmse_est`、`rmse_boosting` | REAL | 該場評分分鐘上的 `ln` 密度 RMSE，算法見下方。`rmse_est` 在 2026-12-28 前叫 `rmse_ridge` |

## 誤差怎麼算

```text
residual[k,t] = ln(rho_l2_orbit[t] / rho_est[k,t])
rmse[k]       = sqrt(該場評分分鐘 residual^2 的平均)
整體誤差      = sqrt(25 場 rmse^2 的平均)
```

評分分鐘是 Phase 4 `storm_orbit_minute` 中，時間在截止點 + 95 分鐘以後的分鐘，共 178,268 分鐘。每場權重相同。

## analysis_metadata

兩個檔都有，`name`、`value` 兩欄，`value` 都是文字。

步驟 1（10 列）：

| `name` | 定義 |
| --- | --- |
| `method_version` | `phase5_orbit_r` |
| `rule` | 一圈平均與安靜圈的規則 |
| `gain_per_nt`、`tau_hours` | 從 Phase 4 讀入的 `G_fit`、`tau_shared` |
| `quiet_msis_minutes`、`orbit_minutes`、`quiet_orbit_minutes` | 三張表的列數與安靜圈分鐘數 |
| `phase4_check` | 在 Phase 4 磁暴分鐘上與 `storm_orbit_minute` 的最大差 |
| `phase1_sha256`、`phase4_sha256` | 輸入檔的指紋 |

步驟 2（18 列）：

| `name` | 定義 |
| --- | --- |
| `method_version`、`status` | `phase5_r_history`；回頭估計，不是預報 |
| `pseudo_samples`、`target`、`features` | 練習題、答案與特徵的規則 |
| `kalman` | 選出的 `q`、`r` 與觀測數 |
| `cv` | 按月留一的規則：驗證月份前後的間隔 |
| `pseudo_rmse_log_r`、`ridge_alpha_cv` | 練習題上按月留一的 `ln R` 誤差 |
| `storm_scores` | 25 場的整體誤差與配對比較 |
| `msis_rmse_after_cutoff`、`best_constant_r_rmse_after_cutoff` | MSIS 與 `R_after` 的整體誤差 |
| `gain_per_nt` | `G_fit` |
| `orbit_r_sha256`、`phase1_sha256` 至 `phase4_sha256` | 輸入檔的指紋 |

參數的選擇理由見[執行規格](execution_plan.md#固定參數)，實際範例見[資料血緣](lineage.md)。
