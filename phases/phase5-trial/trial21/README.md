# Phase 5 Trial 21：放寬平靜條件，拉近磁暴

狀態：[done: partial]。資料截止在 SYM-H 最低點前 24 h，往前取 0.5–3 天、`|H|` 不超過 25–100 nT 的圈估計背景 R；只用截止點之後的分鐘評分。依事先固定的規則得到 **0.204149**，比平靜期 R 的 0.210643 好一點。有安靜圈的場次改善明顯：「1 d，100 nT」下 16 場中 11 場變好，平均誤差 0.224 → 0.157。挑選規則偏好退回平靜期 R 的候選，正式分數因此偏保守。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

- [資料條件、做法、結果與事後檢查](reports/trial21_near_quiet_report.md)
- `data/sqlite/swarm_a_phase5_trial21_near_quiet.sqlite`：本機衍生結果，不納入 Git

在專案根目錄執行 `python -B phases/phase5-trial/trial21/code/prep_trial21_near_quiet.py`；測試用 `python -B -m pytest phases/phase5-trial/trial21 -q`。程式借用 Trial 20 與 Trial 14 的 `code/`。
