# Phase 5 Trial 15：Trial 14 加上季節 sin

狀態：[done: negative]。與 [Trial 14](../trial14/README.md) 相同，只多一個特徵 `d_sin_season`，讓季節特徵能分出春天和秋天。20 次外層仍都選 M0，外層對數密度 RMSE **0.205127**。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

- [結果](reports/trial15_r_estimate_report.md)
- `data/sqlite/swarm_a_phase5_trial15_r_estimate.sqlite`：本機衍生結果，不納入 Git

在專案根目錄執行 `python -B phases/phase5-trial/trial15/code/prep_trial15_r_estimate.py`。程式借用 Trial 14 的 `code/`。
