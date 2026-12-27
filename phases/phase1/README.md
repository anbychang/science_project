# Phase 1：把所有資料對齊成一張分鐘表

狀態：[done]。

## 這個階段做什麼

把軌道、地磁、太陽活動和密度資料對齊到一分鐘。用位置和速度算平均軌道，並在每筆密度觀測的時間和位置算出對應的 NRLMSIS 2.0 密度。

## SQLite 交接

**輸入**是 [Phase 0 的原始庫和驅動庫](../phase0/README.md#正式交付)。範圍在執行時從 Phase 0 驅動庫 `driver_metadata` 的 `start_time_us`、`stop_time_us` 讀取，本階段沒有自己的範圍常數。十秒平均軌道供本階段重建使用。

### 正式交付

| SQLite | 交接表 | 讀取方 |
| --- | --- | --- |
| [分鐘庫](data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite) | `swarm_a_minute_features`、`feature_metadata` | Phase 2–6 只讀 2023-07-01 至 2026-07-01 的列；Phase 7 讀這三年以外的列 |

2026-12-27 重建：6,444,000 列（[2014-07-01, 2026-10-01) 每分鐘一列）、46 欄，檔案 2.4 GB。6,399,384 分鐘有配對密度，6,429,601 分鐘可用。缺值留 `NULL`。

## 使用前要知道

- `rho_l2_kg_m3` 是觀測密度，`rho_msis_kg_m3` 是模型密度。兩欄都在同一個分鐘窗內平均配對成功的樣本。
- 下游依用途呼叫 [`check_minute_use`](code/minute_limits.py)。SME、AE、ap 和平均軌道欄位各有使用限制。[交接規格](sqlite_handoff.md#使用前的檢查)
- 和 2026-12-22 的 51 欄三年表比較，三年內共有的 44 欄有 39 欄完全相同。差異只有三處：拿掉 6 個 ap 欄、多 `sme_station_count`；`rho_l2_kg_m3`、`rho_msis_kg_m3`、`paired_sample_count` 在 2023-07-01 00:00 至 2023-07-03 12:00 的 3,601 分鐘不同（舊表開頭 3,600 分鐘沒有配對，`l2_sample_count` 只在第一分鐘不同）；`sme_nt` 在 2026-04-30 至 2026-06-30 的 89,280 分鐘不同，因為改用 CDPP。Phase 2–6 不用這段 SME（`sme_few_stations` 限制）。[報告](report.md)

## 重跑

Phase 0 改了範圍後，依序重建十秒平均軌道與分鐘表。試跑時從專案根目錄指定別的輸出路徑。省略 `--output` 會取代正式檔。加 `--environment OLD_CACHE.sqlite` 可用已驗證的密度配對結果。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase1.code.prep_analysis_minutes --output NEW_MINUTES.sqlite
```

### 重建十秒平均軌道

[十秒平均軌道庫](data/sqlite/swarm_a_mean_features_2014_2026.sqlite)只供本階段重建。`--output` 必填，不可指到輸入。加 `--seed EARLIER_MEAN.sqlite` 時，時間與六個 POD 狀態值都和原始庫相同的列直接複製，其餘列用 Orekit 計算。

2026-12-27 重建：38,577,598 列，檔案 12.2 GB。37,782,718 列從十二年工作區的 seed 複製（時間與 POD 狀態都相同），794,880 列用 Orekit 計算（24 分鐘），不可用的列為 0。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase1.code.prep_orbit_mean_10s --output NEW_MEAN.sqlite --seed EARLIER_MEAN.sqlite
```

## 測試

```powershell
.\.orekitvenv\Scripts\python.exe -B -m unittest discover -s phases/phase1/tests -q
```

真實資料回歸測試會將四天的重算結果與正式表逐欄比對。

```powershell
$env:PHASE1_REAL_DATA = "1"
.\.orekitvenv\Scripts\python.exe -B -m unittest discover -s phases/phase1/tests -p test_real_data_regression.py -q
```

## 檔案入口

| 類別 | 入口 |
| --- | --- |
| 程式與測試 | [平均軌道計算](code/calc_mean_orbit.py)、[建庫](code/prep_analysis_minutes.py)、[測試](tests/) |
| 圖 | [程式關係圖](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md) |
| SQLite | [正式交付](#正式交付)、[重建用十秒庫](#重建十秒平均軌道) |
| Markdown | [交接規格](sqlite_handoff.md)、[執行規格](execution_plan.md)、[分鐘血緣](lineage.md)、[十秒軌道血緣](orbit_mean_10s_lineage.md)、[品質報告](report.md) |
