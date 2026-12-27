# Phase 5 Trial 29：原 Phase 5 V2，估計 Phase 4 B 事件 R

共用術語與符號：[GLOSSARY.md](../../../GLOSSARY.md)。

本資料夾原是 Phase 5 V2，2026-12-27 改為 Trial 29；新的主線見 [Phase 5](../../phase5/README.md)。內容與資料都沒有改，只更新了路徑。[Phase 6](../../phase6/README.md) 仍讀本資料夾的 `data/sqlite/storm_r_ridge_density_v1.sqlite`。

狀態：[done: exploratory]。以 Phase 4 B 事件倍率為回溯目標，搜尋特徵並建立 Ridge 候選。開發事件同時參與選模與評分，不能當獨立外測或正式採用依據。因素、分數、密度圖定義與限制見 [Ridge 報告](reports/storm_r_ridge_report.md)。


## 現行資料路徑

```text
Phase 4 B phase4_v2_events.r_fit -> 25 個 R 目標快照
Phase 3 原本 R + Phase 2／1 天氣 -> 25 場 × 23 因素
  -> 五次 20/5 分數引導搜尋 -> 一組固定因素
  -> Ridge 逐場修正量 + 全 25 場研究模型
```

| 項目 | 路徑 |
| --- | --- |
| Phase 4 B 目標快照入口 | `code/prep_phase4_v2_r_targets.py` |
| 目標快照 SQLite | `data/sqlite/phase4_v2_r_targets_v2.sqlite` |
| Ridge 主線入口 | `code/prep_storm_r_ridge.py` |
| 主結果 SQLite | `data/sqlite/storm_r_ridge_v21.sqlite` |
| 密度比較 SQLite | `data/sqlite/storm_r_ridge_density_v1.sqlite` |
| 25 場 5×5 三線密度圖 | [查看圖](figures/ridge_density_25_storms_5x5_v3.png) |
| 完整結果與限制 | [Ridge 報告](reports/storm_r_ridge_report.md) |
| 來源、key 與表結構 | [Ridge 資料血緣](docs/lineage/storm_r_ridge.md) |

在乾淨工作目錄依序執行 `python phases/phase5-trial/trial29/code/prep_phase4_v2_r_targets.py`、`python phases/phase5-trial/trial29/code/prep_storm_r_ridge.py`、`python phases/phase5-trial/trial29/code/prep_storm_r_ridge_density.py`、`python phases/phase5-trial/trial29/code/prep_storm_r_ridge_density_figure.py`。既有輸出拒絕覆寫；來源庫唯讀。
