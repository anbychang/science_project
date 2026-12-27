# Phase 3：建立磁暴前的平靜基準

狀態：[done]。

## 這個階段做什麼

要看磁暴讓大氣密度增加多少，先要有「平靜時」的密度可以比較。Phase 3 提供這個比較基準。它做兩件事：

1. **平靜密度**：用大氣模型 MSIS，算出磁暴期間每分鐘在地磁平靜條件下的密度。
2. **平靜期 R（`R_quiet`）**：找出每場磁暴之前的一段平靜期，算出觀測密度是平靜密度的幾倍。

Phase 4 用平靜密度作為基準，擬合密度對地磁活動的響應。

```text
Phase 1 分鐘表 + Phase 2 磁暴起訖
  -> 磁暴期間每分鐘的平靜模型密度      -> quiet_density
  -> 每場磁暴前最近的平靜期，及其 R 值 -> quiet_r
```

## 正式交付

[三年平靜基準 SQLite](data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite) 有三張表。時間為 UTC Unix 微秒。

| 表 | 鍵 | 列數 | 內容 |
| --- | --- | ---: | --- |
| `quiet_density` | `(storm_id, minute_time_us)` | 217,912 | `rho_msis_quiet_kg_m3`：磁暴窗口內每分鐘的平靜 MSIS 密度（kg/m^3） |
| `quiet_r` | `storm_id` | 25 | 平靜期起訖 `quiet_start_time_us`（含）、`quiet_end_time_us`（不含），兩種密度都有值的分鐘數 `quiet_minute_count`，平靜期 R `quiet_density_multiplier`（無單位） |
| `analysis_metadata` | `name` | 17 | 方法、全部參數、來源指紋 |

**平靜密度**：NRLMSIS 2.0，7 個 ap 值固定為 4。位置用 Phase 1 的分鐘代表位置，換成 WGS84 經度、緯度與高度；太陽資料用該分鐘的 F10.7 與 81 天平均 F10.7。每分鐘算一次。

**平靜期**：一段地磁活動很低、先前活動的影響也已消退的時間。規則如下：

- 平靜分鐘：該分鐘的 ap ≤ 4，且 τ = 0 至 10 小時的 41 條 SME 響應全部在 ±25 nT 內。
- 平靜期：平靜分鐘連續 90 分鐘以上。
- 每場磁暴取第一個 SYM-H < −100 nT 低點之前、最接近的一段。

τ 與 SME 響應的白話說明見[執行規格](docs/plans/phase_3_execution_plan.md#先懂這幾個詞)。

**平靜期 R**：平靜期內每分鐘 `ln(Phase 1 觀測密度 ÷ 平靜密度)` 的平均，再取指數，即 `R_quiet = exp(mean(ln(rho_l2 / rho_quiet)))`。這和 Phase 4 最小平方法的 `R_fit` 是同一種統計量（2026-12-26 由中位數改為此式）。Phase 3 在 Phase 4 之前，沒有 `G`，所以不扣 `G * H`；平靜期的 `|H|` 不超過 25 nT，這一項最多約 0.017。

現有 25 場的值為 0.623 至 1.267。

觀測密度不在本檔；需要時從 Phase 1 讀。資料來源及範例見[資料血緣](docs/lineage/quiet_baseline.md)。

## 使用前要知道

- **平靜密度是模型值。** 它只把 ap 固定為 4，不是「沒有這場磁暴時的真實密度」。
- **平靜期可能離磁暴很遠。** 有 10 場超過 14 天，最遠 74.9 天。幾場磁暴也可能共用同一段平靜期。
- **平靜期 R（`R_quiet`）不等於 Phase 4 擬合的 R（`R_fit`）。** 兩者的相關係數是 0.68。Phase 4 正式結果用 `R_fit`。本檔的欄名是 `quiet_density_multiplier`，Phase 4 是 `density_multiplier`。
- **全專案的 SME 參考值必須都是 65 nT。** Phase 4 建置時會核對。

以上各項的證據見 [Phase 3 審查](reports/phase3_audit.md)。

## 重跑

從專案根目錄執行。新檔驗證通過後，直接取代同名的舊檔；輸出不可指到 Phase 1 或 Phase 2 的輸入檔。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase3.code.prep_quiet_baseline
```

## 要看細節

| 想知道什麼 | 看哪份 |
| --- | --- |
| 每個欄位與變數的定義 | [SQLite 交接規格](docs/sqlite_handoff.md) |
| 平靜期的完整演算法、步驟與參數理由 | [執行規格](docs/plans/phase_3_execution_plan.md) |
| 已知限制，以及 65 nT 與 ap = 4 的出處 | [Phase 3 審查](reports/phase3_audit.md) |
| 輸入與輸出的實際資料範例 | [資料血緣](docs/lineage/quiet_baseline.md) |
| 程式與文件的關係 | [Graphify](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md) |
