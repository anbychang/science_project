# Phase 3 三年磁暴密度響應

Phase 3 使用 Phase 2 的 25 場磁暴，逐分鐘比較觀測密度、完整模型密度及平靜模型密度。

[Graphify](graphify-out/graph.html) · [圖報告](graphify-out/GRAPH_REPORT.md)

探索研究集中在 [Phase 3 Trial](../phase3-trial/README.md)。步驟與參數理由見 [執行規格](docs/plans/phase_3_execution_plan.md)，疑點審查見 [Phase 3 審查](reports/phase3_audit.md)。

## 現行交付

[三年分鐘 SQLite](data/sqlite/swarm_a_phase3_minute_density_2023_2026.sqlite) 提供一張正式表 `phase3_minute_density`。主鍵為 `(storm_id, minute_time_us)`。時間為 UTC Unix 微秒。

| 欄位 | 意義 |
| --- | --- |
| `storm_id`、`minute_time_us` | Phase 2 的場次與 Phase 1 的分鐘標籤 |
| `sme_response_nt` | 用 Phase 1 完整 SME 時序算出的一分鐘地磁響應，單位 nT |
| `rho_l2_kg_m3` | Phase 1 的配對觀測密度 |
| `rho_msis_kg_m3` | Phase 1 的完整模型密度 |
| `rho_msis_quiet_kg_m3` | 用 Phase 1 的分鐘代表位置、太陽資料與固定平靜 ap 計算的模型密度 |
| `paired_sample_count` | Phase 1 觀測密度與完整模型密度的配對數 |

事件窗口內的分鐘全數保留。觀測與完整模型密度來自 Phase 1，無配對時留空。平靜密度另按分鐘位置及太陽資料計算，所需輸入缺漏時留空。地磁響應使用 4.65 小時的時間常數並扣除 65 nT。每段連續有效 SME 的前 3 天及 SME 缺值處留空。方法與來源指紋記在 `phase3_metadata`。

正式流程只讀 Phase 1 一分鐘 SQLite 與 Phase 2 的窗口 SQLite。平靜密度採用 Phase 1 的分鐘標籤和代表位置，將位置換成 WGS84 經度、緯度與高度，使用該列太陽資料，並將模型的 7 個 ap 值固定為 4。每分鐘計算一次。資料來源及範例見[資料血緣](docs/lineage/storm_minute_density.md)。

按 Phase 2 的起訖取資料。起始分鐘包含在內，結束分鐘排除。窗口重疊時，同一分鐘分別保留在各自的場次。

### 驗證

- 用 Phase 1 分鐘表和 Phase 2 的 25 個窗口重建 217,912 個場次分鐘。逐列比對場次、時間、三種密度、配對數與地磁響應，數值一致。
- 217,912 列都有平靜密度，其中 299 列的觀測密度與完整模型密度仍為空值。
- 正式 SQLite 已記錄本次使用的 Phase 2 窗口庫指紋。

從專案根目錄重跑。新檔驗證通過後，直接取代同名的舊檔；輸出不可指到 Phase 1 或 Phase 2 的輸入檔。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase3.code.prep_storm_minute_density
```
