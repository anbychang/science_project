# Phase 5 Trial 19：在新框架重做 Phase 5 V2 的 Ridge

狀態：[done: negative]。沿用 V2 選出的三個特徵（`ln R_quiet`、平靜期前 24 h 的 SME 平均、平靜期的 81 天 F10.7），用 Trial 14 的候選與 Trial 17 的挑選規則。外層對數密度 RMSE **0.217877**，比 M0 的 0.205127 差。直接用 V2 的固定 Ridge 得到 0.180893，但特徵是看過同樣 25 場才選的，而且 20 組中只有 11 組變好。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

- [方法、結果與事後檢查](reports/trial19_ridge_report.md)
- `data/sqlite/swarm_a_phase5_trial19_ridge.sqlite`：本機衍生結果，不納入 Git

在專案根目錄執行 `python -B phases/phase5-trial/trial19/code/prep_trial19_ridge.py`；測試用 `python -B -m pytest phases/phase5-trial/trial19 -q`。程式借用 Trial 14 與 Trial 17 的 `code/`。
