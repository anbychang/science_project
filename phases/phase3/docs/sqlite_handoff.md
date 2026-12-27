# Phase 3 SQLite 交接規格

狀態：[done]。本頁定義平靜基準檔的每個欄位，以及 Phase 3 用到的符號。要寫程式讀這個檔時，看這頁。

## 檔案與鍵

正式交付為[平靜基準庫](../data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite)。

| 資料表 | 鍵 | 粒度 |
| --- | --- | --- |
| `quiet_density` | `(storm_id, minute_time_us)` | 每場的每個窗口分鐘一列，共 217,912 列 |
| `quiet_r` | `storm_id` | 每場一列，共 25 場 |
| `analysis_metadata` | `name` | 每項建庫資訊一列 |

時間都是 UTC Unix 微秒。

## 變數

名稱的組成方式見[命名規則](../../../docs/writing_style.md#變數怎麼命名怎麼定義)。`k` 是磁暴場次，`t` 是分鐘。

| 名稱 | 意思 | 怎麼得到 | 單位 | 存在哪裡 |
| --- | --- | --- | --- | --- |
| `rho_quiet[k,t]` | 平靜密度：同一位置、同一太陽活動，但地磁平靜時的模型密度 | NRLMSIS 2.0，7 個 ap 值都固定為 4 | kg/m^3 | `quiet_density.rho_msis_quiet_kg_m3` |
| `R_quiet[k]` | 平靜期 R：磁暴前的平靜期內，觀測密度是平靜密度的幾倍 | `exp(平靜期內每分鐘 ln(rho_l2 / rho_quiet) 的平均)` | 無 | `quiet_r.quiet_density_multiplier` |
| `tau` | 響應時間：先前的地磁活動影響多久才消退 | 逐一檢查 0 至 10 小時、每 0.25 小時的 41 個值 | 小時 | 不保存逐分鐘結果 |
| `ΔSME[t]` | SME 差值：這一分鐘的 SME 比平靜參考值高多少，不含先前活動的影響 | SME − 65 nT | nT | 不保存 |
| `H_tau[t]` | SME 響應：SME 做記憶時間 `tau` 的記憶平均後，比平靜參考值高多少 | SME 的記憶平均 − 65 nT | nT | 不保存 |

`rho_l2` 是 Phase 1 的觀測密度 `rho_l2_kg_m3`。

### 容易誤解的地方

- `rho_quiet` 是模型值，不是「沒有這場磁暴時的真實密度」。
- `R_quiet` 與 Phase 4 的 `R_fit` 是兩個不同的量，欄名也不同：Phase 3 是 `quiet_r.quiet_density_multiplier`，Phase 4 是 `storm_fit.density_multiplier`。`R_fit` 的定義見 [Phase 4 交接規格](../../phase4/docs/sqlite_handoff.md)。
- `tau` 在 Phase 3 只用來挑平靜期，不是擬合結果。
- `ΔSME` 只看當下，`H_tau` 算進先前的活動。只有 `tau` = 0 時兩者相同。公式與例子見[執行規格](plans/phase_3_execution_plan.md#sme-差值與-sme-響應)。

## quiet_density

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `storm_id` | TEXT | 磁暴場次，沿用 [Phase 2](../../phase2/docs/sqlite_handoff.md) |
| `minute_time_us` | INTEGER | 分鐘標籤，沿用 [Phase 1](../../phase1/docs/sqlite_handoff.md) |
| `rho_msis_quiet_kg_m3` | REAL | `rho_quiet`。輸入缺漏時可為 NULL；現有各列都有值 |

## quiet_r

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `storm_id` | TEXT | 磁暴場次 |
| `quiet_start_time_us` | INTEGER | 平靜期第一分鐘，包含 |
| `quiet_end_time_us` | INTEGER | 平靜期結束邊界，不包含 |
| `quiet_minute_count` | INTEGER | 平靜期內，觀測密度和平靜密度都有值的分鐘數 |
| `quiet_density_multiplier` | REAL | `R_quiet`。一定有值；`quiet_minute_count` 少於平靜期長度的 80% 時，建置停止。範圍 0.623 至 1.267 |

`quiet_minute_count` 可能小於平靜期長度，因為有些分鐘沒有觀測。

## analysis_metadata

`name`、`value` 兩欄，共 17 列。`value` 都是文字，數值使用前要轉型。

| `name` | 定義 | 值 |
| --- | --- | --- |
| `method_version` | 方法名稱；下游用它核對輸入 | `phase3_quiet_baseline_3y` |
| `msis_version`, `pymsis_version` | MSIS 模型版本、Python 套件版本 | 2.0、0.12.0 |
| `quiet_ap` | 平靜密度的 ap，也是平靜分鐘的 ap 上限 | 4.0 |
| `quiet_position` | 平靜密度用的位置 | Phase 1 分鐘代表位置，換成 WGS84 |
| `quiet_solar` | 平靜密度用的太陽資料 | Phase 1 的 `f107_sfu`、`f107a_sfu` |
| `quiet_period_ap_column` | 選平靜期用的 ap 欄 | Phase 1 的 `ap_now` |
| `sme_reference_nt` | SME 平靜參考值，nT | 65.0 |
| `quiet_period_near_zero_nt` | `H_tau` 絕對值的上限，nT | 25.0 |
| `quiet_period_tau_hours` | 逐一檢查的 `tau`，小時 | 0 至 10，每 0.25 |
| `sme_warmup_minutes` | 每段 SME 開頭不使用的分鐘數 | 4320 |
| `quiet_period_min_minutes` | 平靜期最短長度，分鐘 | 90 |
| `quiet_period_min_observed_fraction` | 平靜期內有效分鐘的最低比例 | 0.8 |
| `quiet_period_anchor` | 平靜期必須在哪個時刻前結束 | 該場第一個 SYM-H < −100 nT 的低點 |
| `sme_search_stop_time_us` | 從這個 UTC 時刻起，SME 當作缺值 | 1777507200000000（2026-04-30 00:00） |
| `phase1_sha256`, `phase2_sha256` | 兩個輸入檔的指紋 | 見檔案 |

平靜期的選法與參數理由見[執行規格](plans/phase_3_execution_plan.md)，實際範例見[資料血緣](lineage/quiet_baseline.md)。
