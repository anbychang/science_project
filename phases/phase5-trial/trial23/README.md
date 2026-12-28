# Phase 5 Trial 23：R_near2，截止點前最近的安靜 3 圈

狀態：[done: partial]，2026-12-27。`R_near2` 取截止點（t0 - 24 h）前最近一段「每分鐘 `|H|` <= 100 nT 的連續 3 圈」算 R，往前最多找 2 天或 7 天。外層 20 次都選 2 天，t0 - 24 h 之後的對數密度 RMSE 是 **0.169318**，和現行 `R_near` 的 0.168025 相當（20 組中 9 組較好，差異在一個標準誤內），比 `R_quiet` 的 0.223897 好。7 天找到更多場，但遠的 3 圈不準，分數是 0.177511。`R_near2` 定義較簡單，但沒有比 `R_near` 準，所以先不取代。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

2026-12-28 註：`R_near2` 後來改名為 `R_near`；本頁所稱的 1 天 `R_near` 已刪除。本頁保留當時的名稱與數字。

- [定義、結果與逐場檢查](reports/trial23_near2_report.md)
- `data/sqlite/swarm_a_phase5_trial23_near2.sqlite`：本機衍生結果，不納入 Git

在專案根目錄執行 `python -B phases/phase5-trial/trial23/code/prep_trial23_near2.py`；測試用 `python -B -m pytest phases/phase5-trial/trial23 -q`。程式借用 Trial 14、20、21 的 `code/`。
