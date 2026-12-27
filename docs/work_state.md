# 目前工作狀態

更新：2026-12-26。範圍與決策以[專案記憶](project_memory.md)為準，檔名與程式以[本機檔案目錄](../CATALOG.md)為準。

## 現在的狀態

| 階段 | 狀態 |
| --- | --- |
| Phase 0 | 原始庫沒有改過。驅動庫於 2026-12-25 重建，多了 SME 測站數與範圍前 3 天的 ap |
| Phase 1 | 正式分鐘表維持 2026-12-22 的內容，51 欄。Anby 決定不重建 |
| Phase 2 | 25 場磁暴窗口。沿用現行起訖，不採用第二種起訖 |
| Phase 3 | 輸出平靜期、平靜期 R 與平靜密度。SME 參考值維持 65 nT |
| Phase 4 | 2026-12-26 改用「這一分鐘以前一整圈」的平均重建。25 場共用響應時間 4.75 小時，整體誤差 0.113044。4 A、4 B 已跟著重建 |

Phase 0–3 的正式鏈已完成唯讀查核，見[整理與複查紀錄](../reports/three_year_chain_check.md)。

## 接續工作前要知道

- **Phase 1 的程式比正式表新。** 現行程式輸出 46 欄：ap 只留 `ap_now`，另加 SME 測站數。正式表仍是 51 欄，重建後才會改變。
- **不要執行 Phase 1 的真實資料回歸測試。** 重建分鐘表之前，它一定失敗。
- **重建有順序。** Phase 1 重建後，要依序重建 Phase 2、3、4。`ap_now` 的意義不變，Phase 3 不用改程式。
- **下游先檢查欄位。** 讀分鐘表前呼叫 `minute_limits.check_minute_use`；Phase 2–4 已使用。
- **Phase 5、Phase 6 還沒跟著新的 Phase 4 重建。** 保存的結果來自舊的 4 A、4 B，部分程式的表名與欄名也已過時。見 [Phase 4 審查](../phases/phase4/reports/phase4_audit.md#下游與保存研究)。

- **Phase 5 主線已換成原 Trial 27**（Anby 2026-12-27 決定）：用三年的平常日子造練習題學 R，見 [Phase 5](../phases/phase5/README.md)。舊的 Phase 5 改為 Trial 28，Phase 5 V2 改為 Trial 29，都在 `phases/phase5-trial/`。舊版暫時保留的例外（2026-12-26）仍有效。
- **Phase 6 還讀 Trial 28、29 的舊輸出**，尚未改接新的 Phase 5。

## 未處理

未解決的問題與解除條件都在 [ISSUE](../ISSUE.md)。
