# Phase 4 B：共同 tau 密度基線

狀態：[done: descriptive]。這是保存研究，不是 Phase 4 的正式交付；正式交付見 [Phase 4](../phase4/README.md)。

## 這個研究做什麼

它回答一個問題：25 場共用一個響應時間時，改變這個時間，誤差會差多少？

- **固定用 4.75 h。** `tau_4B` = 4.75 h，和正式 Phase 4 相同。各場密度倍率 `R_4B[k]` 與共同增益 `G_4B` 重新擬合。`k` 是第幾場磁暴。
- **結果與正式 Phase 4 相同。** 輸入、公式與響應時間都一樣，所以 214,912 個分鐘、25 個 R 和 G 也都一樣。它只能核對計算，不是另一份獨立證據。
- **檢查響應時間。** 在 0–15 h、每 0.25 h 試一次：最低點就是 4.75 h，但 4.00–5.50 h 的誤差只差 1% 以內。

## 保存檔案

讀取本目錄 `data/sqlite/swarm_a_phase4_b_shared_tau.sqlite`，表為 `phase4_b_minute`。

每場的 `R_4B[k]` 讀同一個 SQLite 的 `phase4_b_tau_fixed_r.r_k_tau_fixed`；[報告內的 25 場表格](reports/shared_tau_grid_report.md)列出六位小數。`phase4_b_events.r_fit` 與逐分鐘 `r_fit` 保留同一完整精度，供下游讀取。共同固定的 `tau_4B` 記在 `phase4_b_metadata.tau_fixed_hours`；沒有儲存或讀取 Phase 4 A 的逐場 `tau_4A[k]`。

## 使用前要知道

**可以重跑。** 要先重建正式 Phase 4。步驟見[報告最後一節](reports/shared_tau_grid_report.md#重算入口與研究界線)。格點只當敏感度檢查。這個研究沒有自己的測試檔。

**Phase 5 V2 現在讀不到本研究。** 它的程式仍讀舊表名 `phase4_v2_events`、`phase4_v2_minute`；現在的表名是 `phase4_b_events`、`phase4_b_minute`。Phase 5 V2 保存的結果來自重建前的版本。

輸入由 Phase 4 A 的[讀取程式](../phase4-a/code/load_storm_orbit_inputs.py)載入，所以兩者用同一份 Phase 4 一圈平均；Phase 4 B 不讀 Phase 4 A 的參數或輸出。Phase 4 A 的模型 D（逐場自由 `tau_4A[k]`）保留在 `../phase4-a/`。Phase 5 的既有輸出仍依 Phase 4 A；其他舊結果須依各自來源辨識，不能直接改標為 Phase 4 B。Phase 4 B 仍使用同場 L2 擬合，不能作無 L2 的預報輸入。

## 要看細節

| 想知道什麼 | 看哪份 |
| --- | --- |
| 每個變數的定義 | [報告的變數表](reports/shared_tau_grid_report.md#變數) |
| 方法、數值與限制 | [結果報告](reports/shared_tau_grid_report.md) |
| 輸入與輸出的實際資料範例 | [資料血緣](docs/lineage/shared_tau.md) |
