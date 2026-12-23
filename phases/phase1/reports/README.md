# Phase 1 報告索引

目前交付是完整一分鐘表。舊報告只記錄當時研究；全部留在原位，不改寫、不搬動。

## 三年目前交付

[分鐘表合併驗證](unified_minutes.md)：三年只有一張正式分鐘表；觀測密度只保留配對平均，Phase 2只讀合併表與十秒mean。

## 前次三年交接

[前次一分鐘環境交接驗證](../../phase2/reports/sqlite_only_handoff.md)：Phase 1先完成SME、MSIS與分鐘配對，交付新的6欄完整分鐘表；Phase 2只讀Phase 1 SQLite。原51欄表、十秒mean、十二年及舊研究結果保留不變。

## 既有feature交付與檢查

以下是舊版三年／十二年 feature 的驗收證據，不是新版合併分鐘表的欄位定義。當時的列數、缺值、重算樣本與測試結果依各報告，不在索引另存一份。

| 報告 | 用途 |
| --- | --- |
| [交付與驗證](phase_1_feature_handoff.md) | 主要檢查報告：修改、測試、缺值、舊程式重跑差異及未完成事項 |
| [驗收環境](phase_1_environment.md) | 當時使用的套件、軌道計算工具與無快取重算窗口 |
| [檔案內容指紋](phase_1_fingerprints.md) | 固定當時來源、程式和四份交付資料的 SHA256 |

## 歷史研究：保留原件

以下三份不是目前一分鐘表的驗收報告。原文中的「現行」是指寫作當時的版本。

| 舊報告 | 當時研究內容 |
| --- | --- |
| [三年軌道衰減候選分析](orbit_analysis_report.md) | 舊三年候選衰減率與當時資料品質檢查 |
| [舊 10 分鐘分支結案紀錄](phase_1_final_report.md) | 已退出目前流程的 10 分鐘資料產品 |

[研究備忘與舊計畫](../docs/plans/)也保留原位；其中 [phase_1_execution_plan.md](../docs/plans/phase_1_execution_plan.md) 才是目前執行規格。其餘檔案供追溯研究決策，不直接當成目前資料規格。

## 舊程式恢復：另外重跑的檢查

這些報告檢查重建輸入能否支援舊程式，不取代原研究結果，也沒有宣稱所有數字完全相同。

| 報告 | 結果與差異 |
| --- | --- |
| [Phase 2 三年](../../phase2/reports/rebuilt_validation_2023_2026.md) | 主要平滑與峰值結果一致；部分衰減率有微差，部分平均密度因缺值處理而不同 |
| [Phase 6](../../phase6/reports/rebuilt_validation.md) | 分鐘配對完全一致；逐圈計分有極小數值差 |
| [Phase 7](../../phase7/reports/rebuilt_validation.md) | 可對照的數值一致，部分版本文字不同；未保存舊檔的範圍無法作歷史比較 |

## 程式與文件導覽

[Graphify 互動圖](../graphify-out/graph.html)用來找程式和文件關係；[圖報告](../graphify-out/GRAPH_REPORT.md)說明涵蓋範圍與限制。圖不讀取 SQLite 觀測值，不作為資料品質或物理正確性的證明。

回到 [Phase 1 統一入口](../README.md)。
