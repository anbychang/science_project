# Phase 7：用早期磁暴做外部驗證

狀態：[done: descriptive]。已完成 24 場外部回溯比較。

## 這個階段做什麼

把 Phase 4 到 6 的參數和 Ridge 全部固定，拿 2023-07-01 以前、模型沒看過的 24 場磁暴，比較 Ridge 和 M0 的總下降誰比較接近 POD。

## SQLite 交接

**輸入**是從十二年工作區複製的原始檔（`data/raw/`，附 SHA-256 清單），以及 [Phase 4 擬合庫](../phase4/README.md#正式交付)、[Phase 5 倍率估計庫](../phase5/README.md#正式交付)、[Phase 6 有效比例庫](../phase6/README.md#正式交付)的凍結參數。十秒平均軌道沿用十二年工作區已核對的結果。[交接規格](sqlite_handoff.md)

### 正式交付

| SQLite | 交接表 | 讀取方 |
| --- | --- | --- |
| [磁暴分數庫](data/sqlite/swarm_a_phase7_storm_scores_2014_2023.sqlite) | `storm_score`、`analysis_metadata` | Phase 7 報告。總分讀 `analysis_metadata.decay_diff` |

[分鐘庫](data/sqlite/swarm_a_phase7_minutes_2014_2023.sqlite)與[原始庫](data/sqlite/swarm_a_phase7_raw_2014_2023.sqlite)供本階段計分使用。

## 使用前要知道

- 總下降改善率為 **51.26%**，95% 場次重抽樣區間為 **35.17% 至 63.34%**，Ridge 在 19/24 場比較接近 POD。[結果](report.md#結論)
- 計分前，同一套程式在三年資料上重現了 Phase 5 的 25 個 `log_r_ridge` 與 Phase 6 的逐場誤差。[方法確認](report.md#方法確認)
- 這是外部事件的回溯比較，不是事前預報。改善主要來自暴前平靜倍率 `R_near2`。[解讀與限制](report.md#怎麼解讀)

## 重跑

在專案根目錄依序執行。第 2 步讀十二年工作區的十秒平均軌道。每步驗證後取代同名輸出。

```powershell
python -B -m phases.phase7.code.down_phase7_sources
.\.orekitvenv\Scripts\python.exe -B -m phases.phase7.code.prep_phase7_minutes
.\.orekitvenv\Scripts\python.exe -B -m phases.phase7.code.prep_phase7_scores
```

## 測試

```powershell
python -m pytest phases/phase7/tests -q
```

## 檔案入口

| 類別 | 入口 |
| --- | --- |
| 程式與測試 | [資料段](code/calc_phase7_segments.py)、[各場計算](code/calc_phase7_storms.py)、[輸入載入](code/load_phase7_inputs.py)、[原始檔複製](code/down_phase7_sources.py)、[分鐘庫建置](code/prep_phase7_minutes.py)、[計分](code/prep_phase7_scores.py)、[測試](tests/) |
| SQLite | [正式交付](#正式交付)、[分鐘庫](data/sqlite/swarm_a_phase7_minutes_2014_2023.sqlite)、[原始庫](data/sqlite/swarm_a_phase7_raw_2014_2023.sqlite) |
| Markdown | [交接規格](sqlite_handoff.md)、[執行規格](execution_plan.md)、[資料血緣](lineage.md)、[驗證與結果](report.md) |
