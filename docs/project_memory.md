# 專案記憶

本頁保存跨任務決策。工作規則見 [AGENTS.md](../AGENTS.md)，正式檔名與程式入口見[本機檔案目錄](file_catalog.md)，最新查核見[工作狀態](work_state.md)。

## 專案範圍

- **`science_project` 只做三年。** UTC 範圍從 2023-07-01 到 2026-07-01，含起日、排除終日。正式資料鏈涵蓋 Phase 0–5。重建所需的跨期原始檔和共用太陽資料仍須保留。各階段的正式交付見[三年資料交接](../README.md#三年資料交接)。
- 十二年研究位於獨立的 `science_project_12y`。三年工作區沒有 Phase 2R。三年工作使用原本 `science_project` 的 `master`。 [三年 repo](https://github.com/anbychang/science_project) · [十二年 repo](https://github.com/anbychang/science_project_12y)

## 有效決策

- **Phase 之間以 SQLite 表交接。** 每個 Phase 把自己負責的資料寫進 SQLite，下游只讀上游 SQLite，不讀上游的 `data/raw/` 或 import 上游的路徑、範圍與方法常數。下游在自己的程式宣告預期契約，再用上游 metadata 與分鐘時鐘核對。共用計算函式（例如 `calc_msis_density`）可以 import。欄位、時間鍵和缺值依各 Phase 契約。 [Phase 1 規格](../phases/phase1/docs/sqlite_handoff.md) · [Phase 2 規格](../phases/phase2/docs/sqlite_handoff.md)
- **三年正式交付各只有一套名稱。** 程式調整或重跑不增加檔名、表名的版本尾碼。方法及來源識別記在 SQLite metadata。
- **Phase 1 起以一分鐘為分析基準。** Phase 1 交付一份完整分鐘表，十秒 mean 只供重建。Phase 2 只讀該分鐘表並輸出場次和起訖。Phase 3 按窗口取 Phase 1 的分鐘資料，再按同一分鐘的代表位置與太陽資料計算平靜密度。 [三年資料交接](../README.md#三年資料交接)
- **共用一圈平均規則。** 窗口是截至該分鐘的一整圈，標在結束分鐘。Phase 4 保存磁暴窗口的一圈平均。Phase 5 直接讀這些分鐘評分，並沿用同一窗口建置三年練習資料。 [規則](../phases/phase4/docs/sqlite_handoff.md#一圈平均固定規則) · [交接](../phases/phase5/docs/sqlite_handoff.md#phase-4-交接)
- **正式鏈的響應時間固定為 4.75 小時，SME 參考值固定為 65 nT。** Anby 於 2026-12-25 決定。 [4.75 小時怎麼定的](../phases/phase4/docs/plans/phase_4_execution_plan.md#響應時間-475-小時) · [65 nT 怎麼定的](../phases/phase3/docs/plans/phase_3_execution_plan.md#65-nt)
- **下游只接主線，不接 Trial。** Trial 只是嘗試；沒有成功就留在原處，不再維持它和下一個 Phase 的連結。成功的方法要先改成主線，下游才讀它。Phase 6 要全部改接新的 Phase 5。Anby 於 2026-12-27 決定。 [Phase 5](../phases/phase5/README.md)
- **整理與查核使用現有 SQLite，唯讀驗證。** 依當次授權另行重建資料庫。
- **Graphify 只作導覽。** 關係圖不能證明資料正確或物理校準；驗證仍以實際資料、契約與報告為依據。

## 暫緩工作

輸入已知磁暴起訖後串接計算的程式，以及後續小模型的訓練，留到規格確認後再處理。

## 查證提醒

舊報告中的「現行」「唯一交付」指寫作當時的版本。接續時須核對即時來源，不把歷史摘要當作現在的操作指引。
