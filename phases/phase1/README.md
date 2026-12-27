# Phase 1：把所有資料對齊成一張分鐘表

狀態：[done]。

## 這個階段做什麼

把軌道、地磁、太陽活動和密度資料對齊到一分鐘。用位置和速度算平均軌道，並在每筆密度觀測的時間和位置算出對應的 NRLMSIS 2.0 密度。

## SQLite 交接

**輸入**是 [Phase 0 的原始庫和驅動庫](../phase0/README.md#正式交付)。十秒平均軌道供本階段重建使用。

### 正式交付

| SQLite | 交接表 | 讀取方 |
| --- | --- | --- |
| [三年分鐘庫](data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite) | `swarm_a_minute_features`、`feature_metadata` | Phase 2、3、4。Phase 5 也讀取分鐘資料 |

正式分鐘表共 1,578,240 列、51 欄。缺值留 `NULL`。

## 使用前要知道

- `rho_l2_kg_m3` 是觀測密度，`rho_msis_kg_m3` 是模型密度。兩欄都在同一個分鐘窗內平均配對成功的樣本。
- 下游依用途呼叫 [`check_minute_use`](code/minute_limits.py)。SME、AE、ap 和平均軌道欄位各有使用限制。[交接規格](docs/sqlite_handoff.md#使用前的檢查)
- 現行程式輸出 46 欄。下游目前讀的是保留的 51 欄正式表。

## 重跑

依 2026-12-25 決定保留正式表。試跑時從專案根目錄指定別的輸出路徑。省略 `--output` 會取代正式檔。加 `--environment OLD_CACHE.sqlite` 可用已驗證的密度配對結果。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase1.code.prep_analysis_minutes --output NEW_MINUTES.sqlite
```

### 重建十秒平均軌道

[十秒平均軌道庫](data/sqlite/swarm_a_mean_features_2023_2026.sqlite)只供本階段重建。試跑時指定別的輸出路徑。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase1.code.prep_orbit_mean_10s --output NEW_MEAN.sqlite
```

## 測試

```powershell
.\.orekitvenv\Scripts\python.exe -B -m unittest discover -s phases/phase1/tests -q
```

真實資料回歸測試須等正式表重建後再啟用。它會將四天的重算結果與正式表逐欄比對。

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
| Markdown | [交接規格](docs/sqlite_handoff.md)、[執行規格](docs/plans/phase_1_execution_plan.md)、[分鐘血緣](docs/lineage/analysis_minutes.md)、[十秒軌道血緣](docs/lineage/orbit_mean_10s.md)、[品質報告](reports/minute_table_against_ideal.md) |
