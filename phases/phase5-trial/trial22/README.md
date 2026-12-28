# Phase 5 Trial 22：Ridge 用 R_quiet 與 R_near 學出 R_est

狀態：[done: positive]。特徵是 `ln R_near - ln R_quiet`、有沒有近期安靜圈、平靜期距截止點的天數與 `ln R_quiet`；只用 t0 - 24 h 之後的分鐘訓練與評分。依事先固定的規則，外層 RMSE **0.160378**，`R_quiet` 0.210643，直接用 `R_near` 0.167152，MSIS 0.235769，`R_fit` 0.113905。20 次都選 `{d_log_r_near, near_found}` 的 Ridge。`R_near` 的天數與門檻是看過 Trial 21 才定的。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

- [特徵、目標、結果與限制](reports/trial22_ridge_near_report.md)
- `data/sqlite/swarm_a_phase5_trial22_ridge_near.sqlite`：本機衍生結果，不納入 Git

在專案根目錄執行 `python -B phases/phase5-trial/trial22/code/prep_trial22_ridge_near.py`；測試用 `python -B -m pytest phases/phase5-trial/trial22 -q`。程式借用 Trial 14、17、20、21 的 `code/`。
