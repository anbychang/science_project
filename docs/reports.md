# 報告與分析輸出索引

報告依 Phase 放在 `phases/<phase>/reports/`；分析 CSV 放在所屬 Phase 的 `data/analysis/`；圖放在 `figures/`。重算程式位於所屬 Phase 的 `code/`。
GitHub 可直接閱讀的成果捷徑見 [OUTPUT.md](../OUTPUT.md)；本機 SQLite 檢查點不在 GitHub。
所有歷史、現行與 working Trial 的狀態及報告入口，見 [Trial 索引](trial_index.md)。
跨版本比較的限制見[方法比較](method_comparison.md)；進度與研究主線見 [README](../README.md)。

## 結案報告

- [Phase 6 density-to-decay](../phases/phase6/reports/phase_6_final_report.md)：固定 `B_eff` 下的 M0、Phase 5 V2 Ridge 與 POD 半長軸下降統整。

## 三年資料鏈

- [Phase 1 分鐘表驗證](../phases/phase1/reports/analysis_minutes_validation.md)
- [Phase 2 磁暴窗口](../phases/phase2/README.md)與 [Phase 3 分鐘密度](../phases/phase3/README.md)
- [Phase 0–1 完整審查](../phases/phase1/reports/phase0_1_audit.md)、[分鐘表與理想狀態的差距](../phases/phase1/reports/minute_table_against_ideal.md)
- [Phase 2 審查](../phases/phase2/reports/phase2_audit.md)、[Phase 3 審查](../phases/phase3/reports/phase3_audit.md)
- [Phase 0–3 整理與複查紀錄](../reports/three_year_chain_check.md)
- [Phase 0–7 公式稽核](../reports/formula_audit.md)

## 工作報告

- [Phase 5 最終報告](../phases/phase5/reports/phase_5_report.md)：整場沒有目標 L2 時，已測 GPR 沒有可採用的修正；列出證據與資料界線。
- [Phase 5 Trial1--Trial13 整合報告](../phases/phase5/reports/phase_5_trial1_13_report.md)：依十三次嘗試的順序整理方法、結果與圖。
- [Phase 6 重建來源驗證](../phases/phase6/reports/rebuilt_validation.md)：minute pairs 全欄一致；orbit score 保留微小數值差。
- [Phase 5 V2 Ridge](../phases/phase5-v2/reports/storm_r_ridge_report.md)：事件倍率估計的探索性主報告。

各 Trial 的報告、圖與消融實驗統一由 [Trial 索引](trial_index.md)進入。

### Phase 4 保存研究

- Phase 4 A：[逐場自由響應時間](../phases/phase4-a/reports/trial4_joint_fit_tau15_report.md)使用 25 場的軌道相位平均密度，逐場擬合倍率與響應時間。部分 Phase 5 Trial 沿用此來源。
- Phase 4 B：[4.75 小時共同響應研究](../phases/phase4-b/reports/shared_tau_grid_report.md)使用 25 場的軌道相位平均密度，擬合共用響應時間、增益及逐場倍率。既有 Phase 5 Ridge 的倍率目標來自此處。
