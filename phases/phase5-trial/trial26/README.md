# Phase 5 Trial 26：從 R_near2 往 R_quiet 或反方向調整，不限大小

狀態：[done: negative]，2026-12-27。`ln R_est = ln R_near2 + d * (v_age * (1 - exp(-age / 尺度)) + v_extra * 額外特徵)`，`d = ln R_near2 - ln R_quiet`。懲罰可以是 0，所以調整可以很大，也可以往反方向。外層 t0 - 24 h 之後的對數密度 RMSE 是 **0.180071**，比不調整的 `R_near2`（0.172412）差：20 組中只有 2 組變好。25 場一起看時，3 圈越遠越該往 `R_quiet` 退（`v_age` 約 -0.4 到 -0.5），但最需要調整的幾場，真正的 R 比 `R_near2` 和 `R_quiet` 都低或都高，沿著「兩個 R 之間」的方向怎麼調都修不好。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

2026-12-28 註：`R_near2` 後來改名為 `R_near`；本頁所稱的 1 天 `R_near` 已刪除。本頁保留當時的名稱與數字。

- [模型、候選、結果與逐場檢查](reports/trial26_adjust_report.md)
- `data/sqlite/swarm_a_phase5_trial26_adjust.sqlite`：本機衍生結果，不納入 Git

在專案根目錄執行 `python -B phases/phase5-trial/trial26/code/prep_trial26_adjust.py`；測試用 `python -B -m pytest phases/phase5-trial/trial26 -q`。資料步驟借用 Trial 24 的 `collect()`。
