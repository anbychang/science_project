# 目前工作狀態

更新：2026-12-27。範圍與決策以[專案記憶](project_memory.md)為準，檔名與程式以[本機檔案目錄](file_catalog.md)為準。

## 現在的狀態

| 階段 | 狀態 |
| --- | --- |
| Phase 0 | 原始庫沒有改過。驅動庫於 2026-12-25 重建，多了 SME 測站數與範圍前 3 天的 ap |
| Phase 1 | 正式分鐘表維持 2026-12-22 的內容，51 欄。Anby 決定不重建 |
| Phase 2 | 25 場磁暴窗口。沿用現行起訖，不採用第二種起訖 |
| Phase 3 | 輸出平靜期、平靜期 R 與平靜密度。SME 參考值維持 65 nT |
| Phase 4 | 2026-12-26 改用「這一分鐘以前一整圈」的平均重建。25 場共用響應時間 4.75 小時，整體誤差 0.113044。4 A、4 B 已跟著重建 |
| Phase 5 | 已交付 2,640 個練習樣本與 25 場倍率估計。Phase 4 到 Phase 5 的輸入與查法見[交接規格](../phases/phase5/sqlite_handoff.md#phase-4-交接) |
| Phase 6 | 已使用 Phase 5 正式倍率。25 場總下降改善率為 41.64%，屬回溯比較。 [Phase 6 結果](../phases/phase6/README.md#使用前要知道) |

Phase 0–3 的正式鏈已完成唯讀查核，見[整理與複查紀錄](../reports/three_year_chain_check.md)。

## 接續工作前要知道

- **Phase 1 的程式比正式表新。** 現行程式輸出 46 欄：ap 只留 `ap_now`，另加 SME 測站數。正式表仍是 51 欄，重建後才會改變。
- **不要執行 Phase 1 的真實資料回歸測試。** 重建分鐘表之前，它一定失敗。
- **重建有順序。** Phase 1 重建後，要依序重建 Phase 2、3、4。`ap_now` 的意義不變，Phase 3 不用改程式。
- **下游先檢查欄位。** 讀分鐘表前呼叫 `minute_limits.check_minute_use`；Phase 2–4 已使用。
- **Phase 4 重建後，依序重建 Phase 5 的一圈倍率庫與倍率估計庫。** 命令見 [Phase 5](../phases/phase5/README.md#重跑)。

## 未處理

未解決的問題與解除條件都在 [ISSUE](issues.md)。
