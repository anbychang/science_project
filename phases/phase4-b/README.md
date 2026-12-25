# Phase 4 B：共同 tau 密度基線

狀態：[done: descriptive]。舊稱 Phase 4 V2。這是保存研究，不是 Phase 4 的正式交付；正式交付見 [Phase 4](../phase4/README.md)。

## 這個研究做什麼

這個描述性密度基線使用 25 場共同的響應時間 `tau_4B` = 4.75 h；各場密度倍率 `R_4B[k]` 與共同增益 `G_4B` 重新擬合。`k` 是第幾場磁暴。完整輸出是 214,907 個分鐘錨點。

## 保存檔案

讀取本目錄 `data/sqlite/swarm_a_phase4_b_shared_tau.sqlite`，表為 `phase4_v2_minute`。

每場的 `R_4B[k]` 讀同一個 SQLite 的 `phase4_v2_tau_fixed_r_v1.r_k_tau_fixed`；[報告內的 25 場表格](reports/shared_tau_grid_report.md)列出六位小數。`phase4_v2_events.r_fit` 與逐分鐘 `r_fit` 保留同一完整精度，供既有 Phase 4 B 讀取端使用。共同固定的 `tau_4B` 記在 `phase4_v2_metadata.tau_fixed_hours`；沒有儲存或讀取 Phase 4 A 的逐場 `tau_4A[k]`。

## 使用前要知道

**目前無法重跑。** 兩個輸入 `phases/phase2/data/sqlite/swarm_a_phase2_sme_p2_6_final.sqlite` 與 `phases/phase3/data/sqlite/swarm_a_phase3_prediction_tau465_exploratory.sqlite` 都不在原位。[load_phase4_v2_inputs.py](code/load_phase4_v2_inputs.py) 匯入的 `phases.phase3.code.prep_h_tau_phase` 也已搬到 `phases/phase4-a/code/`，所以只取回檔案仍不能執行。現有輸出仍可讀取。

Phase 4 B 程式直接讀取凍結的 Phase 2／3 SQLite，擬合與輸出放在本目錄；不依賴 `../phase4-a/` 的程式、快照或參數。Phase 4 A 的模型 D（逐場自由 `tau_4A[k]`，舊稱 D-model）保留在 `../phase4-a/`。Phase 5 的既有輸出仍依 Phase 4 A；其他舊結果須依各自來源辨識，不能直接改標為 Phase 4 B。Phase 4 B 仍使用同場 L2 擬合，不能作無 L2 的預報輸入。

## 要看細節

| 想知道什麼 | 看哪份 |
| --- | --- |
| 每個變數的定義 | [報告的變數表](reports/shared_tau_grid_report.md#變數) |
| 方法、數值與限制 | [結果報告](reports/shared_tau_grid_report.md) |
| 輸入與輸出的實際資料範例 | [資料血緣](docs/lineage/shared_tau.md) |
