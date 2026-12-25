# Phase 3 三年平靜基準執行規格

方法為 `phase3_quiet_baseline_3y`，只處理 UTC `[2023-07-01, 2026-07-01)`。輸入只有 Phase 1 一分鐘 SQLite 與 Phase 2 窗口 SQLite。Phase 3 做兩件事：算出每場磁暴期間每分鐘的平靜密度，以及每場磁暴之前的平靜期與平靜期 R。

1. 核對 Phase 1 與 Phase 2 的方法版本，以及 Phase 2 記錄的 Phase 1 指紋。不一致時建置停止。
2. 按 Phase 2 的窗口取 Phase 1 分鐘。起點包含，終點排除。窗口重疊時，同一分鐘分別保留在各自的場次。
3. 找平靜期（見下節）。
4. 平靜密度每分鐘算一次 NRLMSIS 2.0：磁暴窗口內的每一分鐘，加上平靜期內的每一分鐘。位置用 Phase 1 的分鐘代表 ITRF 位置，換成 WGS84 經度、緯度與高度。太陽資料用該分鐘的 `f107_sfu` 與 `f107a_sfu`。7 個 ap 值全部固定為 4。輸入缺漏時留空。
5. 平靜期 R = 平靜期內每分鐘「Phase 1 觀測密度 `rho_l2_kg_m3` ÷ 平靜密度」的中位數。兩者都有值的分鐘少於平靜期長度的 80% 時，R 留空。
6. 驗證分鐘鍵、窗口、25 個平靜期與 SQLite 完整性，並確認建置期間輸入沒有改變。驗證通過後，取代同名舊檔。輸出不可指到 Phase 1 或 Phase 2 的輸入檔。

## 平靜期演算法

規則沿用舊版 Phase 3（git `ae73517` 的 `prep_phase3_rquiet_near_zero.py`），只把輸入換成現行 Phase 1 分鐘表。程式在 [calc_quiet_period.py](../../code/calc_quiet_period.py) 與 [prep_quiet_baseline.py](../../code/prep_quiet_baseline.py) 的 `quiet_period_by_storm`。

**A. 準備三年 SME。** 讀 Phase 1 全部 1,578,240 分鐘的 `sme_nt`、`ap_now`、`sym_h_nt`。2026-04-30 起的 SME 測站太少，當作缺值。SME 的連續有效段各自處理；每遇到缺值，就是新的一段。

**B. 平靜分鐘。** 一分鐘同時滿足下列 4 個條件，才是平靜分鐘：

1. `ap_now ≤ 4`。`ap_now` 是該分鐘所在 3 小時時段的 GFZ 觀測 ap。
2. `sme_nt ≤ 100 nT`。
3. 不在該 SME 段的前 3 天（4,320 分鐘）內。濾波要先暖機。
4. 對 τ = 0、0.25、0.5、…、10 小時，共 41 個值，每個都算一次 SME 響應 H，且 41 個 |H| 都 ≤ 25 nT。H 的算法：
   - α = exp(−1 分鐘 ÷ τ)；
   - 濾波 F(j) = α × F(j−1) + (1 − α) × SME(j)，F(0) = SME(0)，τ = 0 時 F = SME；
   - H(j) = F(j) − 65 nT。

第 4 條的目的：τ 未知，所以要求每個可能的 τ 都顯示「先前的地磁活動已經消退」。這樣平靜期的選擇不依賴 τ。

**C. 平靜期。** 平靜分鐘連續至少 90 分鐘，才是一段平靜期。

**D. 錨點。** 用 Phase 2 自己的程式（`find_local_minima`、`merge_minima`）對 Phase 1 的 SYM-H 找出 SYM-H < −100 nT 的局部低點，並分到各場磁暴。錨點是該場「第一個」低點，不是 t0（t0 是最深的低點）。

**E. 選段。** 結束時間不晚於錨點的平靜期中，取結束時間最接近錨點的一段。沒有往前找的天數上限。

**F. 算 R。** 見步驟 5。

這個規則的已知限制寫在 [Phase 3 審查](../../reports/phase3_audit.md)：平靜期可能離磁暴很遠，幾場磁暴可能共用同一段平靜期。

## 參數與理由

| 參數 | 值 | 理由 |
| --- | --- | --- |
| 平靜 ap | 4 | MSIS 作者在 NRLMSIS 2.1 論文（Emmert 等人，2022，doi:10.1029/2022JA030896）以 Ap = 4 代表平靜地磁活動。程式用 NRLMSIS 2.0，兩版都以 4 代表平靜。 |
| 平靜期 ap 上限 | 4 | 與平靜 MSIS 的 ap 相同。沿用舊版 Phase 3。 |
| 平靜期 SME 上限 | 100 nT | 沿用舊版 Phase 3，沒有記錄出處。 |
| SME 參考值 | 65 nT | 與 Phase 4 相同，理由見 [Phase 3 審查](../../reports/phase3_audit.md#2-sme-響應的時間常數)。Phase 4 建置時核對兩者相同。 |
| 響應接近零 | 25 nT | 沿用舊版 Phase 3，沒有記錄出處。 |
| τ 檢查範圍 | 0 至 10 h，每 0.25 h | 沿用舊版 Phase 3。涵蓋 Phase 4 A 逐場 τ 的大部分範圍（3.0 至 10.1 h）。 |
| 暖機 | 3 天 | 與 Phase 4 相同。 |
| 平靜期最短 | 90 分鐘 | 沿用舊版 Phase 3，約一圈軌道。 |
| 觀測覆蓋 | 80% | 沿用舊版 Phase 3。 |

Phase 3 不輸出 SME 響應，只用它選平靜期。Phase 4 的響應時間常數由 [Phase 4 執行規格](../../../phase4/docs/plans/phase_4_execution_plan.md)決定。證據與限制見 [Phase 3 審查](../../reports/phase3_audit.md)。資料欄位與重跑方式見 [Phase 3 首頁](../../README.md)。
