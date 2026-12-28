# 目前工作狀態

更新：2026-12-28。範圍與決策以[專案記憶](project_memory.md)為準，檔名與程式以[本機檔案目錄](file_catalog.md)為準。

## 現在的狀態

| 階段 | 狀態 |
| --- | --- |
| Phase 0 | 2026-12-27 建庫，範圍 [2014-07-01, 2026-10-01)。三年內每列都和舊三年庫相同，只多 2 筆 2026-06-30 23:59 的 POD。2026-04-30 起 SME 來自 CDPP。 [Phase 0 血緣](../phases/phase0/lineage.md#原始庫) |
| Phase 1 | 2026-12-27 重建：6,444,000 分鐘、46 欄。三年內和舊表只差 ap 欄、測站數欄、開頭 3,600 分鐘的配對密度，以及 2026-04-30 起改用 CDPP 的 SME。 [重建核對](../phases/phase1/report.md#2026-12-27-重建核對) |
| Phase 2 | 25 場磁暴窗口。沿用現行起訖，不採用第二種起訖 |
| Phase 3 | 輸出平靜期、平靜期 R 與平靜密度。SME 參考值維持 65 nT |
| Phase 4 | 2026-12-26 改用「這一分鐘以前一整圈」的平均重建。25 場共用響應時間 4.75 小時，整體誤差 0.113044。4 A、4 B 已跟著重建。2026-12-28 起，有效窗口只要求 `H`、觀測密度與平靜密度三個一圈平均；完整 MSIS 平均缺值時存 NULL，重跑結果不變。 [有效條件](../phases/phase4/sqlite_handoff.md#一圈平均固定規則) |
| Phase 5 | 已交付 2,640 個練習樣本與 25 場倍率估計。2026-12-28 起 Ridge 估計統一叫 `R_est`，欄位 `log_r_est`、`rmse_est`（原 `log_r_ridge`、`rmse_ridge`），數值不變。Phase 4 到 Phase 5 的輸入與查法見[交接規格](../phases/phase5/sqlite_handoff.md#phase-4-交接) |
| Phase 6 | 已使用 Phase 5 正式倍率。25 場總下降改善率為 41.64%，屬回溯比較。舊版程式、測試與計畫文件已於 2026-12-28 刪除。 [Phase 6 結果](../phases/phase6/README.md#使用前要知道) |
| Phase 7 | 2026-12-27 改讀 Phase 1，只用 2023 年上半年 4 場與 2026 年 1 場（Anby 決定）。總下降改善率 61.00%，95% 區間 34.00% 至 76.01%，Ridge 5/5 場較接近 POD。只有 5 場，屬回溯比較。較早的 24 場結果只留作紀錄。 [Phase 7 結果](../phases/phase7/README.md#使用前要知道) |

Phase 0–3 的正式鏈已完成唯讀查核，見[整理與複查紀錄](../reports/three_year_chain_check.md)。

## 接續工作前要知道

- **重建有順序。** Phase 0 改範圍後，依序重建 Phase 1 到 7。
- **下游先檢查欄位。** 讀分鐘表前呼叫 `minute_limits.check_minute_use`；Phase 2、3、4、6 已使用。
- **Phase 4 重建後，依序重建 Phase 5 的一圈倍率庫與倍率估計庫。** 命令見 [Phase 5](../phases/phase5/README.md#重跑)。

## 一條龍重建：已完成

2026-12-27 至 12-28 完成。Phase 0、1 收進 2014-07-01 至 2026-09-30 的資料，Phase 2–6 只取 2023-07-01 至 2026-07-01，Phase 7 改讀 Phase 1。有新資料時，只改 [`project_range.py`](../phases/phase0/code/data/project_range.py) 的 `LAST_DAY`，再依序重跑 Phase 0 到 7。

- 範圍與決策見[專案記憶](project_memory.md#專案範圍)。
- 三年內和舊表的差異見 [Phase 1 重建核對](../phases/phase1/report.md#2026-12-27-重建核對)與 [Phase 6 報告](../phases/phase6/report.md)。
- 舊的 `_2023_2026` Phase 0、1 庫，以及 Phase 7 的原始檔與分鐘庫，已經 Anby 同意刪除。

## 未處理

未解決的問題與解除條件都在 [ISSUE](issues.md)。
