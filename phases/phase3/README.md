# Phase 3：建立磁暴前的平靜基準

狀態：[done]。

## 這個階段做什麼

把 NRLMSIS 2.0 的 7 個 ap 輸入固定為 4，計算平靜模型密度。另替每場磁暴找一段平靜期，計算觀測密度相對於平靜模型密度的倍率 `R_quiet`。

## SQLite 交接

**輸入**是 [Phase 1 的正式分鐘表](../phase1/README.md#正式交付)和 [Phase 2 的磁暴窗口](../phase2/README.md#正式交付)。

### 正式交付

| SQLite | 交接表 | 讀取方 |
| --- | --- | --- |
| [平靜基準庫](data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite) | `quiet_density`、`quiet_r`、`analysis_metadata` | Phase 4 讀平靜密度。Phase 5 讀平靜期與倍率 |

觀測密度仍從 Phase 1 讀取。

## 使用前要知道

- 平靜密度是固定 ap 條件下的模型值。
- 平靜期可能離磁暴很遠，幾場磁暴也可能共用一段平靜期。[審查報告](reports/phase3_audit.md#平靜期的選擇)
- Phase 4 核對 SME 參考值為 65 nT，並替每場另外擬合 `R_fit`。[交接規格](docs/sqlite_handoff.md)

## 重跑

從專案根目錄執行。新檔驗證通過後，取代原輸出。輸出路徑須與 Phase 1、2 的輸入庫不同。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase3.code.prep_quiet_baseline
```

## 測試

```powershell
python -m pytest phases/phase3/tests -q
```

## 檔案入口

| 類別 | 入口 |
| --- | --- |
| 程式與測試 | [找平靜期](code/calc_quiet_period.py)、[SME 響應](code/calc_sme_filter_and_orbit_average.py)、[建庫](code/prep_quiet_baseline.py)、[測試](tests/) |
| 圖 | [程式關係圖](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md) |
| SQLite | [正式交付](#正式交付) |
| Markdown | [交接規格](docs/sqlite_handoff.md)、[執行規格](docs/plans/phase_3_execution_plan.md)、[資料血緣](docs/lineage/quiet_baseline.md)、[審查報告](reports/phase3_audit.md) |
