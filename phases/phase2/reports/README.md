# Phase 2 報告索引

這裡列出三年研究報告。十二年報告保留在 [另一個工作區](../../../../science_project_3y_12y/phases/phase2r/README.md)。

## 目前驗收

- [三年分鐘窗口比對](minute_window_comparison.md)記錄 v4 與 v3 的事件、窗口及峰值差異。

## 前次驗證

- [Phase 1分鐘合併與Phase 2驗證](../../phase1/reports/unified_minutes.md)：Phase 2只讀一張正式分鐘表與十秒mean，原分析結果不變。

- [只讀Phase 1的一分鐘交接驗證](sqlite_only_handoff.md)：密度模型與分鐘配對前移Phase 1；Phase 2只讀三份Phase 1 SQLite，另檔核對新舊結果。

- [三年 SQLite 交接驗證](phase1_sqlite_validation_2023_2026.md)：同一份交付的完整性檢查、25 場／217,912 分鐘、逐欄比對及資料保護結果。
- [現行規格](../docs/plans/phase_2_execution_plan.md)、[SQLite 交接規格](../docs/sqlite_handoff.md)、[現行資料血緣](../docs/lineage/storm_analysis.md)、[操作入口](../README.md)。

## 保存研究

- [三年最終報告](phase_2_final_report.md)、[SME 方法報告](phase_2_sme_report.md)。
- 三年[原計畫](../docs/plans/PLAN.md)／[原血緣](../docs/lineage/phase_2_storm_dataset.md)。

## 先前檢查

- [三年隔離重跑](rebuilt_validation_2023_2026.md)：先前歷史來源重跑，不是本次新流程。
- [資料來源研究](../docs/plans/research_phase_2_data_sources.md)、[分鐘時間定義](../docs/plans/research_minute_timestamp_semantics.md)。

舊報告的「現行」指寫作當時。[Graphify 三年關係圖](../graphify-out/graph.html) 已納入目前入口；圖只供導覽，不是資料或物理驗收。

## 來源與峰值解讀

- [歷史來源下載稽核](source_download_audit.md)：由跨 Phase 血緣索引移入，保留原始下載與查核證據。
- [歷史 P2.6 峰值比較](sme_l2_peak_comparison.md)：SME 與密度比值峰的時間比較，不是絕對密度振幅或因果延遲。
