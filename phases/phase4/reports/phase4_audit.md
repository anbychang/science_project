# Phase 4 疑點審查

日期：2026-12-25。狀態：[done]。只找疑點，資料與程式都沒有改。數字都由唯讀查詢得到；分鐘殘差由 Phase 4 的參數，從 Phase 1 與 Phase 3 重算。

## 結論

**一句話：輸出與公式、輸入一致；但模型在磁暴最強時偏低，`R_fit` 也不能直接讀成 MSIS 的偏差。**

Phase 4 輸出 `storm_fit` 與 `analysis_metadata`，見 [Phase 4 首頁](../README.md#正式交付)。公式與變數見[交接規格](../docs/sqlite_handoff.md#變數)。本報告的 R、G、τ、H，沒有另外註明時，都指正式 Phase 4 的 `R_fit`、`G_fit`、`tau_shared`、`H_shared`。保存研究的值寫 `R_4A`、`tau_4A`、`R_4B`、`tau_4B`；重掃時的候選響應時間寫 `tau`。

已核對：

- SQLite 完整性檢查 `ok`。`storm_fit` 25 列，與 Phase 3 場次相同。
- 磁暴窗口共 217,912 分鐘。217,613 分鐘參與擬合；299 分鐘沒有觀測，不參與。
- 從 Phase 1 與 Phase 3 重擬，G 與 25 場等權 RMSE（0.181895）都與 metadata 相同，R 的最大相對差是 0。
- G 改大或改小 1%，RMSE 都變大（0.181907），所以存下的 G 是最佳值。

## 已知限制

影響最大的是第 1 與第 3 項。

### 1. 殘差有固定的時間形狀

以場次名稱的時間（最深 SYM-H 點）為 t0，每 12 小時平均殘差 `ln(觀測／擬合)`：

| 相對 t0（小時） | 平均殘差 | RMS |
| --- | ---: | ---: |
| −48 至 −36 | −0.036 | 0.166 |
| −36 至 −24 | −0.011 | 0.162 |
| −24 至 −12 | +0.006 | 0.180 |
| −12 至 0 | +0.047 | 0.251 |
| 0 至 +12 | +0.088 | 0.261 |
| +12 至 +24 | +0.039 | 0.197 |
| +24 至 +36 | −0.037 | 0.167 |
| +36 至 +48 | −0.050 | 0.153 |
| +48 至 +60 | −0.040 | 0.142 |
| +60 至 +72 | −0.015 | 0.150 |
| +72 至 +84 | +0.002 | 0.147 |
| +84 至 +96 | +0.006 | 0.163 |

- 模型在磁暴最強時低估約 8%（觀測是擬合的 exp(0.088) = 1.09 倍），在恢復期 1 至 2.5 天高估約 4% 至 5%。
- 誤差也集中在 t0 前後 12 小時。
- SME 低於 65 nT（H < 0）的 5,110 分鐘，平均殘差 −0.112，模型高估約 12%。

一個記憶時間加一個線性增益，無法同時描述急升與恢復。這是同批資料的回溯擬合，不能當成預報能力。

### 2. 殘差高度連續

同一場內，相鄰分鐘殘差的相關係數中位數是 0.993。所以 217,613 分鐘不代表有 217,613 個獨立證據。RMSE 本身沒有錯，但 G 與 R 的不確定度要以場次為單位估計：

| 方法 | G（/nT） |
| --- | --- |
| 25 場全部 | 0.000736704 |
| 逐場留一（拿掉一場重擬），範圍 | 0.000725879 至 0.000758201 |
| 逐場留一的 jackknife 標準誤 | 0.000032（約 4.3%） |
| 以場次重抽 300 次，95% 範圍 | 0.000689 至 0.000804（約 −7% 至 +9%） |

- 拿掉 S20231105T1654 時 G 最小，拿掉 S20240511T0214 時 G 最大。
- 正式表不存 G 與 R 的不確定度。
- 這些仍是同批資料內的估計，不是獨立預報誤差。

### 3. R 混合了多種來源

25 場的 R 是 0.614 至 1.437，中位數 0.907，19 場小於 1。R 是「H = 0 時，觀測對平靜密度的倍率」，同時吸收了：

- MSIS 在這段期間的系統偏差；
- 平靜密度用 ap = 4，而 H = 0 對應 SME 65 nT（約 ap 0 至 2）的差距，見 [Phase 3 審查](../../phase3/reports/phase3_audit.md#平靜值的出處)；
- 平靜密度與觀測密度的位置差（約 0.8%），見 [Phase 3 審查](../../phase3/reports/phase3_audit.md#資料與參數)第 8 項；
- 第 1 項時間形狀誤差中，每場平均的部分。

所以 R 不能直接讀成「MSIS 的偏差」或「磁暴前的密度水準」。R 與磁暴前平靜期 R（`R_quiet`）的比較見 [Phase 3 審查](../../phase3/reports/phase3_audit.md#phase-4-使用平靜期-r-的效果)：兩者相關係數 0.68；固定用 `R_quiet` 時，誤差高 37%。

### 4. 共同 τ 的證據

`tau_shared` 固定為 4.75 小時，來自兩份保存研究。兩者都用軌道相位平均密度：

- [Phase 4 A](../../phase4-a/reports/trial4_joint_fit_tau15_report.md)：只放開每場倍率（`R_mB`），RMSE 從 0.207 降到 0.113；只放開每場響應時間（`tau_mC`），幾乎沒變（0.205）；兩者都放開（`R_4A`、`tau_4A`）為 0.110。大部分改善來自每場倍率。
- [Phase 4 B](../../phase4-b/reports/shared_tau_grid_report.md)：掃共同響應時間，選出 `tau_4B` = 4.75 小時，RMSE 0.113。沒有留出事件的測試。

在正式 Phase 4 的分鐘資料上重掃共同 `tau`（0.1 至 15 小時，每 0.1 小時）：

- 最佳值是 4.9 小時，RMSE 0.181868，只比 4.75 小時好 0.015%。3.7 至 6.4 小時都在最佳值 1% 內。
- 逐場各自擬合 `tau`，RMSE 只改善 1.07%。
- 逐場留一：每次拿掉一場，用其他 24 場選共同 `tau`。25 次結果為 4.8 至 5.4 小時，中位數 4.9，其中 22 次是 4.8 或 4.9。所以共同 `tau` 不是由某一場決定的。

這些是同批資料內的檢查，沒有測試新事件的密度預測，也沒有取代 `tau_shared`。

### 5. 其他限制

- S20240511T0214 的誤差最大（逐場 RMSE 0.274），[Phase 2 審查](../../phase2/reports/phase2_audit.md)已記錄它的恢復期被窗口切斷。第二大的是 S20260321T0139（0.267），最小的是 S20250517T0516（0.124）。
- 299 分鐘沒有觀測，來自 [Phase 3 審查](../../phase3/reports/phase3_audit.md#資料與參數)第 9 項。

## 下游與保存研究

**沒有程式讀正式 Phase 4 的輸出。** Phase 5 與 Phase 6 讀的是 Phase 4 的保存研究：

| 保存研究 | 響應時間 | 讀它的程式 |
| --- | --- | --- |
| [Phase 4 A](../../phase4-a/README.md) 的 `swarm_a_phase4_a_storm_tau.sqlite` | `tau_4A`，每場各自擬合 | Phase 3 Trial、Phase 5、Phase 5 Trial 1/7/8、Phase 5 V2、Phase 6，共 14 支 |
| [Phase 4 B](../../phase4-b/README.md) | `tau_4B`，共同 4.75 小時 | Phase 5 V2 Ridge 的倍率目標 |

`R_4B` 來自軌道相位平均密度，`R_fit` 來自分鐘密度，所以兩者仍然不同。保存研究維持唯讀；要讓 Phase 5 改讀正式 Phase 4，須由 Anby 決定，並另建輸出。

**保存研究無法重跑。** 下列程式的輸入或匯入的模組已不在原位：

- Phase 4 A 的 `prep_h_tau_phase.py`、`prep_trial4_joint_fit.py` 與 `prep_trial4_joint_prediction.py` 都要讀 `phases/phase2/data/sqlite/swarm_a_phase2_sme_p2_6_final.sqlite`，這個檔已不存在。輸出快照仍在 `phases/phase4-a/data/sqlite/`，可以讀，但不能重建。
- Phase 4 B 的兩個輸入都不在原位：上述的 `swarm_a_phase2_sme_p2_6_final.sqlite`，以及 `phases/phase3/data/sqlite/swarm_a_phase3_prediction_tau465_exploratory.sqlite`。後者有一份快照在 `phases/phase4-a/data/sqlite/`，但 Phase 4 B 的程式不讀那裡。
- Phase 4 B、Phase 3 Trial 2、Phase 5 Trial 1 仍從 `phases.phase3.code.prep_h_tau_phase` 匯入，這個模組已搬到 `phases/phase4-a/code/`，所以匯入會失敗。
- Phase 3 Trial 1、Trial 2 與 Phase 5 Trial 10 讀 `phases/phase3/data/sqlite/swarm_a_phase3_h_tau_phase_v1.sqlite`。這個檔現在是 `phases/phase4-a/data/sqlite/swarm_a_phase3_h_tau_phase.sqlite`，舊路徑已不存在。

這些都是保存研究，依規則不改。要重跑其中任何一份，先由 Anby 決定是否修正路徑。
