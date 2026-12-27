# Phase 5：用三年的平常日子學每場磁暴的 R

狀態：[done: partial]，2026-12-27。本方法原為 Trial 27，2026-12-27 改為 Phase 5 主線。共用術語見 [GLOSSARY.md](../../GLOSSARY.md)。

## 這個階段做什麼

Phase 5 回答一個問題：**只用截止點（t0 - 24 h）以前的資料，能不能估出每場磁暴的 R？**

[Phase 4](../phase4/README.md#模型與變數) 的 R 是用整場的 L2 擬合出來的。只拿 25 場磁暴來學怎麼估 R，樣本太少，學了反而變差（Trial 14 到 26）。所以 Phase 5 改在三年的平常日子出大量練習題來學，最後只拿 25 場磁暴考一次。

```text
Phase 1 分鐘表 + Phase 3 平靜 MSIS + Phase 4 的 G、tau、一圈平均
  -> 步驟 1：三年每一分鐘都算一圈 ln R，標出安靜圈
  -> 步驟 2：在遠離磁暴的時間放 2,640 個假截止點
       特徵 = 截止點以前的 12 個數字；答案 = 截止點之後約 5 天的平均 ln R
  -> 按月留一驗證（驗證月份前後留間隔），選出 Ridge
  -> 代入 25 場磁暴真正的截止點，只考一次
```

## 正式交付

兩個 SQLite（本機，不納入 Git）：

| 檔案 | 表 | 用途 | 列數 |
| --- | --- | --- | ---: |
| `data/sqlite/swarm_a_phase5_orbit_r_2023_2026.sqlite` | `minute_quiet_msis` | 三年每分鐘的平靜 MSIS | 1,578,240 |
| | `minute_orbit_r` | 每分鐘的一圈 `ln R` 與是否為安靜圈 | 1,480,454 |
| `data/sqlite/swarm_a_phase5_r_history_2023_2026.sqlite` | `pseudo_sample` | 練習題：月份、答案與 12 個特徵 | 2,640 |
| | `storm_history_test` | 25 場各方法的 `ln R` 與評分 RMSE | 25 |
| 兩者 | `analysis_metadata` | 規則、分數與來源指紋 | 10、18 |

下游要用的是 `storm_history_test.log_r_ridge`，也就是每場的 `ln R_est`。

## 模型與變數

```text
rho_est[k,t] = rho_quiet_orbit[k,t] * R_est[k] * exp(G_fit * H_orbit[t])
ln R_est[k]  = ln R_near2[k] + Ridge 修正量[k]
```

`G_fit`、`tau_shared`、`H_orbit` 與一圈平均沿用 Phase 4，不重新擬合。

| 名稱 | 一句話的意思 | 值 |
| --- | --- | --- |
| `log_r_orbit[t]` | 以分鐘 `t` 為結尾的一圈，扣掉地磁活動後的 `ln(L2 / 平靜 MSIS)` | 三年每分鐘一個 |
| `R_near2[k]` | 從截止點往前找到的第一段安靜 3 圈的 R | 每場一個 |
| Ridge 修正量 | 依 12 個特徵，把 `R_near2` 往上或往下修多少 | -0.106 至 +0.238 |
| `R_est[k]` | Phase 5 的估計 | 每場一個 |
| `R_after[k]` | 答案：截止點 + 95 分鐘以後最好的常數 R | 每場一個 |

每個欄位與變數的完整定義見 [SQLite 交接規格](docs/sqlite_handoff.md)。12 個特徵、為什麼答案是平均、為什麼是 +95 分鐘與約 5 天，見[執行規格](docs/plans/phase_5_execution_plan.md)。

## 結果與驗證

25 場磁暴，截止點 + 95 分鐘以後的對數密度 RMSE，每場權重相同：

| 方法 | 密度誤差 |
| --- | ---: |
| MSIS（不修正） | 0.235769 |
| `R_quiet` | 0.223897 |
| `R_near2` | 0.172412 |
| `R_near` | 0.168025 |
| **`R_est`（Ridge）** | **0.160231** |
| 最好的常數 R（`R_after`） | 0.112381 |

- Ridge 用練習題選定及訓練，再在 25 場磁暴上評分。練習題的答案時段避開磁暴評分時段。[資料重疊與評估限制](reports/phase5_audit.md#4-資料重疊)
- Ridge 學到的主要規律是：最近的 R 會往長期平均退回去。[詳細](reports/phase_5_report.md#ridge-怎麼修正-r_near2)
- 建置時會確認步驟 1 與 Phase 4 一致（最大差 4.16e-11），練習題的答案與 `R_after` 一致（差 < 1e-6），SQLite 完整，以及特徵不看截止點以後的資料。[詳細](reports/phase5_audit.md#結論)

## 使用前要知道

- **結果屬於回溯評估。** Phase 4 用全部 25 場決定共用增益與響應時間。部分練習題的輸入也可能用到磁暴期間的 L2。
- **還不能說比 `R_near` 好。** 25 場逐場配對比較，15/25 場變好，但平均 MSE 差只有標準誤的一半。[詳細](reports/phase5_audit.md#1-對-r_near-的優勢在雜訊範圍內)
- **R 很極端的磁暴會修錯。** Ridge 只會往平均拉；25 場中有 10 場修錯方向。[詳細](reports/phase5_audit.md#2-ridge-只會往平均拉)
- **`R_est` 不等於 Phase 4 的 `R_fit`。** `R_fit` 用整個磁暴窗口擬合，`R_after` 只用截止點 + 95 分鐘以後。
- **Phase 6 還沒有讀本 Phase。** 它目前讀 Trial 28 與 Trial 29 的舊輸出。[詳細](reports/phase5_audit.md#下游與保存研究)

## 重跑

從專案根目錄依序執行。新檔驗證通過後，直接取代同名的舊檔。重建 Phase 4 後，本 Phase 兩步都要重跑。

```powershell
python -B phases/phase5/code/prep_orbit_r.py
```

步驟 1 是重負載：要算約 158 萬分鐘的平靜 MSIS，約 10 分鐘。

```powershell
python -B phases/phase5/code/prep_r_history.py
```

步驟 2 約 3 分鐘。

測試：

```powershell
python -m pytest phases/phase5 -q
```

`code/load_r_estimate_inputs.py`、`code/calc_storm_score.py`、`code/calc_r_near.py` 也供 Trial 14 到 26 使用；改它們之後要跑 `python -m pytest phases/phase5-trial -q`。

## 保存研究

- 舊的 Phase 5（不用同場 L2 的 GPR 判定）改為 [Trial 28](../phase5-trial/trial28/README.md)。
- Phase 5 V2（Phase 4 B 事件 R 的 Ridge）改為 [Trial 29](../phase5-trial/trial29/README.md)。
- 走到本方法之前的 Trial 1 到 29 見 [Trial 索引](../../docs/trial_index.md)。

這些 Trial 都保留原本的檔案和結果，不由本 Phase 重建。

## 要看細節

| 想知道什麼 | 看哪份 |
| --- | --- |
| 每個欄位與變數的定義 | [SQLite 交接規格](docs/sqlite_handoff.md) |
| 名稱、練習題、特徵、模型與考試方式 | [執行規格](docs/plans/phase_5_execution_plan.md) |
| 輸入與輸出的實際資料範例 | [資料血緣](docs/lineage/r_history.md) |
| 方法與結果的完整說明 | [Phase 5 報告](reports/phase_5_report.md) |
| 疑點、限制與核對 | [Phase 5 審查](reports/phase5_audit.md) |
