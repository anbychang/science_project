# Phase 3 SQLite 交接規格

狀態：[done]。本頁定義平靜基準檔的每個欄位，以及 Phase 3 用到的符號。要寫程式讀這個檔時，看這頁。

檔案為 `phases/phase3/data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite`。時間都是 UTC Unix 微秒。

## 變數

名稱的組成方式見[命名規則](../../../docs/writing_style.md#變數怎麼命名怎麼定義)。`k` 是磁暴場次，`t` 是分鐘。

| 名稱 | 意思 | 怎麼得到 | 單位 | 存在哪裡 |
| --- | --- | --- | --- | --- |
| `rho_quiet[k,t]` | 平靜密度：同一位置、同一太陽活動，但地磁平靜時的模型密度 | NRLMSIS 2.0，7 個 ap 值都固定為 4 | kg/m^3 | `quiet_density.rho_msis_quiet_kg_m3` |
| `R_quiet[k]` | 平靜期 R：磁暴前的平靜期內，觀測密度是平靜密度的幾倍 | 平靜期內每分鐘 `rho_l2 / rho_quiet` 的中位數 | 無 | `quiet_r.quiet_density_multiplier` |
| `tau` | 響應時間：先前的地磁活動影響多久才消退 | 逐一檢查 0 至 10 小時、每 0.25 小時的 41 個值 | 小時 | 不保存逐分鐘結果 |
| `H_tau[t]` | SME 響應：SME 做記憶時間 `tau` 的記憶平均後，比平靜參考值高多少 | SME 的記憶平均 − 65 nT | nT | 不保存 |

`rho_l2` 是 Phase 1 的觀測密度 `rho_l2_kg_m3`。

### 容易誤解的地方

- `rho_quiet` 是模型值，不是「沒有這場磁暴時的真實密度」。
- `R_quiet` 與 Phase 4 的 `R_fit` 是兩個不同的量，欄名也不同：Phase 3 是 `quiet_r.quiet_density_multiplier`，Phase 4 是 `storm_fit.density_multiplier`。`R_fit` 的定義見 [Phase 4 交接規格](../../phase4/docs/sqlite_handoff.md)。
- `tau` 在 Phase 3 只用來挑平靜期，不是擬合結果。

## quiet_density

磁暴窗口內每分鐘一列，共 217,912 列。鍵是 `(storm_id, minute_time_us)`。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `storm_id` | TEXT | 磁暴場次，沿用 [Phase 2](../../phase2/docs/sqlite_handoff.md) |
| `minute_time_us` | INTEGER | 分鐘標籤，沿用 [Phase 1](../../phase1/docs/sqlite_handoff.md) |
| `rho_msis_quiet_kg_m3` | REAL | `rho_quiet`。輸入缺漏時可為 NULL；現有各列都有值 |

## quiet_r

一場一列，共 25 列。鍵是 `storm_id`。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `storm_id` | TEXT | 磁暴場次 |
| `quiet_start_time_us` | INTEGER | 平靜期第一分鐘，包含 |
| `quiet_end_time_us` | INTEGER | 平靜期結束邊界，不包含 |
| `quiet_minute_count` | INTEGER | 平靜期內，觀測密度和平靜密度都有值的分鐘數 |
| `quiet_density_multiplier` | REAL | `R_quiet`。現有範圍 0.646 至 1.315 |

`quiet_minute_count` 可能小於平靜期長度，因為有些分鐘沒有觀測。

## analysis_metadata

`name`、`value` 兩欄，共 17 列，記錄方法、全部參數與來源指紋。`value` 都是文字，使用前要轉成數值。

平靜期的選法與參數理由見[執行規格](plans/phase_3_execution_plan.md)，實際範例見[資料血緣](lineage/quiet_baseline.md)。
