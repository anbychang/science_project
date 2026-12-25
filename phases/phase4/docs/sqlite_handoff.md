# Phase 4 SQLite 交接規格

狀態：[done]。本頁定義擬合結果檔的每個欄位，以及 Phase 4 公式的每個變數。要讀這個檔或重算密度時，看這頁。

檔案為 `phases/phase4/data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite`。

## 公式

擬合密度等於平靜密度，乘上該場的倍率，再乘上地磁活動造成的增加：

```text
rho_fit[k,t] = rho_quiet[k,t] * R_fit[k] * exp(G_fit * H_shared[t])
```

`k` 是磁暴場次，`t` 是分鐘。`exp` 是自然指數。

## 變數

名稱的組成方式見[命名規則](../../../docs/writing_style.md#變數怎麼命名怎麼定義)。

| 名稱 | 意思 | 怎麼得到 | 單位 | 存在哪裡 |
| --- | --- | --- | --- | --- |
| `rho_fit[k,t]` | 擬合密度：模型算出的磁暴期間密度 | 上面的公式 | kg/m^3 | 不保存，需要時重算 |
| `rho_quiet[k,t]` | 平靜密度：地磁平靜時的模型密度 | Phase 3 用 MSIS 算出 | kg/m^3 | Phase 3 `quiet_density.rho_msis_quiet_kg_m3` |
| `rho_l2[t]` | 觀測密度，也就是擬合的目標 | Phase 1 的衛星觀測分鐘平均 | kg/m^3 | Phase 1 `swarm_a_minute_features.rho_l2_kg_m3` |
| `R_fit[k]` | 該場的密度倍率。`H_shared = 0` 時，擬合密度是平靜密度的幾倍 | 擬合，每場一個，必須大於 0 | 無 | `storm_fit.density_multiplier` |
| `G_fit` | 增益：`H_shared` 每增加 1 nT，密度的自然對數增加多少 | 擬合，25 場共用一個，必須大於 0 | 1/nT | `analysis_metadata` 的 `gain_per_nt` |
| `tau_shared` | 響應時間：先前的地磁活動影響多久才消退 | 固定值 4.75，25 場共用，不在這裡擬合 | 小時 | `analysis_metadata` 的 `tau_hours` |
| `H_shared[t]` | SME 響應：把先前的地磁活動也算進去後，比 65 nT 高多少 | Phase 1 的 `sme_nt` 做記憶時間 `tau_shared` 的記憶平均，再扣 65 nT | nT | 不保存，需要時重算 |

### SME 響應怎麼算

每分鐘保留大部分舊值，再加入一點新的 SME：

```text
alpha        = exp(-1 / (60 * tau_shared))
F[0]         = SME[0]
F[t]         = alpha * F[t-1] + (1 - alpha) * SME[t]
H_shared[t]  = F[t] - 65
```

`F` 是 SME 的記憶平均，單位 nT。記憶平均是越久以前的 SME 算得越少的平均：每過一分鐘，舊的平均保留 `alpha`，再加進 `1 - alpha` 的新 SME。一筆 SME 過了 `tau_shared` 小時，份量只剩 37%。`alpha` 是每分鐘保留舊值的比例，無單位。SME 遇到缺值就重新開始，每段的前 3 天不使用。程式是 [calc_sme_filter_and_orbit_average.py](../../phase3/code/calc_sme_filter_and_orbit_average.py) 的 `sme_response`，Phase 3 選平靜期時用的也是它。

### 怎麼看數字

`G_fit` 是 0.000736704 /nT。`H_shared` 為 500 nT 時，`exp(0.000736704 * 500)` 約為 1.45，表示擬合密度比 `H_shared = 0` 時高約 45%。

### 容易誤解的地方

- `R_fit` 不是磁暴造成的增加倍數。磁暴的部分在 `exp(G_fit * H_shared)`。
- `R_fit` 也不是 Phase 3 的 `R_quiet`（欄名 `quiet_density_multiplier`）。`R_quiet` 只看磁暴前的平靜期；`R_fit` 用整個磁暴窗口擬合。
- `tau_shared` 是這批資料選出的設定值，不是量到的物理時間。
- `H_shared` 可以小於 0，表示地磁活動比 65 nT 更平靜。

## storm_fit

一場一列，共 25 列。鍵是 `storm_id`。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `storm_id` | TEXT | 磁暴場次，沿用 [Phase 2](../../phase2/docs/sqlite_handoff.md) |
| `density_multiplier` | REAL | `R_fit`。現有範圍 0.614 至 1.437 |
| `fit_minute_count` | INTEGER | 該場參與擬合的分鐘數 |
| `rmse_log_density` | REAL | 該場誤差，無單位，算法見下方 |

## 誤差怎麼算

```text
residual[k,t]      = ln(rho_l2[t] / rho_fit[k,t])
rmse_log_density   = sqrt(該場所有擬合分鐘 residual^2 的平均)
整體誤差           = sqrt(25 場 rmse_log_density^2 的平均)
```

`residual` 是殘差。大於 0 表示模型低估，小於 0 表示模型高估。整體誤差讓每場的權重相同，不受分鐘數影響。

## analysis_metadata

`name`、`value` 兩欄，共 9 列。`value` 都是文字，使用前要轉成數值。

| `name` | 定義 | 值 |
| --- | --- | --- |
| `method_version` | 方法名稱 | `phase4_storm_fit_3y` |
| `tau_hours` | `tau_shared`，小時 | 4.75 |
| `gain_per_nt` | `G_fit`，1/nT | 0.0007367044338404676 |
| `event_equal_rmse_log_density` | 整體誤差，無單位 | 0.18189516939643158 |
| `sme_reference_nt` | SME 平靜參考值，nT | 65.0 |
| `sme_warmup_minutes` | 每段 SME 開頭不使用的分鐘數 | 4320 |
| `fit_minutes` | 25 場參與擬合的總分鐘數 | 217613 |
| `phase1_sha256`, `phase3_sha256` | 兩個輸入檔的指紋 | 見檔案 |

參數的選擇理由見[執行規格](plans/phase_4_execution_plan.md#參數與理由)，實際範例見[資料血緣](lineage/storm_fit.md)。
