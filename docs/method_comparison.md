# 跨 Phase 方法比較與解讀限制

本頁只說明不同研究為何不能直接混用。整體現況見 [README](../README.md)，檔案位置見 [CATALOG](../CATALOG.md)，數值與逐式證據見[公式稽核](../reports/formula_audit.md)。本頁不另維護進度或輸出清單。

| 比較對象 | 必須保留的區別 | 詳細依據 |
| --- | --- | --- |
| Phase 1／2 與歷史研究 | 舊研究的重現需使用當時的來源。 | [Phase 1](../phases/phase1/README.md)、[Phase 2](../phases/phase2/README.md) |
| Phase 0 raw weather 與歷史 MSIS driver | raw 表的當期 Ap 格／當日 daily Ap，與歷史 driver 的已完成格／前一日 daily Ap 不同。 | [Phase 0 契約](../phases/phase0/README.md)、[公式稽核 P0-A](../reports/formula_audit.md) |
| POD 座標與 Orekit 標籤 | Astropy 輸出 GCRS，既有介面標記 GCRF；抽樣差異不代表全時段嚴格等價。 | [公式稽核 P0-C](../reports/formula_audit.md) |
| 歷史局部斜率與真實阻力衰減 | 斜率候選與工程檢查不等於物理校準；舊 trailing 候選還含完整圈的未來資訊。 | [公式稽核 P1-TR](../reports/formula_audit.md)、[Phase 1 歷史報告入口](https://github.com/anbychang/science_project/blob/ae73517b03cc3279a6d279b77ef6b60e8fb29167/phases/phase1/reports/README.md#歷史研究保留原件) |
| 峰值時間差與因果延遲 | 全窗口最大峰可能來自不同脈衝；歷史 orbitmean 診斷欄的填充值問題也不能當成主平滑輸出問題。 | [公式稽核 P2-N／P2-I](../reports/formula_audit.md)、[峰值比較報告](https://github.com/anbychang/science_project/blob/ae73517b03cc3279a6d279b77ef6b60e8fb29167/phases/phase2/reports/sme_l2_peak_comparison.md) |
| 模型 A（舊報告寫 Phase 3 M1）與 M0 | 模型 A 使用目標事件 L2 校準，兩者校準機會不同；誤差不能當成公平勝負。 | [Phase 3 報告](https://github.com/anbychang/science_project/blob/ae73517b03cc3279a6d279b77ef6b60e8fb29167/phases/phase3/reports/phase_3_final_report.md) |
| Phase 4 A 與 Phase 4 B | Phase 4 A 自由擬合逐場響應時間，Phase 4 B 固定共同響應時間，結果與正式 Phase 4 相同；分開擬合，不可互換參數。 | [Phase 4 A 報告](../phases/phase4-a/reports/trial4_joint_fit_tau15_report.md)、[Phase 4 B 報告](../phases/phase4-b/reports/shared_tau_grid_report.md) |
| 舊 Phase 5 各 Trial | 資料內擬合、留場評分、需上一圈 L2 與整場無 L2 是不同資料條件。 | [Trial 索引](trial_index.md)、[Phase 5 整合報告](../phases/phase5-trial/trial28/reports/phase_5_trial1_13_report.md) |
| Phase 5 V2 搜尋分數與外測誤差 | 同批事件參與挑因素與評分；回溯目標與 quiet-run 選段不等於事前可用特徵。 | [Ridge 報告](../phases/phase5-trial/trial29/reports/storm_r_ridge_report.md) |
| 事件總下降與磁暴額外下降 | 窗口含背景下降；固定有效比例與 POD 血緣不能代替獨立校準或無磁暴基準。 | [Phase 6 報告](../phases/phase6/reports/phase_6_final_report.md) |

新工作是否立項依 Anby 確認的計畫；未解問題與解除條件由 [ISSUE](../ISSUE.md) 維護，本頁不另列下一階段計畫。
