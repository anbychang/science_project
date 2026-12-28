# Phase 5 估計每場 R 執行規格

狀態：[draft]，2026-12-26，等 Anby 審查。已在 Trial 14–22 試做；只用平靜期 L2 時都沒有穩定贏過直接用平靜期 R；加入 `R_near` 後，Trial 22 的 Ridge 穩定贏過它；結論見 [Phase 5 估計 R 總報告](../../reports/phase_5_r_estimate_report.md)。本規格是重做的 Phase 5。舊的 Phase 5、`phase5-v2/` 與 `phase5-trial/` 暫時保留，新版定案後再刪除（見[工作狀態](../../../../../docs/work_state.md)）。只處理 UTC `[2023-07-01, 2026-07-01)`。

## 想法

Phase 4 的密度公式要每場一個倍率 `R_fit[k]`，但 `R_fit` 用整場 L2 擬合，沒有 L2 就沒有它。本 Phase 回答：

> 磁暴結束後，如果這場只有平靜期的 L2，能不能估計出它的 R？

```text
觀測密度 ≈ 平靜密度 * R[k] * exp(G_fit * H_orbit)
```

- **起點**是 Phase 3 的平靜期 R `R_quiet[k]`。它用磁暴前平靜期的 L2 算出，是已知的。
- **要學的**是兩者的對數比 `y[k] = ln(R_fit[k] / R_quiet[k])`。模型學不到東西時，結果退回 `R_quiet`。
- **估計值**：`R_est[k] = R_quiet[k] * exp(y_est[k])`。

## 時間與 R 的名稱

Anby 2026-12-26 決定。主線只用下面三個 R；其他 R 只出現在各 Trial 的診斷。

- **t0**：磁暴的參考時間，即 `storm_id` 上的時間（例如 `S20240511T0214` 是 2024-05-11 02:14 UTC），也就是 Phase 2、3 的第一次 SYM-H < -100 nT 最低點。
- **截止點**：t0 - 24 h。

| 名稱 | 中文 | 角色 | 用了哪段 L2 |
| --- | --- | --- | --- |
| `R_quiet` | 平靜期 R | 輸入 | Phase 3 平靜期，t0 之前最近一段嚴格安靜的時間 |
| `R_near` | 近期 R | 輸入 | `[t0 - 48 h, t0 - 24 h)` 內整圈 `|H|` <= 100 nT 的一圈平均；`ln R_near = mean(ln(L2 / 平靜 MSIS) - G_fit * H)`；沒有這種圈時退回 `R_quiet`（[Trial 21](../../../trial21/README.md)） |
| `R_fit` | 擬合 R | 答案與天花板 | Phase 4，整個窗口 |

**試驗中的 `R_near2`**（Anby 2026-12-27 決定；先不取代 `R_near`）：從截止點往前找，直到找到第一段「安靜 3 圈」為止，不限天數（[Trial 24](../../../trial24/README.md)；[Trial 23](../../../trial23/README.md) 試過只往前找 2 或 7 天）。安靜 3 圈是連續 281 分鐘（3 × 93.7），每分鐘 `|H|` <= 100 nT，且 80% 以上的分鐘有 L2 與平靜 MSIS。`ln R_near2 = ln(sum(w * L2) / sum(w * 平靜 MSIS)) - G_fit * sum(w * H) / sum(w)`，`w` 是 Phase 1 的配對樣本數。找不到時退回 `R_quiet`。安靜 3 圈和 Phase 3 的平靜期是不同的定義：平靜期要求 ap <= 4 且 41 條 SME 響應都在 ±25 nT 內。

2026-12-28 註：`R_near2` 後來改名為 `R_near`；本頁所稱的 1 天 `R_near` 已刪除。本頁保留當時的名稱與數字。

模型的輸出寫成 `R_est[模型]`，例如 `R_est[M0] = R_quiet`。MSIS 沒有 R，等於 `R = 1`，是要打敗的對手。

## 資料條件

| 項目 | 可以用 | 不可以用 |
| --- | --- | --- |
| 衛星密度 L2 | 平靜期那一段（已包含在 `R_quiet`）；截止點以前算 `R_near`、`R_near2` 的那幾圈（Trial 21 起） | 截止點以後的 L2 |
| 天氣資料 | 整場的 SME、SYM-H、ap、F10.7，以及由 SME 算出的 `H` | 無 |
| 軌道資料 | 位置、半長軸、升交點赤經 | 無 |
| 由 L2 算出的量 | `R_quiet`、`R_near`、`R_near2` | Phase 4 的殘差、`R_fit` 以外的任何擬合值 |

用到 `R_near` 或 `R_near2` 時，只用截止點 95 分鐘以後的 Phase 4 一圈平均分鐘評分，讓評分的每一圈都不含截止點以前的 L2。

這是磁暴結束後的回頭估計，不是預報。`R_fit[k]` 只當答案，不當輸入。

## 固定參數

| 參數 | 值 | 理由 |
| --- | --- | --- |
| `G_fit` | 0.000689834546612883 1/nT，讀 Phase 4 `analysis_metadata` | Anby 決定固定。留一場重算的變化約 4%（[Phase 4 審查](../../../../phase4/report.md)） |
| `tau` | 4.75 h | 同 Phase 4 |
| 一圈平均 | Phase 4 `storm_orbit_minute` | 同 Phase 4，不重算 |

`G_fit` 用全部 25 場擬合，所以考卷那一場也參與過 `G_fit`。分數會稍微偏樂觀，報告必須寫明。

## 輸入

| 來源 | 讀什麼 |
| --- | --- |
| Phase 1 分鐘 SQLite | `f107a_last81_sfu`、`mean_semi_major_axis_m`、`mean_raan_rad`、`sym_h_nt` |
| Phase 2 窗口 SQLite | 每場窗口 `[start_time_us, end_time_us)` |
| Phase 3 平靜基準 SQLite | `quiet_r`：平靜期起訖、`R_quiet` |
| Phase 4 擬合 SQLite | `storm_fit.density_multiplier`（答案 `R_fit`）、`storm_orbit_minute`（算分）、`G_fit` 與 `tau_hours` |

全部用 `?mode=ro` 開啟。建置前核對 Phase 4 記錄的 Phase 1、Phase 3 指紋，不一致時停止。

## 特徵

6 個特徵在看分數之前固定。「窗口」是 Phase 2 的磁暴窗口，「平靜期」是 Phase 3 的 `[quiet_start_time_us, quiet_end_time_us)`。平均只取該欄有值的分鐘；有值的分鐘少於 90% 時停止。

| # | 欄名 | 定義 | 單位 |
| --- | --- | --- | --- |
| 1 | `d_log_f107a` | `ln(窗口平均 f107a_last81_sfu / 平靜期平均 f107a_last81_sfu)` | 無 |
| 2 | `d_semi_major_axis_km` | 窗口平均 `mean_semi_major_axis_m` 減平靜期平均，除以 1000 | km |
| 3 | `d_cos_local_time` | 軌道平面地方時 `LT = 12 + (RAAN - 太陽赤經) / 15°`（小時），取 `cos(2*pi*LT/24)`，窗口平均減平靜期平均 | 無 |
| 4 | `d_cos_season` | `cos(2*pi*(該分鐘距 1 月 1 日的天數)/365.25)`，窗口平均減平靜期平均 | 無 |
| 5 | `symh_min_nt` | 窗口內 `sym_h_nt` 最小值 | nT |
| 6 | `log_r_quiet` | `ln(R_quiet[k])` | 無 |

太陽赤經用低精度太陽位置公式算，誤差小於 0.1°，對地方時的影響小於 1 分鐘。第 4 個特徵分不出春天和秋天，這是已知限制。

第 6 個特徵在設計前已看過它與答案的關係：`ln R_fit` 對 `ln R_quiet` 的斜率約 0.65。其他 5 個沒有看過。

## 分組

共用同一段平靜期（起訖完全相同）的場次放在同一組。預期 25 場分成 20 組。分組數不是 20 時停止，由 Anby 決定。

## 候選模型

| 模型 | 內容 | 參數數 |
| --- | --- | --- |
| M0 | `y_est = 0`，即 `R_est = R_quiet` | 0 |
| M1 | `y_est` = 訓練場 `y` 的平均 | 1 |
| M2 | 一個特徵的最小平方直線 `y = a + b*x`；6 種特徵各一個候選 | 2 |
| M3 | 兩個特徵的 Ridge；15 種特徵組合 × 懲罰強度 `{0.1, 1, 10}`，共 45 個候選 | 3 |

M3 的特徵先用訓練場的平均與標準差標準化；截距不受懲罰。不用 GPR：只有 20 組，參數太多。

訓練用 `y` 的平方誤差。這與密度分數一致：Phase 4 的 `ln R_fit[k]` 等於該場 `ln(觀測/平靜) - G_fit*H` 的平均，所以該場的密度均方誤差等於「場內變異」加上 `(ln R_fit[k] - ln R_est[k])^2`。猜準 `ln R` 就是讓密度誤差最小。

## 考試方式

1. **外層**：20 組輪流當考卷，每次留出 1 組，其他 19 組是訓練組。
2. **內層**：只用 19 個訓練組，對每個候選模型做「留一組」：輪流留出 1 組，用其他 18 組擬合，算被留組的分數。候選的內層分數 = 19 個分數的平均；標準誤 = 19 個分數的標準差 / `sqrt(19)`。
3. **挑選**：找內層分數最低的候選。在它的分數加一個標準誤以內，選最簡單的候選。簡單的順序：M0 < M1 < M2 < M3；同為 M3 時，懲罰越大越簡單；仍相同時取清單中較前者。
4. **外層算分**：用 19 組重新擬合挑出的候選，估計考卷那組每場的 `R_est`。考卷那組的資料完全不參與第 2、3 步。
5. 記錄 20 次外層各挑了哪個模型、哪些特徵、哪個懲罰強度。

**分數**：每場用 Phase 4 `storm_orbit_minute` 的有效分鐘，算

```text
e[k] = sqrt( mean_i ( ln(rho_l2_orbit / rho_quiet_orbit) - ln R_est[k] - G_fit * H_orbit )^2 )
分數 = sqrt( mean_k e[k]^2 )
```

每場等權，與 Phase 4 的 RMSE 相同。內層的「組分數」用同一公式，只算該組的場次。

**比較基準**：

| 基準 | 說明 |
| --- | --- |
| `R = 1` | 完全相信 MSIS |
| M0 | 直接用 `R_quiet`，預期約 0.205 |
| `R_fit` | Phase 4 擬合值，是上限，預期 0.113044 |

另報告 `ln R` 的 RMSE。

## 給新磁暴用的最終模型

對全部 20 組執行第 2、3 步，挑出一個候選，用 25 場擬合，保存係數。外層分數是這個流程的成績，不是這組係數的成績。

## 輸出

`phases/phase5-trial/trial28/data/sqlite/swarm_a_phase5_r_estimate_2023_2026.sqlite`：

| 表 | 鍵 | 內容 |
| --- | --- | --- |
| `storm_r_feature` | `storm_id` | 分組、`R_fit`、`R_quiet`、`y`、6 個特徵 |
| `storm_r_outer` | `storm_id` | 外層組號、挑出的模型、特徵、懲罰強度、`y_est`、`R_est`、該場 `e[k]` |
| `final_model` | `term` | 最終模型的特徵、標準化參數與係數 |
| `analysis_metadata` | `name` | 方法版本、來源指紋、`G_fit`、`tau_hours`、外層分數與基準分數 |

## 程式

| 檔案 | 責任 |
| --- | --- |
| `code/load_r_estimate_inputs.py` | 讀 Phase 1–4 SQLite，核對指紋 |
| `code/calc_r_features.py` | 算 6 個特徵、太陽赤經與分組 |
| `code/calc_r_selection.py` | 候選模型、內層挑選、外層算分 |
| `code/prep_r_estimate.py` | 建置入口，寫 SQLite |

從專案根目錄以 `python -B -m phases.phase5.code.prep_r_estimate` 執行。只讀窗口與平靜期的分鐘，負載輕。

## 驗收

1. 25 場、20 組；每次外層的考卷場次不出現在該次的內層。
2. M0 的外層分數重現 `R = R_quiet` 的約 0.205；用 `R_fit` 重現 0.113044。
3. 測試：合成資料上，已知直線關係能被 M2 找回；挑選規則在分數相近時選較簡單的模型；分組把共用平靜期的場次放在一起。
4. SQLite `integrity_check = ok`，建置期間輸入沒有改變。

## 限制

- 只有 25 場、20 組。外層分數的不確定度大，要一起報告 20 次挑選是否一致。
- `G_fit` 與 `tau` 用全部 25 場決定。
- 6 個特徵是依物理理由選的，第 6 個在設計前看過。
- `R_fit` 是回溯擬合值，不是物理真值。外層分數是留組估計，不是新磁暴的外測。
