# Phase 5 Trial 16：Trial 14 每折重擬合 G

狀態：[done: negative]。與 [Trial 14](../trial14/README.md) 相同，只把固定的 `G_fit` 改成每次外層用 19 個訓練組重擬合。20 次外層仍都選 M0，外層對數密度 RMSE **0.204860**；固定 `G_fit` 的影響可忽略。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

- [結果](reports/trial16_r_estimate_report.md)
- `data/sqlite/swarm_a_phase5_trial16_r_estimate.sqlite`：本機衍生結果，不納入 Git

在專案根目錄執行 `python -B phases/phase5-trial/trial16/code/prep_trial16_r_estimate.py`。程式借用 Trial 14 的 `code/`。
