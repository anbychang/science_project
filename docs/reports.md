# 報告與分析輸出索引

報告依 Phase 放在 `phases/<phase>/reports/`；分析 CSV 放在所屬 Phase 的 `data/analysis/`；圖放在 `figures/`。重算程式位於所屬 Phase 的 `code/`。
GitHub 可直接閱讀的成果捷徑見 [OUTPUT.md](../OUTPUT.md)；本機 SQLite 檢查點不在 GitHub。
所有歷史、現行與 working Trial 的狀態及報告入口，見 [Trial 索引](trial_index.md)。
跨版本比較的限制見[方法比較](method_comparison.md)；進度與研究主線見 [README](../README.md)。

## 結案報告

- [Phase 3 密度響應](../phases/phase3/reports/phase_3_final_report.md)：凍結的 25 場 M1 歷史基線；不作後續密度分析的固定參數。
- [Phase 6 density-to-decay](../phases/phase6/reports/phase_6_final_report.md)：固定 `B_eff` 下的 M0、Phase 5 V2 Ridge 與 POD 半長軸下降統整。
- [Phase 7 五場逐圈計分](../phases/phase7/reports/five_storm_orbit_scores.md)：外部事件的 M0／Ridge 探索性比較；差異極小，沒有模型勝出結論。

## Phase 2 三年與 Phase 2R 十二年

三年接上 Phase 1 的結果見 [新驗證報告](../phases/phase2/reports/minute_window_comparison.md)，操作見 [Phase 2](../phases/phase2/README.md)。十二年遷移延後到 [Phase 2R](../../science_project_3y_12y/phases/phase2r/README.md)；保存研究從[報告索引](../phases/phase2/reports/README.md)進入。[Graphify 三年關係圖](../phases/phase2/graphify-out/graph.html) 已對應目前入口，十二年不在本輪範圍。

### 保存歷史研究

以下報告與 Phase 2R 資料保留原位、原版本；下游仍依各自保存來源，不以隔離重跑結果取代。

- [三年最終報告](../phases/phase2/reports/phase_2_final_report.md)：保存的 P2.6 檢查點與描述性 peak QC。
- [三年 SME 方法報告](../phases/phase2/reports/phase_2_sme_report.md)：保存研究的方法與來源。
- [十二年最終報告](../../science_project_3y_12y/phases/phase2r/reports/phase_2r_final_report.md)：保存的 P2R.6 檢查點與 46 場逐場圖。

### 上輪隔離重跑檢查

- [三年比對](../phases/phase2/reports/rebuilt_validation_2023_2026.md)、[十二年比對](../../science_project_3y_12y/phases/phase2/reports/rebuilt_validation_2014_2026.md)：記錄既有隔離重跑的事件／分鐘 key、smooth／peak QC 核對，以及 rate、sigma、orbitmean 缺值差異；不是本輪新增研究結果。

### 磁暴出現率稽核：獨立輸出

- [逐年太陽活動、門檻、合併與排除對照](../../science_project_3y_12y/phases/phase2/reports/storm_occurrence_audit_2014_2026.md)：比較前九年與最近三年，分清觀測活動差異與選取規則的作用；不改正式事件與舊研究結果。
- [稽核 SQLite](../phases/phase2/data/sqlite/audit_storm_occurrence_2014_2026.sqlite)、[年度圖](../phases/phase2/figures/audit_storm_occurrence_2014_2026.png)。原 Graphify 保持原樣，未索引本輪新增稽核。

## Phase 1 現行交付與驗收

- [SQLite 交接規格與 Phase 2 檢查](../phases/phase1/docs/sqlite_handoff.md)：檔案、表、時間鍵、單位、缺值與 SQL 使用方式。

日常操作見 [Phase 1 README](../phases/phase1/README.md)，當前與歷史驗收由[報告索引](../phases/phase1/reports/README.md)分流；本頁不複製驗收數值。

## Phase 1 歷史候選與 10 分鐘報告

以下三份報告保留原檔位置、當時方法與來源，不作現行分鐘交付的驗收證據。現行／歷史分流見[Phase 1 報告索引](../phases/phase1/reports/README.md)。

- [Phase 1 三年軌道分析](../phases/phase1/reports/orbit_analysis_report.md)：歷史候選軌道衰減率報告；不作新 feature 庫的驗收證據。
- [Phase 1 舊 10 分鐘紀錄](../phases/phase1/reports/phase_1_final_report.md)：歷史資料產品，不作現行輸入。
- [Phase 1 十二年軌道分析](../../science_project_3y_12y/phases/phase1/reports/orbit_analysis_report_2014_2026.md)：歷史候選報告；保留當時方法與來源。

## 工作報告

- [Phase 5 最終報告](../phases/phase5/reports/phase_5_report.md)：整場沒有目標 L2 時，已測 GPR 沒有可採用的修正；列出證據與資料界線。
- [Phase 5 Trial1--Trial13 整合報告](../phases/phase5/reports/phase_5_trial1_13_report.md)：依十三次嘗試的順序整理方法、結果與圖。
- [Phase 6 重建來源驗證](../phases/phase6/reports/rebuilt_validation.md)：minute pairs 全欄一致；orbit score 保留微小數值差。
- [Phase 7 歷史 score 驗證](../phases/phase7/reports/rebuilt_validation.md)：可比 key／數值一致，保留版本文字差異及主 score 缺少歷史對照的限制。
- [Phase 5 V2 Ridge](../phases/phase5-v2/reports/storm_r_ridge_report.md)：事件倍率估計的探索性主報告。
- [Phase 2 峰值比較](../phases/phase2/reports/sme_l2_peak_comparison.md)：歷史 P2.6 峰值時間的描述性解讀。
- [Phase 2 歷史來源下載稽核](../phases/phase2/reports/source_download_audit.md)：原始下載與來源缺口證據。

各 Trial 的報告、圖與消融實驗統一由 [Trial 索引](trial_index.md)進入。

### Phase 4 保存研究

- [逐場自由響應時間](../phases/phase4/reports/trial4_joint_fit_tau15_report.md)使用 25 場的軌道相位平均密度，逐場擬合倍率與響應時間。部分 Phase 5 Trial 沿用此來源。
- [4.75 小時共同響應研究](../phases/phase4-v2/reports/shared_tau_grid_report.md)使用 25 場的軌道相位平均密度，擬合共用響應時間、增益及逐場倍率。既有 Phase 5 Ridge 的倍率目標來自此處。
