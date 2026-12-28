# Phase 5 Trial 17：弱磁暴是否把 G 的偏差擠進 R

狀態：[done: negative]。假設不成立：用共用 G 造成的 R 偏差 RMS 只有 0.058，而且跟磁暴強弱無關。用 `H` 平均與 `H` 變異預測，外層對數密度 RMSE **0.210443**，比平靜期 R 的 0.205127 差。挑選規則改為逐組相減的 `ln R` 誤差。 本試驗已凍結；現行主線見 [Phase 5](../../phase5/README.md)。

- [假設、兩個檢驗與結論](reports/trial17_gain_leverage_report.md)
- `data/sqlite/swarm_a_phase5_trial17_r_estimate.sqlite`：本機衍生結果，不納入 Git

在專案根目錄執行 `python -B phases/phase5-trial/trial17/code/prep_trial17_r_estimate.py`；測試用 `python -B -m pytest phases/phase5-trial/trial17 -q`。程式借用 Trial 14 的 `code/`。
