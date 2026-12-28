# Phase 7：用三年以外的磁暴做外部驗證

狀態：[done: descriptive]。2026-12-27 完成 5 場外部回溯比較（2023 年上半年 4 場、2026 年 1 場）。

## 這個階段做什麼

把 Phase 4 到 6 的參數和 Ridge 全部固定，再拿三年（2023-07-01 至 2026-07-01）以外、模型沒看過的磁暴評分。問題是 Ridge 和 M0 的總下降誰比較接近 POD。

Anby 於 2026-12-27 決定只用兩組磁暴：`2023h1` 是 [2023-01-01, 2023-07-01)，`2026` 是 2026-07-01 到 Phase 1 結束。兩組的計分場合起來算總分。

## SQLite 交接

**輸入**是 [Phase 1 分鐘表](../phase1/README.md#正式交付)，以及 [Phase 4 擬合庫](../phase4/README.md#正式交付)、[Phase 5 倍率估計庫](../phase5/README.md#正式交付)、[Phase 6 有效比例庫](../phase6/README.md#正式交付)的凍結參數。計分前的三年核對另讀 [Phase 5 一圈倍率庫](../phase5/data/sqlite/swarm_a_phase5_orbit_r_2023_2026.sqlite)與 [Phase 6 磁暴下降庫](../phase6/README.md#正式交付)。Phase 7 沒有自己的原始檔或分鐘庫。[交接規格](sqlite_handoff.md)

### 正式交付

| SQLite | 交接表 | 讀取方 |
| --- | --- | --- |
| [磁暴分數庫](data/sqlite/swarm_a_phase7_storm_scores.sqlite) | `storm_score`、`orbit_score`、`storm_minute`、`analysis_metadata` | Phase 7 報告與出圖程式。總分讀 `analysis_metadata.decay_diff`，逐場讀 `storm_score`，逐圈下降讀 `orbit_score`，窗口內密度比值讀 `storm_minute` |

## 使用前要知道

- 5 場的總下降改善率為 **61.00%**，95% 場次重抽樣區間為 **34.00% 至 76.01%**。[結果](report.md#結論)
- 只有 5 場，區間很寬。2026 年那一場的 SME 來自 CDPP，版本可能和訓練用的 SuperMAG 不同。[限制](report.md#限制)
- 報告中 2014-07 至 2023-06 的 24 場是 2026-12-27 較早一次執行的紀錄，不是現行 Phase 7 的結果。[較早的 24 場](report.md#較早的-24-場結果2026-12-27)
- 建置程式先在三年資料上重現 Phase 5 的 `log_r_est` 與 Phase 6 的逐場誤差。不符就停止，不寫輸出。[方法確認](report.md#方法確認)
- 這是外部事件的回溯比較，不是事前預報。報告沒有分開暴前平靜倍率 `R_near` 與 Ridge 其他特徵各自的貢獻。[可以主張與不能主張](report.md#可以主張與不能主張)

## 重跑

先完成 Phase 1、4、5、6 的重建，再從專案根目錄執行。驗證通過後取代同名輸出。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase7.code.prep_phase7_scores
.\.orekitvenv\Scripts\python.exe -B -m phases.phase7.code.prep_phase7_figures
```

第二行讀分數庫的 `storm_score` 與 `orbit_score`，在 `figures/` 畫出每場及 5 場總覽的半長軸下降圖。

## 測試

```powershell
python -m pytest phases/phase7/tests -q
```

## 檔案入口

| 類別 | 入口 |
| --- | --- |
| 程式與測試 | [資料段](code/calc_phase7_segments.py)、[各場計算](code/calc_phase7_storms.py)、[輸入載入](code/load_phase7_inputs.py)、[計分](code/prep_phase7_scores.py)、[畫圖](code/prep_phase7_figures.py)、[測試](tests/) |
| 圖 | [逐場下降圖](report.md#逐場圖軌道下降與預測)、[圖檔](figures/) |
| SQLite | [正式交付](#正式交付) |
| Markdown | [交接規格](sqlite_handoff.md)、[執行規格](execution_plan.md)、[資料血緣](lineage.md)、[驗證與結果](report.md) |
