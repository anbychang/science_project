# Phase 6：比較磁暴期間的半長軸下降

狀態：[done: descriptive]。已完成 25 場回溯比較。

## 這個階段做什麼

用同一個有效比例 `B_eff`，把完整 MSIS 密度和 Phase 5 Ridge 密度分別換算成半長軸下降，再和精密軌道資料（POD）比較。

## SQLite 交接

**輸入**是 [Phase 1 分鐘表](../phase1/README.md#正式交付)（只讀 2023-07-01 至 2026-07-01 的列）、[Phase 2 磁暴窗口](../phase2/README.md#正式交付)、[Phase 4 磁暴密度擬合庫](../phase4/README.md#正式交付)和 [Phase 5 倍率估計庫](../phase5/README.md#正式交付)。

Phase 6 讀 Phase 4 的磁暴一圈密度，以及 Phase 5 的 `storm_history_test.log_r_ridge`。各場用 `storm_id` 配對，並核對兩階段的增益相同。[交接規格](sqlite_handoff.md#phase-5-交接)

### 正式交付

| SQLite | 交接表 | 讀取方 |
| --- | --- | --- |
| [磁暴下降庫](data/sqlite/swarm_a_phase6_storm_decay_2023_2026.sqlite) | `storm_decay_minute`、`orbit_score`、`storm_decay`、`analysis_metadata` | Phase 6 圖表與報告。逐場結果讀 `storm_decay`，總分讀 `analysis_metadata.decay_diff` |

[有效比例庫](data/sqlite/swarm_a_phase6_beff_2023_2026.sqlite)供本階段換算下降使用，保存擬合的 `B_eff` 及各連續段結果。

## 使用前要知道

- 25 場等權的總下降平均絕對誤差，完整 MSIS 為 **63.707 m**，Ridge 為 **37.177 m**。總下降改善率為 **41.64%**，95% 場次重抽樣區間為 **23.02% 至 57.31%**。[評分結果](report.md#p64總下降改善率)
- 每場加總符合條件的相鄰圈變化。資料有缺口時，各連續段分開計算。[計分規格](execution_plan.md#步驟-3總下降改善率)
- 這是回溯比較。有效比例和評分使用同一批三年資料，窗口下降也包含背景下降。

## 重跑

在專案根目錄依序執行。前兩步驗證後會取代同名 SQLite，第三步會更新正式圖檔。

```powershell
python -B -m phases.phase6.code.prep_beff
python -B -m phases.phase6.code.prep_storm_decay
python -B -m phases.phase6.code.prep_figures
```

## 測試

```powershell
python -m pytest phases/phase6/tests -q
```

## 檔案入口

| 類別 | 入口 |
| --- | --- |
| 程式與測試 | [下降計算](code/calc_decay.py)、[輸入載入](code/load_phase6_inputs.py)、[有效比例建置](code/prep_beff.py)、[磁暴下降建置](code/prep_storm_decay.py)、[製圖](code/prep_figures.py)、[測試](tests/) |
| 圖 | [程式關係圖](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md)、[研究圖表](report.md#p64總下降改善率) |
| SQLite | [正式交付](#正式交付)、[本階段用有效比例庫](data/sqlite/swarm_a_phase6_beff_2023_2026.sqlite) |
| Markdown | [交接規格](sqlite_handoff.md)、[執行規格](execution_plan.md)、[資料血緣](lineage.md)、[驗證與結果](report.md) |
