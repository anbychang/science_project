# 三年 Phase 0–3 整理與複查紀錄

日期：2026-12-24 至 2026-12-25。狀態：[done]。

**一句話結論：Phase 0–3 的正式資料鏈前後一致，25 場磁暴的分鐘資料可以逐筆對回 Phase 1。**

本報告保存當時的整理內容與驗證數字，原本放在[工作狀態](../docs/work_state.md)。文中的「目前」「未處理」都指當時。現在的狀態看工作狀態，未解決的問題看 [ISSUE](../docs/issues.md)。

> 2026-12-28 補充：Phase 0／1 的資料庫後來改收 2014-07-01 起的資料，檔名的 `_2023_2026` 改成 `_2014_2026`。例如文中的 `swarm_a_drivers_2023_2026.sqlite` 現在是 `swarm_a_drivers_2014_2026.sqlite`。現行檔名見 [Phase 0 首頁](../phases/phase0/README.md#正式交付)。

## SQLite 交接整理（2026-12-24）

- Phase 0 新增 `swarm_a_drivers_2023_2026.sqlite`，內有 `supermag_sme`、`gfz_ap`、`solar_daily`。原始四表庫未改。 [Phase 0 契約](../phases/phase0/README.md#正式交付)
- Phase 1 的 `prep_analysis_minutes` 改讀驅動庫，不再讀 `phases/phase0/data/raw/`。Phase 2–4 不再 import 上游的路徑、範圍與方法常數，改在本 Phase 宣告預期值，再用上游 SQLite 核對。
- 驗證：全專案測試 248 項通過（精簡後）。驅動庫與原檔給出的 MSIS 驅動在 17,536 個時點完全相同，GFZ ap 格與 1,096 天太陽資料相同。驅動庫 SME 與正式 Phase 1 表 1,578,240 分鐘無差異。
- 不重建：Anby 於 2026-12-24 決定不重建正式 Phase 1–4 庫。輸入已證明相同，現有庫仍是正式交付。正式 Phase 1 庫的 metadata 仍記錄建庫當時的三個檔案指紋（SME manifest、GFZ ap、`SW-All.csv`），不記驅動庫指紋。
- 已移除 `prep_orbit_weather_minutes` 的舊發布入口（`publish_features` 與 `main`），它會覆寫十秒 mean 庫。mean 改由 `prep_orbit_mean_10s --output NEW_MEAN.sqlite` 重建，輸出檔已存在時拒絕執行。
- Phase 0–1 疑點審查（2026-12-24）：Anby 決定資料與程式都不改，只記錄。資料疑點（AE 為即時速報值、SME 有 214 分鐘為 0、一段 L2／MSIS 比值異常、DNSAPOD 缺口）都不在 25 場磁暴窗口內。各項處理方式見 [ISSUE](../docs/issues.md)；時間窗與邊界缺口寫進 [Phase 1 交接規格](../phases/phase1/sqlite_handoff.md#各欄的時間窗)。
- Phase 1 程式整理（2026-12-24）：分鐘中間表不再計算最後會丟掉的 5 個舊密度欄；移除十秒 mean 的舊快取分支；兩個 mean 與分鐘建庫函式都拒絕覆寫既有檔；mean 建庫回報 Orekit 失敗筆數；兩個發布流程共用 `publish`。程式少 94 行，測試 237 項通過。用新程式重建 4 天（2023-07-01、2024-05-10、2025-01-01、2026-06-30），46 欄都與正式分鐘表相同。正式庫未改。
- Phase 0 依清單建庫（2026-12-24）：原始四表庫的 POD、DNSAPOD、SYM-H、AE 改成只讀清單列出的檔案，讀前核對 SHA-256。POD 與地磁清單依本機檔案補做。用新程式完整重建原始四表庫，4 張表與正式庫逐筆相同（軌道 9,469,438、密度 3,151,490、地磁 1,578,240、天氣 8,768 列）。正式庫未改。
- Phase 1 第二輪整理（2026-12-24）：範圍文字與天數由起訖推算；中間表改名 `orbit_weather_minutes`；mean 與分鐘建庫改用唯一暫存檔名；密度樣本加查經度；Orekit 物件改用具名欄位；環境庫可指定時間範圍。新增真實資料回歸測試：重建 4 天並重算 MSIS，51 欄與正式分鐘表相同（每天第一分鐘的配對密度不比對）。
- Phase 1 差距報告（2026-12-24）：依 Anby 的理想標準逐欄量測正式分鐘表，見[報告](../phases/phase1/report.md)。9 個主要欄位全部有值的分鐘占 94.6%。新發現：SME 的 79,045 個缺值是同一段（2026-05-07 02:35 至三年結束），之前 2026-04-30 起測站逐漸減少；214 個 0 都是只有 1 個測站的分鐘。不影響 25 場磁暴。
- Phase 0–1 完整審查（2026-12-24）：見[審查報告](phase0_1_audit.md)。Ap 7 欄改為 MSIS 輸入（2026-12-25 撤回，改成只留 `ap_now`）、補 GFZ ap 前 3 天、SME 加測站數；資料只留一版，重建同名覆蓋。2026-12-25：SME 不重新下載；驅動庫已重建；Anby 決定不重建分鐘表，正式表維持 2026-12-22 的內容，程式修正只在以後重建時生效。新增 `minute_limits.check_minute_use`：下游讀到 Ap 7 欄、`ae_nt`、2026-04-30 以後的 `sme_nt` 或 `mean_*` 時報錯；Phase 2–4 已呼叫。
- Phase 2（2026-12-25）：[疑點審查](../phases/phase2/report.md)完成。建庫改為同名覆蓋。曾試加第二種起訖 `storm_window_onset`，Anby 同日決定不採用並刪除；重建後的窗口庫與原檔位元組相同。
- 未處理：POD 與 Kyoto 地磁的下載程式不產生清單（`[later]`）。

## 三年 Phase 0–3 唯讀複查

- Phase 0 的 9,469,438 筆軌道時間與 Phase 1 的十秒 mean 完全相同。Phase 1 正式庫涵蓋 1,578,240 個連續 UTC 分鐘。
- Phase 2 的 25 場起訖與 Phase 1 的分鐘格點對齊。Phase 3 的 217,912 筆場次分鐘全數落在各自窗口內，觀測密度、完整模型密度及配對數與 Phase 1 相同。
- Phase 0–3 的五份 SQLite 和 SME 清單在改名整理前後的檔案指紋一致。上次全專案測試 245 項通過。
- Phase 1 庫保存的 SME 清單指紋來自早期較長區間的清單。本機三年清單的 1,096 個日檔均已逐一核對，1,578,240 筆分鐘時間與 SME 值均與正式庫相同。

## 三年 Phase 0–3 目錄整理

- Phase 2R 資料夾已從本機三年工作區刪除。Phase 0–3 的現行程式與清單名稱見[本機檔案目錄](../docs/file_catalog.md#phase-06-正式程式)。程式關係見 [Graphify 入口](../README.md#關係圖入口)。
- [Phase 3 Trial](../phases/phase3-trial/README.md) 集中保存 Trial 1、2、3、5。原本未編號的試驗是 Trial 1。
- 舊研究的程式、圖與文件可從 Git 歷史查閱。曾使用舊 SQLite 的 Trial 需取得當時的資料。

## 全專案三年範圍複查

- Phase 7 的外部事件與 Phase 6 的 2022 背景斜率只依賴十二年來源。這兩組的程式、測試和文件已從目前工作區移除。
- 唯讀掃描 73 份專案 SQLite 的來源紀錄，未找到十二年專用庫。Phase 4 的分鐘擬合與 Phase 6 的保存逐圈分數，都與 Phase 2 使用相同的 25 場磁暴。Phase 4 的共同響應時間固定為 4.75 小時；當時 Phase 3 不計算 SME 響應；後來的 Phase 3 用 SME 響應選平靜期，但不輸出。見 [Phase 4 首頁](../phases/phase4/README.md)。
- 三年 Phase 6 已改用 Phase 0 的共用 DNSAPOD 檔案指紋函式，並在自己的目錄保留三年研究所需的斜率計算。
- Phase 5 V2 在自己的目錄保留原三年平靜時段的讀取和選段函式。舊研究讀取原檢查點，已保存的研究結果和模型參數未改。
