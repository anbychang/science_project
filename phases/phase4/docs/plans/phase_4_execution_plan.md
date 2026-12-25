# Phase 4 三年磁暴密度擬合執行規格

狀態：[done]。方法為 `phase4_storm_fit_3y`，只處理 UTC `[2023-07-01, 2026-07-01)`。輸入只有 Phase 1 一分鐘 SQLite 與 Phase 3 平靜基準 SQLite。變數的完整定義見[交接規格](../sqlite_handoff.md#變數)。

## 執行步驟

1. 核對 Phase 1 與 Phase 3 的方法版本、Phase 3 記錄的 Phase 1 指紋，以及 Phase 3 的 SME 參考值等於 65 nT。不一致時建置停止。
2. 讀 Phase 1 的完整 SME 時序。每段連續有效 SME 做記憶時間 4.75 小時的記憶平均，再減去 65 nT，得到 SME 響應 `H_shared`。每段的前 3 天及 SME 缺值處留空。
3. 從 Phase 1 讀觀測密度 `rho_l2_kg_m3`，從 Phase 3 `quiet_density` 讀平靜密度 `rho_msis_quiet_kg_m3`。兩者都有值、且 SME 響應已暖機的分鐘才拿來擬合。
4. 擬合 `ln(rho_l2 / rho_quiet) = ln(R_fit[k]) + G_fit * H_shared`。25 場共用一個 `G_fit`，每場一個 `R_fit[k]`，每場同等權重。令 `y = ln(rho_l2 / rho_quiet)`，`G_fit` 有直接的解：25 場各自的 `H_shared` 與 `y` 共變異數加總，除以各自的 `H_shared` 變異數加總；`R_fit[k]` 是該場 `y` 的平均減 `G_fit` 乘 `H_shared` 的平均，再取指數。
5. 確認場次與 Phase 3 相同、SQLite 完整，並確認建置期間輸入沒有改變。
6. 只寫出逐場表 `storm_fit` 與 `analysis_metadata`，不寫分鐘表。驗證通過後，取代同名舊檔。輸出不可指到 Phase 1 或 Phase 3 的輸入檔。

## 參數與理由

| 參數 | 值 | 理由 |
| --- | --- | --- |
| 響應時間 `tau_shared` | 4.75 小時 | Phase 4 B 以 25 場軌道相位平均密度，在 4.60 至 4.90 小時每 0.01 小時細掃，4.75 小時的誤差最小。這是同批資料的回溯擬合。Anby 於 2026-12-25 決定正式鏈統一使用 4.75 小時。在 Phase 4 自己的分鐘資料上，最佳值是 4.91 小時，但 RMSE 只差 0.015%。 |
| SME 參考值 | 65 nT | SME 平靜時的典型值。Newell 與 Gjerloev（2011）的眾數是 61 nT，本專案三年資料的眾數是 70 nT。每場的 `R_fit` 自由擬合時，參考值只改變 `R_fit`，不改變 `G_fit` 與擬合密度。 |
| 暖機 | 3 天（4,320 分鐘） | 記憶平均的起始值經 3 天後只剩 exp(−72/4.75)，約 3 × 10⁻⁷，可以忽略。現有 25 場的分鐘都不在暖機期內。 |

平靜密度用 ap = 4，與 65 nT 代表的平靜程度不同：本專案資料中，65 nT 約對應 ap 為 0 至 2。這個差距由 `R_fit[k]` 吸收。證據見 [Phase 3 審查](../../../phase3/reports/phase3_audit.md)與 [Phase 4 審查](../../reports/phase4_audit.md)。資料欄位與重跑方式見 [Phase 4 首頁](../../README.md)。
