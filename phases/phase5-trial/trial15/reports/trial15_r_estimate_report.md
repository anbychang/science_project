# Phase 5 Trial 15：Trial 14 加上季節 sin

狀態：[done: negative]，2026-12-26。

## 改了什麼

方法與 [Trial 14](../../trial14/reports/trial14_r_estimate_report.md) 相同，只多第 7 個特徵：

| 特徵 | 定義 |
| --- | --- |
| `d_sin_season` | `sin(2*pi*日數/365.25)`，窗口平均減平靜期平均 |

理由：Trial 14 的 `d_cos_season` 只用 `cos`，春分和秋分得到相同的值。加上 `sin` 後兩者可以分開。候選從 53 個增加到 7 + 21 × 3 + 2 = 72 個。

## 結果

| 方法 | 對數密度 RMSE | `ln R` RMSE |
| --- | ---: | ---: |
| M0：直接用 `R_quiet` | 0.205127 | 0.171167 |
| **Trial 15 外層** | **0.205127** | **0.171167** |
| `R_fit`（上限） | 0.113044 | 0 |

20 次外層都選 M0，最終模型也是 M0。多一個季節特徵沒有改變結果。限制同 Trial 14。

## 資料與重算

SQLite `data/sqlite/swarm_a_phase5_trial15_r_estimate.sqlite`（本機，不納入 Git），表與 Trial 14 相同，`storm_r_feature` 多一欄 `d_sin_season`。入口 [`code/prep_trial15_r_estimate.py`](../code/prep_trial15_r_estimate.py)。
