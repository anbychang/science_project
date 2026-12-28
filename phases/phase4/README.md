# Phase 4：擬合磁暴期間的大氣密度

狀態：[done]。

## 這個階段做什麼

以平靜模型密度為基準，用 SME 表示地磁活動。先取截至每一分鐘的一整圈平均，再用 25 場磁暴的觀測密度擬合共用增益和逐場倍率。

## SQLite 交接

**輸入**是 [Phase 1 的正式分鐘表](../phase1/README.md#正式交付)（只讀 2023-07-01 至 2026-07-01 的列）和 [Phase 3 的平靜基準庫](../phase3/README.md#正式交付)。

### 正式交付

| SQLite | 交接表 | 讀取方 |
| --- | --- | --- |
| [磁暴密度擬合庫](data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite) | `storm_fit`、`storm_orbit_minute`、`analysis_metadata` | [Phase 5](../phase5/sqlite_handoff.md#phase-4-交接)、[Phase 6](../phase6/README.md#sqlite-交接)、[Phase 7](../phase7/README.md#sqlite-交接)；保存研究 [Phase 4 A](../phase4-a/README.md)、[Phase 4 B](../phase4-b/README.md) 讀 `storm_orbit_minute` |

## 使用前要知道

- 25 場等權的對數密度 RMSE 是 0.113044。擬合與計分使用同一批觀測，屬於回溯結果。
- `R_fit` 同時吸收模型偏差、平靜條件差異和部分擬合誤差。它是按場次擬合的倍率。限制和敏感度數字見[審查報告](report.md)。

### 模型與變數

平靜密度乘上逐場倍率 `R_fit`，再乘上由地磁活動決定的倍率 `exp(G_fit * H_orbit)`。25 場共用 `G_fit`，響應時間固定為 4.75 小時。[交接規格](sqlite_handoff.md#變數)

## 重跑

從專案根目錄執行。新檔驗證通過後，取代原輸出。輸出路徑須與 Phase 1、3 的輸入庫不同。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase4.code.prep_storm_fit
```

## 測試

```powershell
python -m pytest phases/phase4/tests -q
```

## 檔案入口

| 類別 | 入口 |
| --- | --- |
| 程式與測試 | [一圈平均](code/calc_orbit_average.py)、[擬合與建庫](code/prep_storm_fit.py)、[測試](tests/) |
| 圖 | [程式關係圖](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md) |
| SQLite | [正式交付](#正式交付) |
| Markdown | [交接規格](sqlite_handoff.md)、[執行規格](execution_plan.md)、[資料血緣](lineage.md)、[審查報告](report.md) |
