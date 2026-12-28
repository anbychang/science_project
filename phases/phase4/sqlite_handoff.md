# Phase 4 SQLite 交接規格

狀態：[done]。本頁定義擬合結果檔的每個欄位、Phase 4 公式的每個變數，以及全專案唯一的一圈平均規則。要讀這個檔或重算密度時，看這頁。

## 檔案與鍵

正式交付為[磁暴密度擬合庫](data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite)。

| 資料表 | 鍵 | 粒度 |
| --- | --- | --- |
| `storm_fit` | `storm_id` | 每場一列，共 25 場 |
| `storm_orbit_minute` | `(storm_id, minute_time_us)` | 每場有效的一圈結束分鐘一列，共 214,912 列 |
| `analysis_metadata` | `name` | 每項建庫資訊一列 |

## 公式

擬合密度等於平靜密度，乘上該場的倍率，再乘上地磁活動造成的增加。三個量都先取一圈平均（見下一節）：

```text
rho_fit[k,t] = rho_quiet_orbit[k,t] * R_fit[k] * exp(G_fit * H_orbit[t])
```

`k` 是磁暴場次，`t` 是分鐘。`exp` 是自然指數。

## 一圈平均（固定規則）

磁暴窗口的一圈平均由 Phase 4 計算並存入 `storm_orbit_minute`。使用本 Phase 磁暴一圈資料的下游直接讀這張表，沿用同一窗口。

- 窗口：只用這一分鐘**以前**的一整圈。`u` 是 Phase 1 的軌道角 `u_rad`，展開成連續遞增後，窗口是 `u` 落在 `(u[t] - 2*pi, u[t]]` 的分鐘，包含分鐘 `t` 本身。
- 標籤：平均值標在窗口的結束分鐘 `t`。不使用前後各半圈的置中窗口，所以平均不用到 `t` 之後的資料。
- 加權：每分鐘用 Phase 1 的 `paired_sample_count`（0、1 或 2 筆 30 秒樣本）加權。
- 有效條件：窗口的開頭不早於該場第一分鐘（完整一圈）；窗口內實際樣本數至少是最多可能樣本數的 80%；三個平均值（`H`、觀測密度、平靜密度）都存在。完整 MSIS 的一圈平均不是有效條件，缺值時存 NULL；Phase 5、6 遇到 NULL 會停止。
- 代價：每場前約一圈（93 至 95 分鐘）沒有平均值。

程式是 [calc_orbit_average.py](code/calc_orbit_average.py)。

## 變數

名稱的組成方式見[命名規則](../../docs/writing_style.md#變數怎麼命名怎麼定義)。

| 名稱 | 意思 | 怎麼得到 | 單位 | 存在哪裡 |
| --- | --- | --- | --- | --- |
| `rho_fit[k,t]` | 擬合密度：模型算出的磁暴期間一圈平均密度 | 上面的公式 | kg/m^3 | 不保存，需要時重算 |
| `rho_quiet_orbit[k,t]` | 平靜密度的一圈平均 | Phase 3 `quiet_density.rho_msis_quiet_kg_m3` 取一圈平均 | kg/m^3 | `storm_orbit_minute.rho_msis_quiet_orbit_kg_m3` |
| `rho_l2_orbit[t]` | 觀測密度的一圈平均，也就是擬合的目標 | Phase 1 `swarm_a_minute_features.rho_l2_kg_m3` 取一圈平均 | kg/m^3 | `storm_orbit_minute.rho_l2_orbit_kg_m3` |
| `R_fit[k]` | 該場的密度倍率。`H_orbit = 0` 時，擬合密度是平靜密度的幾倍 | 擬合，每場一個，必須大於 0 | 無 | `storm_fit.density_multiplier` |
| `G_fit` | 增益：`H_orbit` 每增加 1 nT，密度的自然對數增加多少 | 擬合，25 場共用一個，必須大於 0 | 1/nT | `analysis_metadata` 的 `gain_per_nt` |
| `tau_shared` | 響應時間：先前的地磁活動影響多久才消退 | 固定值 4.75，25 場共用，不在這裡擬合 | 小時 | `analysis_metadata` 的 `tau_hours` |
| `H_shared[t]` | 每分鐘的 SME 響應：把先前的地磁活動也算進去後，比 65 nT 高多少 | Phase 1 的 `sme_nt` 做記憶時間 `tau_shared` 的記憶平均，再扣 65 nT | nT | 不保存，需要時重算 |
| `H_orbit[t]` | `H_shared` 的一圈平均，擬合用這個 | `H_shared` 取一圈平均 | nT | `storm_orbit_minute.h_orbit_nt` |

### SME 響應怎麼算

每分鐘保留大部分舊值，再加入一點新的 SME：

```text
alpha        = exp(-1 / (60 * tau_shared))
F[0]         = SME[0]
F[t]         = alpha * F[t-1] + (1 - alpha) * SME[t]
H_shared[t]  = F[t] - 65
```

`F` 是 SME 的記憶平均，單位 nT。記憶平均是越久以前的 SME 算得越少的平均：每過一分鐘，舊的平均保留 `alpha`，再加進 `1 - alpha` 的新 SME。一筆 SME 過了 `tau_shared` 小時，份量只剩 37%。`alpha` 是每分鐘保留舊值的比例，無單位。SME 遇到缺值就重新開始，每段的前 3 天不使用。程式是 [calc_sme_filter_and_orbit_average.py](../phase3/code/calc_sme_filter_and_orbit_average.py) 的 `sme_response`，Phase 3 選平靜期時用的也是它。

### 怎麼看數字

`G_fit` 是 0.000689835 /nT。`H_orbit` 為 500 nT 時，`exp(0.000689835 * 500)` 約為 1.41，表示擬合密度比 `H_orbit = 0` 時高約 41%。

| `H_orbit`（nT） | `exp(G_fit * H_orbit)` | 密度比 `H_orbit = 0` 時高 |
| ---: | ---: | ---: |
| 0 | 1.00 | 0% |
| 100 | 1.07 | 7% |
| 500 | 1.41 | 41% |
| 1,000 | 1.99 | 99% |
| 2,157（25 場的最大值，2024 年 5 月磁暴） | 4.43 | 343% |

### 完整算一次

`S20230805T0546` 的第一個有效分鐘（2023-08-03 06:37 UTC），數字都在 SQLite：

```text
rho_quiet_orbit = 6.530e-13 kg/m^3
R_fit           = 0.9343
H_orbit         = 131.9 nT

地磁活動的增加 = exp(0.000689835 * 131.9)       = 1.095
rho_fit        = 6.530e-13 * 0.9343 * 1.095     = 6.68e-13 kg/m^3
觀測值         = 6.920e-13 kg/m^3
殘差           = ln(6.920e-13 / 6.682e-13)      = 0.035，模型低估約 3.6%
```

### 容易誤解的地方

- `R_fit` 不是磁暴造成的增加倍數。磁暴的部分在 `exp(G_fit * H_orbit)`。
- `R_fit` 也不是 Phase 3 的 `R_quiet`（欄名 `quiet_density_multiplier`）。`R_quiet` 只看磁暴前的平靜期；`R_fit` 用整個磁暴窗口擬合。
- `tau_shared` 是從這 25 場選出、再固定的設定值，不是量到的物理時間。[怎麼定的](execution_plan.md#響應時間-475-小時)
- `H_shared` 和 `H_orbit` 可以小於 0，表示地磁活動比 65 nT 更平靜。

## storm_fit

一場一列，共 25 列。鍵是 `storm_id`。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `storm_id` | TEXT | 磁暴場次，沿用 [Phase 2](../phase2/sqlite_handoff.md) |
| `density_multiplier` | REAL | `R_fit`。現有範圍 0.627 至 1.449 |
| `fit_minute_count` | INTEGER | 該場參與擬合的分鐘數 |
| `rmse_log_density` | REAL | 該場誤差，無單位，算法見下方 |

## storm_orbit_minute

一場的一個有效分鐘一列，共 214,912 列。鍵是 `(storm_id, minute_time_us)`。`minute_time_us` 是窗口結束分鐘的 Phase 1 `minute_time_us`。

| 欄位 | 型別 | 定義 |
| --- | --- | --- |
| `storm_id` | TEXT | 磁暴場次 |
| `minute_time_us` | INTEGER | 窗口的結束分鐘，UTC 微秒 |
| `h_orbit_nt` | REAL | `H_orbit`，`tau_shared` 為 4.75 h，nT |
| `rho_l2_orbit_kg_m3` | REAL | `rho_l2_orbit`，kg/m^3 |
| `rho_msis_quiet_orbit_kg_m3` | REAL | `rho_quiet_orbit`，kg/m^3 |
| `rho_msis_orbit_kg_m3` | REAL | Phase 1 完整 MSIS 密度 `rho_msis_kg_m3` 的一圈平均，供比較，kg/m^3；缺值時為 NULL，2026-12-28 的輸出沒有 NULL |

## 誤差怎麼算

```text
residual[k,t]      = ln(rho_l2_orbit[t] / rho_fit[k,t])
rmse_log_density   = sqrt(該場所有擬合分鐘 residual^2 的平均)
整體誤差           = sqrt(25 場 rmse_log_density^2 的平均)
```

`residual` 是殘差。大於 0 表示模型低估，小於 0 表示模型高估。整體誤差讓每場的權重相同，不受分鐘數影響。

## analysis_metadata

`name`、`value` 兩欄，共 11 列。`value` 都是文字，使用前要轉成數值。

| `name` | 定義 | 值 |
| --- | --- | --- |
| `method_version` | 方法名稱 | `phase4_storm_fit_3y` |
| `tau_hours` | `tau_shared`，小時 | 4.75 |
| `gain_per_nt` | `G_fit`，1/nT | 0.000689834546612883 |
| `event_equal_rmse_log_density` | 整體誤差，無單位 | 0.1130435560756596 |
| `sme_reference_nt` | SME 平靜參考值，nT | 65.0 |
| `sme_warmup_minutes` | 每段 SME 開頭不使用的分鐘數 | 4320 |
| `fit_minutes` | 25 場參與擬合的總分鐘數，也就是 `storm_orbit_minute` 的列數 | 214912 |
| `orbit_window` | 一圈平均的窗口規則 | 以結束分鐘標記的以前一圈，配對樣本數加權 |
| `orbit_min_paired_coverage` | 窗口內樣本數下限的比例 | 0.8 |
| `phase1_sha256`, `phase3_sha256` | 兩個輸入檔的指紋 | 見檔案 |

參數的選擇理由見[執行規格](execution_plan.md#參數與理由)，實際範例見[資料血緣](lineage.md)。
