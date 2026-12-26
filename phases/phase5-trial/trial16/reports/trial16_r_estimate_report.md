# Phase 5 Trial 16：Trial 14 每折重擬合 G

狀態：[done: negative]，2026-12-26。

## 改了什麼

方法與 [Trial 14](../../trial14/reports/trial14_r_estimate_report.md) 相同，只改 `G_fit`：

- Trial 14 固定用 Phase 4 的 `G_fit`。它用全部 25 場擬合，所以考卷那組也參與過。
- Trial 16 每次外層只用 19 個訓練組，以 Phase 4 的每場等權公式重擬合 `G_fit`。內層挑選、訓練答案 `ln(R_fit / R_quiet)` 與考卷分數都用這個 `G_fit`。`tau` 仍固定 4.75 h。

## 結果

| 方法 | 對數密度 RMSE |
| --- | ---: |
| M0，固定 `G_fit` | 0.205127 |
| M0，每折 `G_fit` | 0.204860 |
| **Trial 16 外層** | **0.204860** |
| `R_fit`（上限，固定 `G_fit`） | 0.113044 |

- 20 次外層都選 M0，所以外層分數等於「每折 `G_fit` 的 M0」。
- 每折 `G_fit` 在 0.000680036 到 0.000713248 1/nT 之間，Phase 4 的值是 0.000689835。
- 固定與每折 `G_fit` 的分數差 0.000267。固定 `G_fit` 造成的偏樂觀可以忽略。

## 資料與重算

SQLite `data/sqlite/swarm_a_phase5_trial16_r_estimate.sqlite`（本機，不納入 Git）。`storm_r_outer.gain_per_nt` 存每折的 `G_fit`。入口 [`code/prep_trial16_r_estimate.py`](../code/prep_trial16_r_estimate.py)。
