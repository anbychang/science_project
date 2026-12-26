# Phase 4 三年磁暴密度擬合執行規格

狀態：[done]。方法為 `phase4_storm_fit_3y`，只處理 UTC `[2023-07-01, 2026-07-01)`。輸入只有 Phase 1 一分鐘 SQLite 與 Phase 3 平靜基準 SQLite。一圈平均只在本 Phase 做一次。變數的完整定義見[交接規格](../sqlite_handoff.md#變數)。

## 執行步驟

1. 核對 Phase 1 與 Phase 3 的方法版本、Phase 3 記錄的 Phase 1 指紋，以及 Phase 3 的 SME 參考值等於 65 nT。不一致時建置停止。
2. 讀 Phase 1 的完整 SME 時序。每段連續有效 SME 做記憶時間 4.75 小時的記憶平均，再減去 65 nT，得到 SME 響應 `H_shared`。每段的前 3 天及 SME 缺值處留空。
3. 從 Phase 1 讀觀測密度 `rho_l2_kg_m3`、完整 MSIS 密度、軌道角 `u_rad` 與 `paired_sample_count`，從 Phase 3 `quiet_density` 讀平靜密度 `rho_msis_quiet_kg_m3`。每場的分鐘必須連續。
4. 每場把 `u_rad` 展開成連續遞增，對每一分鐘取「這一分鐘以前的一整圈」：`u` 在 `(u[t] - 2*pi, u[t]]` 的分鐘，以 `paired_sample_count` 加權平均 `H_shared`、觀測密度、平靜密度與完整 MSIS 密度，標在結束分鐘 `t`。窗口必須滿一整圈、樣本數至少 80%，三個擬合用的平均都要存在。
5. 擬合 `ln(rho_l2_orbit / rho_quiet_orbit) = ln(R_fit[k]) + G_fit * H_orbit`。25 場共用一個 `G_fit`，每場一個 `R_fit[k]`，每場同等權重。令 `y = ln(rho_l2_orbit / rho_quiet_orbit)`，`G_fit` 有直接的解：25 場各自的 `H_orbit` 與 `y` 共變異數除以該場點數後加總，再除以同樣算法的 `H_orbit` 變異數加總；`R_fit[k]` 是該場 `y` 的平均減 `G_fit` 乘 `H_orbit` 的平均，再取指數。
6. 確認場次與 Phase 3 相同、SQLite 完整，並確認建置期間輸入沒有改變。
7. 寫出逐場表 `storm_fit`、一圈平均表 `storm_orbit_minute` 與 `analysis_metadata`。驗證通過後，取代同名舊檔。輸出不可指到 Phase 1 或 Phase 3 的輸入檔。

## 參數與理由

| 參數 | 值 | 理由 |
| --- | --- | --- |
| 響應時間 `tau_shared` | 4.75 小時 | Anby 於 2026-12-25 決定正式鏈統一使用 4.75 小時，2026-12-26 再次確認。Phase 4 B 也固定用 4.75 小時。它讀本 Phase 的一圈平均，在 0 至 15 小時每 0.25 小時檢查敏感度：4.75 小時的誤差最小。這是同批資料的回溯擬合。 |
| SME 參考值 | 65 nT | SME 平靜時的典型值。Newell 與 Gjerloev（2011）的眾數是 61 nT，本專案三年資料的眾數是 70 nT。每場的 `R_fit` 自由擬合時，參考值只改變 `R_fit`，不改變 `G_fit` 與擬合密度。 |
| 一圈窗口 | 這一分鐘以前的一整圈，標在結束分鐘；配對樣本數加權；樣本數至少 80% | Anby 於 2026-12-26 決定 Phase 4 以後都用一圈平均，而且只用這一種窗口。軌道衰減由一整圈的平均阻力決定；模型不描述圈內起伏。窗口只往前看，所以平均不用到之後的資料。80% 沿用舊的一圈平均。 |
| 暖機 | 3 天（4,320 分鐘） | 記憶平均的起始值經 3 天後只剩 exp(−72/4.75)，約 3 × 10⁻⁷，可以忽略。現有 25 場的分鐘都不在暖機期內。 |

平靜密度用 ap = 4，與 65 nT 代表的平靜程度不同：本專案資料中，65 nT 約對應 ap 為 0 至 2。這個差距由 `R_fit[k]` 吸收。證據見 [Phase 3 審查](../../../phase3/reports/phase3_audit.md)與 [Phase 4 審查](../../reports/phase4_audit.md)。資料欄位與重跑方式見 [Phase 4 首頁](../../README.md)。
