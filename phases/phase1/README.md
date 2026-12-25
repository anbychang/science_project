# Phase 1：一張完整分鐘表

狀態：[done]。軌道、天氣、地磁與配對密度都在一張正式分鐘表。十秒 mean 留給 Phase 1 重建。

```text
Phase 0 原始庫 + Phase 0 驅動庫（SME／GFZ ap／F10.7）
  -> 一張完整UTC分鐘表 + 十秒mean輔助
  -> 三年 Phase 2 只讀合併分鐘 SQLite
```

## 從這裡開始

| 用途 | 入口 |
| --- | --- |
| 目前正式交付與命令 | 本頁下方 |
| 欄位、單位、缺值及 SQL | [交接規格](docs/sqlite_handoff.md) |
| 方法與準備流程 | [執行計畫](docs/plans/phase_1_execution_plan.md) |
| 原始輸入與輸出範例 | [分鐘血緣](docs/lineage/analysis_minutes.md)、[mean 血緣](docs/lineage/orbit_mean_10s.md) |
| 驗證與重建環境 | [分鐘表驗證](reports/analysis_minutes_validation.md)、[驗收環境](reports/analysis_minutes_build_environment.md) |
| 與理想狀態的差距 | [缺值、可信度、誤差與使用限制](reports/minute_table_against_ideal.md) |
| Phase 0–1 完整審查 | [來源、平均根數、下游用途與待處理](reports/phase0_1_audit.md) |
| 程式與文件關係 | [Graphify](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md) |

## 三年正式交付

唯一正式交付是 [三年一分鐘 SQLite](data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite)。

| 用途 | 檔案 | 表 | 列／欄 |
| --- | --- | --- | ---: |
| 唯一正式分鐘表 | `swarm_a_analysis_minutes_2023_2026.sqlite` | `swarm_a_minute_features` | 1,578,240／51 |

9 個主要欄位全部有值的分鐘占 94.6%；缺值、可信度與誤差見[差距報告](reports/minute_table_against_ideal.md)。分鐘庫另有 `feature_metadata`，只記整庫方法及來源，不是另一張觀測表。UTC 範圍 `[2023-07-01,2026-07-01)`，每分鐘保留一列；缺資料 NULL，不補造觀測。

密度統一使用 `[t−30秒,t+30秒)` 內成功配對的觀測／MSIS 平均。`rho_l2_kg_m3` 只有這個定義，不再附單筆或 orbitmean 密度；移除舊密度樣本的經緯度與高度。模型密度是另一個比較對象，保留 `rho_msis_kg_m3`；不與觀測密度混成同一值。

## 執行

從專案根目錄使用固定環境，指定尚不存在的新檔：

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase1.code.prep_analysis_minutes --output NEW_MINUTES.sqlite
```

正式入口 `prep_analysis_minutes.py` 會呼叫 `prep_orbit_weather_minutes.py`，在暫存目錄準備軌道和天氣分鐘，再和配對密度合併。只發布一份分鐘庫。暫存資料在結束後移除。新檔驗證通過後取代同名舊檔；輸出不可指到自己的輸入。

十秒 mean 位於 `data/sqlite/swarm_a_mean_features_2023_2026.sqlite`，是 Phase 1 重建分鐘表的內部輸入。Phase 2 和 Phase 3 只讀正式分鐘庫。需要重建 mean 時，輸出到尚不存在的新檔，驗證後再由 Anby 決定是否替換：

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase1.code.prep_orbit_mean_10s --output NEW_MEAN.sqlite
```

完成後印出 mean 筆數，以及 Orekit 算不出而標成 `usable=0` 的筆數。

`--environment OLD_CACHE.sqlite` 可明確重用已驗證的配對快取；本次合併使用此方式，不重算模型。快取也不對下游交付。

## 重建驗證

一般測試只用小型假資料。另有一個用真實資料的回歸測試：它用本機 SQLite 重建 4 天（2023-07-01、2024-05-10、2025-01-01、2026-06-30），包含重新計算 MSIS，再跟正式分鐘表比對全部 51 欄。每天第一分鐘的配對密度會用到前一天的樣本，所以不比對。這個測試會讀大約 4 GB 的資料，只在需要時執行。現行程式已改 Ap 欄並加測站數，所以在分鐘表重建前，這個測試一定失敗：

```powershell
$env:PHASE1_REAL_DATA = "1"; python -B -m pytest phases/phase1/tests/test_real_data_regression.py -q
```

重建前核對正式庫保留的 46 個欄位，1,578,240 分鐘的數值一致。另用原始資料和十秒 mean 抽查重建 4 天，5,760 分鐘的 51 欄均與底表一致。
