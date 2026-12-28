# Phase 5 Trial 25：學一個權重 w，決定信 R_near2 幾成

狀態：[done: negative]，2026-12-27。`ln R_est = ln R_quiet + w * (ln R_near2 - ln R_quiet)`，`w` 可以固定、學一個常數，或隨「安靜 3 圈是多久以前」改變。外層 20 次中有 17 次選 `w = 1`（只用 `R_near2`），t0 - 24 h 之後的對數密度 RMSE 是 **0.194941**，比只用 `R_near2` 的 0.172412 差。另外 3 次學出的權重把結果拉差：例如 S20240812T1652 的 `w` 被學成 0.30，誤差從約 0.08 變成 0.295。全部 25 場一起學時，常數 `w` = 0.815；分段時，3 天內 0.92、3 天以外 0.41，但這些值在留一組時不穩定。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

2026-12-28 註：`R_near2` 後來改名為 `R_near`；本頁所稱的 1 天 `R_near` 已刪除。本頁保留當時的名稱與數字。

- [定義、規則、結果與逐場檢查](reports/trial25_weight_report.md)
- `data/sqlite/swarm_a_phase5_trial25_weight.sqlite`：本機衍生結果，不納入 Git

在專案根目錄執行 `python -B phases/phase5-trial/trial25/code/prep_trial25_weight.py`；測試用 `python -B -m pytest phases/phase5-trial/trial25 -q`。資料步驟借用 Trial 24 的 `collect()`。
