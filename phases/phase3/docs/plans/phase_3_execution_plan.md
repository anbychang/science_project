# Phase 3 三年磁暴分鐘密度執行規格

方法為 `phase3_minute_pod_quiet_3y`，只處理 UTC `[2023-07-01, 2026-07-01)`。輸入只有 Phase 1 一分鐘 SQLite 與 Phase 2 窗口 SQLite。

1. 核對 Phase 1 與 Phase 2 的方法版本，以及 Phase 2 記錄的 Phase 1 指紋。不一致時建置停止。
2. 按 Phase 2 的窗口取 Phase 1 分鐘。起點包含，終點排除。窗口重疊時，同一分鐘分別保留在各自的場次。觀測密度、完整模型密度與配對數直接取自 Phase 1，無配對時留空。
3. 平靜密度每分鐘算一次 NRLMSIS 2.0。位置用 Phase 1 的分鐘代表 ITRF 位置，換成 WGS84 經度、緯度與高度。太陽資料用該分鐘的 `f107_sfu` 與 `f107a_sfu`。7 個 ap 值全部固定為 4。輸入缺漏時留空。
4. 驗證分鐘鍵、窗口與 SQLite 完整性，並確認建置期間輸入沒有改變。驗證通過後，取代同名舊檔。輸出不可指到 Phase 1 或 Phase 2 的輸入檔。

## 參數與理由

| 參數 | 值 | 理由 |
| --- | --- | --- |
| 平靜 ap | 4 | MSIS 作者在 NRLMSIS 2.1 論文（Emmert 等人，2022，doi:10.1029/2022JA030896）以 Ap = 4 代表平靜地磁活動。 |

Phase 3 不計算 SME 響應。響應時間常數、SME 參考值與暖機由 [Phase 4 執行規格](../../../phase4/docs/plans/phase_4_execution_plan.md)決定。證據與限制見 [Phase 3 審查](../../reports/phase3_audit.md)。資料欄位與重跑方式見 [Phase 3 首頁](../../README.md)。
