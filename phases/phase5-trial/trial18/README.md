# Phase 5 Trial 18：我們的模型與 MSIS 加權混合

狀態：[done: negative]。在對數密度上混合我們的模型（`R_quiet`）與完整 MSIS，權重可以固定或隨 `h` 改變。依事先固定的規則，外層 RMSE **0.205838**，沒有打敗只用我們的模型（0.205127）；MSIS 為 0.234198，`R_fit` 天花板為 0.113044。權重跟 `h` 無關。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

- [方法、結果與事後檢查](reports/trial18_msis_blend_report.md)
- `data/sqlite/swarm_a_phase5_trial18_msis_blend.sqlite`：本機衍生結果，不納入 Git

在專案根目錄執行 `python -B phases/phase5-trial/trial18/code/prep_trial18_blend.py`；測試用 `python -B -m pytest phases/phase5-trial/trial18 -q`。程式借用 Trial 14 的 `code/`。
