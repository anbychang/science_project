# Phase 5 Trial 20：把平靜期往前拉長

狀態：[done: negative]。資料截止時間不變，把平靜期往前拉長到 1–5 天、活動門檻放寬到 `|H|` <= 25–100 nT。20 次外層都選原本的 `R_quiet`，外層對數密度 RMSE **0.205127**。拉長後的 R 跟 `R_quiet` 幾乎一樣（相關 0.95–0.99），所以偏差不是來自平靜期太短，而是平靜期之後背景又變了。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

- [做法、結果與對先前說法的修正](reports/trial20_long_quiet_report.md)
- `data/sqlite/swarm_a_phase5_trial20_long_quiet.sqlite`：本機衍生結果，不納入 Git

在專案根目錄執行 `python -B phases/phase5-trial/trial20/code/prep_trial20_long_quiet.py`；測試用 `python -B -m pytest phases/phase5-trial/trial20 -q`。程式借用 Trial 14 的 `code/` 與 Phase 3、4 的程式。
