# Phase 5 Trial 24：Ridge 學該信 R_near2 還是 R_quiet

狀態：[done: negative]，2026-12-27。`R_near2` 改成往前找到有安靜 3 圈（每分鐘 `|H|` <= 100 nT）為止，25 場都找得到，最遠在截止點前 17 天。Ridge 從 `ln R_near2` 與 `ln R_quiet` 的中點開始，用 10 個特徵學要偏向哪一邊。外層 20 次都選 M0（只用中點，不學），t0 - 24 h 之後的對數密度 RMSE 是 **0.178380**：比 `R_quiet`（0.223897）好，但比只用 `R_near2`（0.172412）和現行 `R_near`（0.168025）差。單一特徵和目標的相關可達 0.43，但在留一組驗證中，沒有任何 Ridge 穩定贏過中點。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

2026-12-28 註：`R_near2` 後來改名為 `R_near`；本頁所稱的 1 天 `R_near` 已刪除。本頁保留當時的名稱與數字。

- [定義、特徵、結果與學習過程](reports/trial24_ridge_choice_report.md)
- `data/sqlite/swarm_a_phase5_trial24_ridge_choice.sqlite`：本機衍生結果，不納入 Git

在專案根目錄執行 `python -B phases/phase5-trial/trial24/code/prep_trial24_ridge_choice.py`；測試用 `python -B -m pytest phases/phase5-trial/trial24 -q`。程式借用 Trial 14、20、21、23 的 `code/`。
