# Phase 1 分鐘表合併驗證

狀態：[done]。三年正式交付是一張一分鐘表。

## 改了什麼

- 合併原軌道／天氣分鐘與 SME／配對密度，正式庫為 `swarm_a_analysis_minutes_2023_2026.sqlite`；1,578,240 列、51 欄，另有整庫 metadata。
- `rho_l2_kg_m3` 只保留成功配對的觀測分鐘平均；`rho_msis_kg_m3` 是模型比較值，意義不同，另留一欄。
- 不再輸出單筆觀測密度、`rho_l2_orbitmean_kg_m3`，以及舊密度樣本的 `latitude_deg`、`longitude_deg`、`altitude_m`；原 POD 位置／速度與 mean 數值保留。
- 缺配對留 NULL，不以單筆補值。原有 6,061 個缺配對分鐘保留；十秒 mean 仍作精確 epoch 輔助，不是另一張分鐘表。
- 正常建置只在私有暫存位置準備環境資料，最後只發布合併分鐘庫；本次明確使用既有配對快取，沒有重算模型。

## 驗證

正式分鐘表有 1,578,240 列與 51 欄。合併後確認 UTC 分鐘連續，保留的來源欄位一致，缺值維持 NULL。原始資料與十秒 mean 用於重建；Phase 2 只讀正式分鐘庫。

`feature_metadata` 的 `sme_manifest_sha256` 來自早期較長區間的清單，與現存三年清單的指紋不同。1,096 個日檔與 1,578,240 筆 SME 已逐一核對相同，見[工作狀態](../../../docs/work_state.md#三年-phase-03-唯讀複查)。

完整驗證見 [Phase 1 首頁](../README.md#重建驗證)與 [工作狀態](../../../docs/work_state.md#三年-phase-03-唯讀複查)。
