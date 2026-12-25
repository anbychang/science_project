# Phase 4 A：逐場自由響應時間

狀態：[done]。舊稱 Phase 4 V1。這是保存研究，不是 Phase 4 的正式交付；正式交付見 [Phase 4](../phase4/README.md)。

## 這個研究做什麼

Phase 4 A 讓 25 場磁暴各自擬合密度倍率 `R_4A[k]` 與響應時間 `tau_4A[k]`，共用一個增益 `G_4A`。`k` 是第幾場磁暴。輸入是本目錄保存的 Phase 3 快照與 Phase 2 SME，輸出是軌道相位平均密度。模型 D（舊稱 D-model）的 25 場等權 RMSE 為 0.109953。報告比較四個模型 A 至 D：分別放開倍率、響應時間，或兩者都放開，看誤差從哪裡來。模型 D 就是 Phase 4 A 的最後版本。

## 保存檔案

`data/sqlite/` 只存在本機：

| 檔案 | 內容 |
| --- | --- |
| `swarm_a_phase4_a_storm_tau.sqlite` | 擬合結果。表名沿用舊名，例如 `trial4_joint_fit_minute`、`trial4_25storm_overview`。 |
| `swarm_a_phase4_a_snapshot_audit.sqlite` | 快照核對紀錄 |
| `swarm_a_phase3_h_tau_phase.sqlite`、`swarm_a_phase3_quiet_density.sqlite`、`swarm_a_phase3_prediction_tau465_exploratory.sqlite` | 舊 Phase 3 產品的唯讀快照 |

## 使用前要知道

- **這不是預報能力。** 結果是同場回溯擬合。
- **目前無法完整重跑。** 缺少的輸入見[報告第 9 節](reports/trial4_joint_fit_tau15_report.md#9-資料與重算)。
- **這些檔案維持唯讀。** 既有 Phase 3 Trial 5、Phase 5、Phase 5 Trial、Phase 5 V2 與 Phase 6 讀取這些檔案。它們都是凍結結果，不改接到正式 Phase 4。

## 要看細節

| 想知道什麼 | 看哪份 |
| --- | --- |
| 每個變數的定義 | [報告的變數表](reports/trial4_joint_fit_tau15_report.md#變數) |
| 方法、數值與限制 | [結果報告](reports/trial4_joint_fit_tau15_report.md) |
| 輸入與輸出的實際資料範例 | [資料血緣](docs/lineage/trial4_joint_fit_tau15.md) |
| 擬合當時的規格 | [擬合規格備忘](reports/trial4_joint_fit_tau15_diagnostics.md) |
