# 專案記憶

只保留仍有效的跨任務決策、理由與依據。文件分工見 [README](../README.md#文件分工)；規則見 [AGENTS.md](../AGENTS.md)，目前任務見[工作狀態](work_state.md)。

## 有效決策

- **Phase 之間以 SQLite 表交接，不另建讀取 API。** 交接規格直接交代檔案、表、時間鍵、單位與缺值，避免增加一層介面。這不代表新舊研究方法自動相容。依據：[Phase 1 規格](../phases/phase1/docs/sqlite_handoff.md)、[Phase 2 規格](../phases/phase2/docs/sqlite_handoff.md)。
- **三年正式交付各只有一套名稱。** 程式調整或重跑不增加檔名、表名的版本尾碼。方法及來源識別記在 SQLite metadata。
- **三年 Phase 1 的正式交付只有一份一分鐘 SQLite。** 十秒 mean 是重建用途的內部輸入。Phase 2 由正式分鐘表決定磁暴窗口，只交付場次及起訖。欄位與缺值依 [Phase 1 規格](../phases/phase1/docs/sqlite_handoff.md)，驗證見[合併報告](../phases/phase1/reports/unified_minutes.md)。
- **三年 Phase 3 只用分鐘資料。** 平靜密度按 Phase 1 的分鐘代表位置及太陽資料計算，事件窗口取自 Phase 2，窗口內的密度與 SME 從 Phase 1 取用。依據：[Phase 3 規格](../phases/phase3/README.md)。
- **十二年遷移另案處理，舊研究與 Trial 不自動換源。** 三年新版交付不代表歷史方法已在新來源重現；保留各研究實際來源，才能解釋版本差異。現況見 [Phase 2](../phases/phase2/README.md)、[Phase 2R](../../science_project_3y_12y/phases/phase2r/README.md)及 [Trial 索引](trial_index.md)。
- **Graphify 只作導覽。** 關係圖不能證明資料正確或物理校準；驗證仍以實際資料、契約與報告為依據。

## 查證提醒

舊報告中的「現行」「唯一交付」指寫作當時的版本。接續時須核對即時來源，不把歷史摘要當作現在的操作指引。
