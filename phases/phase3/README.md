# Phase 3 三年平靜基準

Phase 3 做兩件事：找出 25 場磁暴各自之前的平靜期並算出平靜期 R，以及算出磁暴期間每分鐘的平靜模型密度。R、平靜密度與 SME 響應的擬合由 Phase 4 使用。

[Graphify](graphify-out/graph.html) · [圖報告](graphify-out/GRAPH_REPORT.md)

平靜期的完整演算法、步驟與參數理由見 [執行規格](docs/plans/phase_3_execution_plan.md)，疑點審查見 [Phase 3 審查](reports/phase3_audit.md)。

## 現行交付

[三年平靜基準 SQLite](data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite) 有三張表。時間為 UTC Unix 微秒。

| 表 | 鍵 | 列數 | 內容 |
| --- | --- | ---: | --- |
| `quiet_density` | `(storm_id, minute_time_us)` | 217,912 | `rho_msis_quiet_kg_m3`：磁暴窗口內每分鐘的平靜 MSIS 密度（kg/m³） |
| `quiet_r` | `storm_id` | 25 | 平靜期起訖 `quiet_start_time_us`（含）、`quiet_end_time_us`（不含），兩種密度都有值的分鐘數 `quiet_minute_count`，平靜期 R `density_multiplier`（無單位） |
| `analysis_metadata` | `name` | 18 | 方法、全部參數、來源指紋 |

**平靜密度**：NRLMSIS 2.0，7 個 ap 值固定為 4。位置用 Phase 1 的分鐘代表位置，換成 WGS84 經度、緯度與高度；太陽資料用該分鐘的 F10.7 與 81 天平均 F10.7。每分鐘算一次。

**平靜期**：一分鐘的 ap ≤ 4、SME ≤ 100 nT，且 τ = 0 至 10 小時的 41 條 SME 響應全部在 ±25 nT 內，才算平靜。平靜分鐘連續 90 分鐘以上是一段平靜期。每場磁暴取第一個 SYM-H < −100 nT 低點之前、最接近的一段。

**平靜期 R**：平靜期內每分鐘「Phase 1 觀測密度 ÷ 平靜密度」的中位數。

觀測密度不在本檔；需要時從 Phase 1 讀。資料來源及範例見[資料血緣](docs/lineage/quiet_baseline.md)。

### 驗證

- 217,912 個磁暴分鐘都有平靜密度，與上一版逐分鐘相同（0 列不同）。
- 25 場都找到平靜期，R 為 0.646 至 1.315。與舊版 Phase 3（git `ae73517`）的 R 相差 1.5% 以內。差異來自觀測密度改用 Phase 1 的分鐘平均，以及平靜密度改用分鐘代表位置。
- 用新 Phase 3 重建 Phase 4，25 場結果與重建前完全相同。

從專案根目錄重跑。新檔驗證通過後，直接取代同名的舊檔；輸出不可指到 Phase 1 或 Phase 2 的輸入檔。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase3.code.prep_quiet_baseline
```
