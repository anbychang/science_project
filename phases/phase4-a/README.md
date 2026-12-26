# Phase 4 A：逐場自由響應時間

狀態：[done]。這是保存研究，不是 Phase 4 的正式交付；正式交付見 [Phase 4](../phase4/README.md)。

## 這個研究做什麼

它回答一個問題：模型的誤差，主要來自每場的密度倍率，還是響應時間？答案是密度倍率。

Phase 4 A 讓 25 場磁暴各自擬合密度倍率 `R_4A[k]` 與響應時間 `tau_4A[k]`，共用一個增益 `G_4A`。`k` 是第幾場磁暴。輸入是正式 Phase 4 的一圈平均（這一分鐘以前的一整圈）、Phase 1 的 SME 與 Phase 3 的平靜期 R，用的分鐘和正式 Phase 4 相同。

模型 D 的 25 場等權 RMSE 為 0.109947。報告比較四個模型 A 至 D：分別放開倍率、響應時間，或兩者都放開，看誤差從哪裡來。模型 D 就是 Phase 4 A 的最後版本。

## 保存檔案

`data/sqlite/` 只存在本機：

| 檔案 | 內容 |
| --- | --- |
| `swarm_a_phase4_a_storm_tau.sqlite` | 擬合結果。表名沿用舊名，例如 `trial4_joint_fit_minute`、`trial4_25storm_overview`。 |

`figures/` 中，現行的是 2026-12-26 重畫的 4 張圖：`trial4_joint_fit_tau15_examples.png`、`trial4_joint_fit_tau15_25storm_overview.png`、`trial4_25storm_residual_panels.png`、`phase4_model_comparison_25storm.png`。其餘 7 張是 2026-10-31 以前的舊圖，用舊資料與舊的一圈平均，不能代表現在的結果。

## 使用前要知道

- **這不是預報能力。** 結果是同場回溯擬合。
- **可以重跑。** 要先重建正式 Phase 4。步驟見[報告第 9 節](reports/trial4_joint_fit_tau15_report.md#9-資料與重算)。
- **下游還沒跟著重建。** Phase 3 Trial 5、Phase 5、Phase 5 Trial、Phase 5 V2 與 Phase 6 讀這些檔案。它們存下的結果是用重建前的檔案算的。多數讀分鐘表的程式仍用舊欄名，不能直接執行；清單見 [Phase 4 審查](../phase4/reports/phase4_audit.md#下游與保存研究)。

## 要看細節

| 想知道什麼 | 看哪份 |
| --- | --- |
| 每個變數的定義 | [報告的變數表](reports/trial4_joint_fit_tau15_report.md#變數) |
| 方法、數值與限制 | [結果報告](reports/trial4_joint_fit_tau15_report.md) |
| 輸入與輸出的實際資料範例 | [資料血緣](docs/lineage/trial4_joint_fit_tau15.md) |
| 擬合當時的規格 | [擬合規格備忘](reports/trial4_joint_fit_tau15_diagnostics.md) |
