# Phase 6 執行規格：把密度換成半長軸下降

狀態：[done: descriptive]。輸入為 Phase 1、2、4、5 的正式 SQLite。命令見 [Phase 6 首頁](README.md#重跑)，欄位見[交接規格](sqlite_handoff.md)，結果見[最終報告](report.md)。

## 要解決的問題

Phase 5 估出每場磁暴的密度。Phase 6 問：這條密度換成衛星半長軸的下降後，是否比 MSIS 更接近 POD 量到的下降？

## 物理關係

```text
da/dt = -B_eff * rho * sqrt(mu * a)
K[n]  = Σ (f[j-1] + f[j]) / 2 * 60 s,   f = rho * sqrt(mu * a)   （從 block 起點累積）
Δa_model[n] = -B_eff * K[n]
```

- `mu` = 3.986004418e14 m^3/s^2。
- `a` 是 POD 的半長軸，`rho` 是要測試的密度。
- block 是一段沒有缺分鐘的連續資料。每個 block 的 `K` 和 `Δa` 都從 0 開始，不跨缺口積分，也不補值。

## 執行步驟

| 步驟 | 做什麼 | 輸入 | 輸出 |
| --- | --- | --- | --- |
| 1 | 三年只擬合一個 `B_eff` | Phase 1 L2 與 POD `a` | `swarm_a_phase6_beff_2023_2026.sqlite` |
| 2 | 固定 `B_eff`，把 M0 與 Ridge 密度換成下降 | Phase 1 POD `a`、Phase 4 一圈平均、Phase 5 `R_est` | `swarm_a_phase6_storm_decay_2023_2026.sqlite` |
| 3 | 每場總下降誤差與總下降改善率 | 步驟 2 與 Phase 1 POD `a`、`u_rad` | 同上 |

### 步驟 1：`B_eff`

- 分鐘：Phase 1 `usable = 1`、POD `a` 與 L2 都有值、`l2_sample_count = 2`。
- 每個 block 內，觀測下降 `Δa_POD[n] = a[n] - a[block 起點]`。
- 全三年只擬合一個通過原點的比例：`B_eff = -Σ K * Δa_POD / Σ K^2`。不按年份、磁暴或模型重新調整。

### 步驟 2：兩種密度

| 名稱 | 密度 | 來源 |
| --- | --- | --- |
| M0 | 完整 MSIS 的一圈平均 | Phase 4 `storm_orbit_minute.rho_msis_orbit_kg_m3` |
| Ridge | 平靜 MSIS 一圈平均 * `R_est` * `exp(G * H_orbit)` | Phase 4 `rho_msis_quiet_orbit_kg_m3`、`h_orbit_nt`；Phase 5 `storm_history_test.log_r_est`、`gain_per_nt` |

- 採用 Phase 4 `storm_orbit_minute` 中 Phase 1 POD 半長軸和軌道相位都可用的分鐘。範圍涵蓋整個 Phase 2 窗口內符合條件的分鐘。
- 兩個模型用同一批分鐘、同一批 block、同一個 `a`、同一個 `B_eff`，只有密度不同。
- 本節的 `G` 是 Phase 4 的 `G_fit`，`H_orbit` 是 Phase 4 的一圈平均 SME 響應。定義見 [Phase 4 交接規格](../phase4/sqlite_handoff.md#變數)。

### 步驟 3：總下降改善率

Anby 於 2026-12-27 決定 Phase 6 只用這一個數字判斷誰預測得比較好。

- 完整一圈：從 `u_rad` 過 0 的下一分鐘，到下一次過 0 的前一分鐘，中間沒有缺分鐘，且都在 Phase 2 窗口內。一圈的 POD `a` 用 `u` 加權的平均（梯形法）。
- 相鄰兩圈：`Δa_POD = 後一圈平均 - 前一圈平均`；`Δa_model` = 兩圈結尾分鐘的模型累積下降相減。兩個結尾分鐘要在同一個 block 裡，否則不用。
- 每場總下降為所有可評分相鄰圈對的變化加總。圈對有中斷時，分別加總各連續段的下降。誤差是模型減去 POD。
- `總下降改善率 = 1 - (Ridge 的平均絕對誤差) / (M0 的平均絕對誤差)`，25 場等權。
- 對 25 場重抽樣 10,000 次（seed 0）得到 95% 區間。區間全為正時支持 Ridge 的誤差較低，全為負時支持 M0 的誤差較低。區間含 0 時無法區分。
- 不用逐圈 MAE 和勝場。逐圈 MAE 主要量到 POD 每圈約 5.5 m 的雜訊；勝場不看差多少。

## 參數與理由

| 參數 | 值 | 理由 |
| --- | --- | --- |
| 積分步長 | 60 s 梯形法 | 分鐘表的時間鍵 |
| POD `a` | Phase 1 分鐘表 `mean_semi_major_axis_m` | 每分鐘一個樣本，帶約 60 m 的短週期殘差。評分用一圈平均減弱起伏，`B_eff` 擬合使用分鐘值 |
| 密度形式 | Phase 4 一圈平均 | Anby 2026-12-27 決定；和 Phase 4、5 的模型一致 |
| block 切點 | 缺一分鐘就切 | 用 Phase 1 的分鐘鍵判斷是否連續 |

## 程式

| 檔案 | 責任 |
| --- | --- |
| `code/prep_beff.py` | 步驟 1 入口 |
| `code/prep_storm_decay.py` | 步驟 2、3 入口 |
| `code/prep_figures.py` | 報告的 4 張圖 |
| `code/calc_decay.py` | block、積分、`B_eff`、完整一圈、相鄰圈變化、總下降改善率 |
| `code/load_phase6_inputs.py` | 讀 Phase 1（只取 2023-07-01 至 2026-07-01 的列）、2、4、5 並核對契約 |

SQLite 寫入沿用 `phases/phase5/code/save_sqlite.py`。

## 驗收

- 兩個 SQLite 通過 `PRAGMA integrity_check`。
- Phase 4 與 Phase 5 的 `G` 相同；Phase 2 與 Phase 5 的 25 場相同。
- 每場至少有一對相鄰完整圈。
- `python -m pytest phases/phase6 -q` 全部通過。

## 限制

- `B_eff` 用同一批三年 L2 與 POD 擬合，不是獨立校準的 `C_D A / m`。
- L2 密度和半長軸都來自 POD，不是完全獨立的觀測。
- 積分用的是 POD 的 `a`，不是從初始狀態獨立傳播的軌道。
- 整個窗口包含 t0 前 31 圈（約 2 天）；`R_est` 用截止點（t0 - 24 h）以前的資料估出，套到截止點以前的分鐘時，它不是預報。
- 沒有平靜期對照，不能把窗口下降拆成背景和磁暴兩部分。
- 評分標準在看過資料後才定；以後的新磁暴照同一條標準判定。
