# Phase 5：估計每場磁暴的密度倍率

狀態：[done: partial]。已完成 25 場回溯評估。

## 這個階段做什麼

用三年資料做出 2,640 個練習樣本，訓練 Ridge。對每場磁暴，用截止點以前的資料估出密度倍率 `R_est`。截止點是該場最深 SYM-H 低點前 24 小時。

## SQLite 交接

**輸入**是 [Phase 1 的分鐘表](../phase1/README.md#正式交付)（只讀 2023-07-01 至 2026-07-01 的列）、[Phase 2 的磁暴窗口](../phase2/README.md#正式交付)、[Phase 3 的平靜基準](../phase3/README.md#正式交付)和 [Phase 4 的磁暴密度擬合庫](../phase4/README.md#正式交付)。

Phase 5 直接讀取 Phase 4 儲存的磁暴一圈平均、逐場擬合與共用參數。三年練習樣本使用同一種一圈窗口建置。Phase 5 會核對磁暴分鐘上的結果。[交接規格](sqlite_handoff.md#phase-4-交接)

### 正式交付

| SQLite | 交接表 | 讀取方 |
| --- | --- | --- |
| [倍率估計庫](data/sqlite/swarm_a_phase5_r_history_2023_2026.sqlite) | `pseudo_sample`、`storm_history_test`、`analysis_metadata` | Phase 6 依 `storm_id` 讀取 `log_r_ridge` |

`log_r_ridge` 存的是自然對數。取 `exp(log_r_ridge)` 可得倍率 `R_est`。[一圈倍率庫](data/sqlite/swarm_a_phase5_orbit_r_2023_2026.sqlite)供本階段第二步使用。

## 使用前要知道

- 25 場等權的對數密度 RMSE 為 0.160231，`R_near` 為 0.172412。逐場配對的平均差約 1.4 個標準誤，穩定優勢仍待驗證。[評估報告](report.md#結果)
- 2026-12-27 起，`R_near` 是截止點前第一段安靜 3 圈的倍率（原名 `R_near2`）。計畫原本的 1 天版 `R_near` 已刪除。舊報告的名稱見[評估報告](report.md)開頭的說明。
- 評估是回溯分析。Phase 4 的共用參數由同一批 25 場決定。[評估限制](audit.md#已知限制)

## 重跑

從專案根目錄依序執行。兩個命令在驗證通過後各自取代同名輸出。Phase 4 重建後，須依同樣順序重建這兩份 Phase 5 輸出。

```powershell
python -B -m phases.phase5.code.prep_orbit_r
python -B -m phases.phase5.code.prep_r_history
```

## 測試

```powershell
python -m pytest phases/phase5/tests -q
```

## 檔案入口

| 類別 | 入口 |
| --- | --- |
| 程式與測試 | [倍率特徵](code/calc_r_history.py)、[磁暴評分](code/calc_storm_score.py)、[一圈倍率建置](code/prep_orbit_r.py)、[倍率估計建置](code/prep_r_history.py)、[測試](tests/) |
| 圖 | [程式關係圖](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md) |
| SQLite | [正式交付](#正式交付)、[本階段用一圈倍率庫](data/sqlite/swarm_a_phase5_orbit_r_2023_2026.sqlite) |
| Markdown | [交接規格](sqlite_handoff.md)、[執行規格](execution_plan.md)、[資料血緣](lineage.md)、[評估報告](report.md)、[審查報告](audit.md) |
