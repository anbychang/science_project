# 專案記憶

本頁保存跨任務決策。工作規則見 [AGENTS.md](../AGENTS.md)，正式檔名與程式入口見[本機檔案目錄](file_catalog.md)，最新查核見[工作狀態](work_state.md)。

## 專案範圍

- **Phase 0、1 收全部資料，Phase 2–6 只用三年。** Phase 0 的範圍從 2014-07-01 到 `project_range.py` 的 `LAST_DAY`（2026-12-27 設為 2026-09-30，DNSAPOD 的最後一天）；Phase 1 從 Phase 0 驅動庫的 metadata 讀範圍。Phase 2–6 讀 Phase 1 時先切出 2023-07-01 至 2026-07-01（含起日、排除終日）。2026-12-27 重建後，Phase 2–5 的數值和只有三年資料時相同；Phase 6 的 `B_eff` 因 Phase 1 開頭多出 3,600 分鐘配對密度而相對變 1.6e-6，Anby 於同日接受。有新資料時只改 `LAST_DAY`，再依序重跑。Anby 於 2026-12-27 決定。各階段的正式交付見[三年資料交接](../README.md#三年資料交接)。
- **Phase 7 是外部驗證。** 直接讀 Phase 1 的表，用三年以外的磁暴檢驗凍結的 Phase 4–6 參數與 Ridge。只用兩組：`2023h1` 是 [2023-01-01, 2023-07-01)，`2026` 是 2026-07-01 到 Phase 1 結束；兩組的計分場合起來算 `decay_diff`。2014-07 至 2023-06 的其他磁暴不計分。訓練仍只用三年。Anby 於 2026-12-27 決定。 [Phase 7](../phases/phase7/README.md)
- 十二年研究位於獨立的 `science_project_12y`。2014-07 到 2026-06 的原始檔與十秒平均軌道從十二年工作區複製（平均軌道只沿用時間與 POD 狀態完全相同的列）。三年工作區沒有 Phase 2R。三年工作使用原本 `science_project` 的 `master`。 [三年 repo](https://github.com/anbychang/science_project) · [十二年 repo](https://github.com/anbychang/science_project_12y)

## 有效決策

- **Phase 之間以 SQLite 表交接。** 每個 Phase 把自己負責的資料寫進 SQLite，下游只讀上游 SQLite，不讀上游的 `data/raw/` 或 import 上游的路徑、範圍與方法常數。下游在自己的程式宣告預期契約，再用上游 metadata 與分鐘時鐘核對。共用計算函式（例如 `calc_msis_density`）可以 import。欄位、時間鍵和缺值依各 Phase 契約。 [Phase 1 規格](../phases/phase1/sqlite_handoff.md) · [Phase 2 規格](../phases/phase2/sqlite_handoff.md)
- **三年正式交付各只有一套名稱。** 程式調整或重跑不增加檔名、表名的版本尾碼。方法及來源識別記在 SQLite metadata。
- **Phase 1 起以一分鐘為分析基準。** Phase 1 交付一份完整分鐘表，十秒 mean 只供重建。Phase 2 只讀該分鐘表並輸出場次和起訖。Phase 3 按窗口取 Phase 1 的分鐘資料，再按同一分鐘的代表位置與太陽資料計算平靜密度。 [三年資料交接](../README.md#三年資料交接)
- **共用一圈平均規則。** 窗口是截至該分鐘的一整圈，標在結束分鐘。Phase 4 保存磁暴窗口的一圈平均。Phase 5 直接讀這些分鐘評分，並沿用同一窗口建置三年練習資料。 [規則](../phases/phase4/sqlite_handoff.md#一圈平均固定規則) · [交接](../phases/phase5/sqlite_handoff.md#phase-4-交接)
- **正式鏈的響應時間固定為 4.75 小時，SME 參考值固定為 65 nT。** Anby 於 2026-12-25 決定。 [4.75 小時怎麼定的](../phases/phase4/execution_plan.md#響應時間-475-小時) · [65 nT 怎麼定的](../phases/phase3/execution_plan.md#65-nt)
- **下游使用正式 Phase 的交付。** Phase 6 使用 Phase 5 的逐場倍率與 Phase 4 的磁暴一圈資料。Phase 6 以每場總下降改善率作正式計分。 [Phase 6 交接](../phases/phase6/sqlite_handoff.md#phase-5-交接)
- **`R_near` 只留一個。** 刪除計畫原本的 1 天版 `R_near`（截止點前 1 天內的安靜倍率，只當對照）。`R_near2`（截止點前第一段安靜 3 圈）改名為 `R_near`，欄位隨之改成 `log_r_near`、`near_age_days`、`kalman_minus_near`。Anby 於 2026-12-27 決定。
- **整理與查核使用現有 SQLite，唯讀驗證。** 依當次授權另行重建資料庫。
- **Graphify 只作導覽。** 關係圖不能證明資料正確或物理校準；驗證仍以實際資料、契約與報告為依據。

## 暫緩工作

輸入已知磁暴起訖後串接計算的程式，以及後續小模型的訓練，留到規格確認後再處理。

## 查證提醒

舊報告中的「現行」「唯一交付」指寫作當時的版本。接續時須核對即時來源，不把歷史摘要當作現在的操作指引。
