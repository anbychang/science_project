# Phase 5 Trial 22：Ridge 用 R_quiet 與 R_near 學出 R_est

狀態：[done: positive]，2026-12-26。依事先固定的挑選規則，t0 - 24 h 之後的外層對數密度 RMSE 是 **0.160378**，比 `R_quiet`（0.210643）和直接用 `R_near`（0.167152）都好。20 次外層都選同一個模型：`d_log_r_near` 與 `near_found` 的 Ridge，懲罰強度 10。這補上了 MSIS 到 `R_fit` 差距的約 62%。限制：`R_near` 的天數與門檻是看過 Trial 21 結果才定的。

## 名稱

依 [Phase 5 計畫的時間與 R 名稱](../../trial28/docs/plans/phase_5_execution_plan.md#時間與-r-的名稱)：t0 是 `storm_id` 上的時間，截止點是 t0 - 24 h。

- `R_quiet`：Phase 3 平靜期 R。
- `R_near`：`[t0 - 48 h, t0 - 24 h)` 內整圈 `|H|` <= 100 nT 的一圈平均算出的 R，做法同 [Trial 21](../../trial21/reports/trial21_near_quiet_report.md#做法)。
- `R_fit`：Phase 4 擬合 R。
- `R_est[模型]`：模型的輸出。

## 特徵（4 個，看分數前固定）

| 特徵 | 定義 |
| --- | --- |
| `d_log_r_near` | `ln R_near - ln R_quiet`；沒有安靜圈時為 0 |
| `near_found` | 有安靜圈為 1，沒有為 0（25 場中 16 場為 1） |
| `quiet_age_days` | 平靜期結束到截止點的天數 |
| `log_r_quiet` | `ln R_quiet` |

## 目標與評分

- **評分分鐘**：t0 - 24 h + 95 分鐘以後的 Phase 4 一圈平均分鐘，共 178,268 分鐘。每一圈都不含截止點以前的 L2。
- **訓練目標**：`y = ln R_after - ln R_quiet`。`R_after` 是在評分分鐘上讓誤差最小的固定 R，也就是只用截止點以後分鐘擬合的 `R_fit`。這樣目標不含 `R_near` 用到的 L2。它跟 Phase 4 `R_fit` 的分數只差 0.0015（0.112381 對 0.113905）。
- **預測**：`ln R_est = ln R_quiet + y_est`。

## 候選與挑選

- Trial 14 的候選用在 4 個特徵上：M0、M1、4 個 M2、6 組兩特徵 M3 各配懲罰強度 0.1、1、10；另加四特徵 Ridge 配 3 個懲罰強度。共 27 個。
- 挑選與 [Trial 17](../../trial17/README.md) 相同：外層 20 個平靜期組留一組；內層用 `ln R` 的均方誤差，逐組相減，在一個標準誤以內選最簡單的。簡單程度只看模型等級 M0 < M1 < M2 < M3，修正了 Trial 21 的順序問題。

## 結果（t0 - 24 h 之後的分鐘）

| 方法 | 對數密度 RMSE |
| --- | ---: |
| MSIS（對手，`R = 1`） | 0.235769 |
| `R_est[M0] = R_quiet` | 0.210643 |
| 直接用 `R_near` | 0.167152 |
| **`R_est[Ridge]`，事先固定的規則** | **0.160378** |
| 同樣候選，Trial 14 規則 | 0.195591 |
| `R_fit`（天花板） | 0.113905 |

- 20 次外層都選 `M3 {d_log_r_near, near_found}`，懲罰強度 10。`ln R` 誤差 0.1144，`R_quiet` 是 0.1712。
- Trial 14 規則的分數不穩，因為它的標準誤包含各組之間的差異：15 次選 `M2 {d_log_r_near}`，4 次選同一個 Ridge，1 次選 `M2 {near_found}`。

## 最終模型（全部 25 場擬合）

換回原單位後：

```text
有安靜圈：ln R_est = 0.45 * ln R_quiet + 0.55 * ln R_near + 0.060
沒有安靜圈：ln R_est = ln R_quiet - 0.074
```

- 有近期安靜圈時，模型大約各相信一半，稍微偏向 `R_near`。
- 沒有近期安靜圈時，模型把 `R_quiet` 往下修約 7%。

## 穩定度檢查

| 比較 | 組數變好 | 組平均 MSE 差 | 場數變好 |
| --- | ---: | ---: | ---: |
| 對 `R_quiet` | 13/20 | -0.0128，標準誤 0.0053 | 17/25 |
| 對直接用 `R_near` | 10/20 | -0.0027，標準誤 0.0029 | 14/25 |

- 有安靜圈的 16 場：RMSE 0.156（`R_quiet` 0.224）。沒有的 9 場：0.167（`R_quiet` 0.184）。
- 對 `R_quiet` 的改善約為 2.4 個標準誤，各組大多一致。對直接用 `R_near` 的改善則在雜訊範圍內。

## 結論

- 這是 Phase 5 第一個依事先固定規則、穩定贏過 `R_quiet` 的方法。
- 主要的進步來自 `R_near` 本身；Ridge 再學出「兩個 R 各取一半」和「找不到安靜圈時往下修」，多改善了一點。

## 限制

- `R_near` 的 1 d 與 100 nT 是看過 Trial 21 的 12 種組合後才選的，這部分有看過答案。
- 資料條件比原規格寬：用到 t0 - 48 h 到 t0 - 24 h 的 L2。
- 只有 25 場、20 組；`G`、`tau` 用全部 25 場決定，也包含評分分鐘。
- 這是磁暴結束後的回頭估計，不是預報。

## 資料與重算

SQLite `data/sqlite/swarm_a_phase5_trial22_ridge_near.sqlite`（本機，不納入 Git），表與 Trial 14 相同（`storm_r_feature` 的 `log_r_ratio` 是本試驗的目標 `y`）。從專案根目錄執行 `python -B phases/phase5-trial/trial22/code/prep_trial22_ridge_near.py`；它借用 Trial 14、17、20、21 的程式，會讀完整 SME 時鐘。
