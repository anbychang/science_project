# Phase 1：一張完整分鐘表

狀態：[done]。三年正式分鐘交付已合併：軌道、天氣、地磁與配對密度都在一張表，觀測密度只保留配對後平均。十秒mean另作精確時刻輔助，不是第二張分鐘表。

```text
Phase 0來源 + SME／模型天氣來源
  -> 一張完整UTC分鐘表 + 十秒mean輔助
  -> 三年 Phase 2 只讀合併分鐘 SQLite
```

## 從這裡開始

| 用途 | 入口 |
| --- | --- |
| 目前正式交付與命令 | 本頁下方 |
| 欄位、單位、缺值及SQL | [交接規格](docs/sqlite_handoff.md) |
| 方法與準備流程 | [執行計畫](docs/plans/phase_1_execution_plan.md) |
| 原始輸入與輸出範例 | [分鐘血緣](docs/lineage/minute_features.md)、[mean血緣](docs/lineage/mean_features.md) |
| 合併檢查與新舊報告 | [本次驗證](reports/unified_minutes.md)、[報告索引](reports/README.md) |
| 程式與文件關係 | [Graphify](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md) |

## 三年正式交付

唯一正式交付是 [三年一分鐘 SQLite](data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite)。

| 用途 | 檔案 | 表 | 列／欄 |
| --- | --- | --- | ---: |
| 唯一正式分鐘表 | `swarm_a_analysis_minutes_2023_2026.sqlite` | `swarm_a_minute_features` | 1,578,240／51 |

分鐘庫另有 `feature_metadata`，只記整庫方法及來源，不是另一張觀測表。UTC範圍 `[2023-07-01,2026-07-01)`，每分鐘保留一列；缺資料NULL，不補造觀測。

密度統一使用 `[t−30秒,t+30秒)` 內成功配對的觀測／MSIS平均。`rho_l2_kg_m3` 只有這個定義，不再附單筆或orbitmean密度；移除舊密度樣本的經緯度與高度。模型密度是另一個比較對象，保留 `rho_msis_kg_m3`；不與觀測密度混成同一值。

## 執行

從專案根目錄使用固定環境，指定尚不存在的新檔：

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase1.code.prep_analysis_inputs --output NEW_MINUTES.sqlite
```

命令會用十秒 mean 與 Phase 0 原始資料，在暫存目錄建立軌道及天氣分鐘，再和配對密度合併。只發布一份分鐘庫，暫存資料在結束後移除。已有檔案拒絕覆寫。

十秒 mean 位於 `data/sqlite/swarm_a_mean_features_2023_2026.sqlite`，是 Phase 1 重建分鐘表的內部輸入。

`--environment OLD_CACHE.sqlite` 可明確重用已驗證的配對快取；本次合併使用此方式，不重算模型。快取也不對下游交付。

## 歷史與十二年

- 三年舊研究的重建庫已移至 [Phase 2 保存目錄](../phase2/data/sqlite/archive/swarm_a_legacy_2023_2026_rebuilt.sqlite)。舊 Phase 2 與 Phase 6 仍使用同一份資料。
- 舊三年分鐘底表已移除。刪除前核對正式庫保留的 46 個欄位、共 1,578,240 分鐘，數值完全一致。另用原始資料和十秒 mean 抽查重建 4 天的查詢結果，5,760 分鐘的 51 欄均與底表一致。
- 十二年專用資料與重建程式保留在 [另一個工作區](../../../science_project_3y_12y/phases/phase1/README.md)。
- Phase 0已封存，原始資料、篩選與計算契約不改。原研究與Trial不換來源。資料工程通過不等於物理校準完成。
