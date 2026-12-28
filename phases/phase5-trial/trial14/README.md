# Phase 5 Trial 14：用平靜期 R 與天氣資料估計每場 R

狀態：[done: negative]。依 [Phase 5 執行規格](../trial28/docs/plans/phase_5_execution_plan.md)原樣執行。20 次外層都選 M0（不修正），外層對數密度 RMSE **0.205127**，等於直接用平靜期 R；上限 `R_fit` 是 0.113044。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

- [方法、結果與事後檢查](reports/trial14_r_estimate_report.md)
- `data/sqlite/swarm_a_phase5_trial14_r_estimate.sqlite`：本機衍生結果，不納入 Git
- [Trial 15](../trial15/README.md) 與 [Trial 16](../trial16/README.md) 借用本目錄的程式，各改一個設定

在專案根目錄執行 `python -B phases/phase5-trial/trial14/code/prep_r_estimate.py`；測試用 `python -B -m pytest phases/phase5-trial/trial14 -q`。
