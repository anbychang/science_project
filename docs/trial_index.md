# Trial 索引

狀態：[done]。本頁是所有 Trial 的入口，不把不同資料、不同校準機會或資料內／held-out 分數混成同一場競賽。現行密度基線是[正式 Phase 4](../phases/phase4/README.md)（25 場共用響應時間），Phase 4 B 的結果與它相同；Phase 4 A 保留作比較。Phase 5 的保存結果來自 2026-12-26 重建前的 4 A、4 B。Phase 5 主線是 [Phase 5](../phases/phase5/README.md)（原 Trial 27，2026-12-27 起）；舊的 Phase 5 與 Phase 5 V2 改為 Trial 28、29。

2026-12-28 補充：下表保留各 Trial 當時的名稱與數字。Trial 22–27 的 `R_near` 是截止點前 1 天內的安靜倍率，這個版本已於 2026-12-27 刪除。Trial 23–26 的 `R_near2` 是現行 Phase 5 的 `R_near`。現行 Phase 5 的 Ridge 估計叫 `R_est`，欄位 `log_r_est`、`rmse_est`（原 `log_r_ridge`、`rmse_ridge`）。名稱的決定見[專案記憶](project_memory.md#有效決策)。

## 狀態定義

- `[historical]`：保留研究過程，不是現行下游基線。
- `[done: descriptive]`：完成資料內描述，不能視為外測或預報。
- `[done: negative]`：完成 held-out 檢查，沒有通過採用條件。
- `[done: exploratory]`：完成可重現的搜尋與輸出，分數尚不足以作採用判定。
- `[working]`：有初步結果，尚未成為下游輸入或結論。
- `[not created]`：已保留位置或計畫，沒有研究輸出。

## Phase 3 試驗

[Phase 3 Trial](../phases/phase3-trial/README.md) 集中列出四組試驗的狀態、研究問題與報告。

## Phase 4

| 位置 | 狀態 | 問題與結果 | 報告 |
| --- | --- | --- | --- |
| `phase4-a/` | [retained: descriptive] | Phase 4 A：每場自由擬合 `R_4A[k]` 與 `tau_4A[k]` 的模型 D，RMSE 0.109947；既有 Phase 5 的結果來自重建前的 Phase 4 A | [joint-fit 報告](../phases/phase4-a/reports/trial4_joint_fit_tau15_report.md)、[資料血緣](../phases/phase4-a/docs/lineage/trial4_joint_fit_tau15.md) |
| `phase4-b/` | [retained] | Phase 4 B：固定 4.75 小時共同響應，檢查響應時間的敏感度；25 場、214,912 筆一圈平均，R 與 G 和正式 Phase 4 相同 | [保存報告](../phases/phase4-b/reports/shared_tau_grid_report.md)、[資料血緣](../phases/phase4-b/docs/lineage/shared_tau.md) |

## Phase 5 V2

| 位置 | 狀態 | 問題與結果 | 報告 |
| --- | --- | --- | --- |
| `phase5-v2/` | [done: exploratory] | Phase 4 B `r_fit` 為目標；23 因素 A* 風格搜尋選固定三因素 Ridge，五次 20/5 訓練／搜尋 $R$ RMSE 平均 0.100904／0.115458；25 場 5×5 圖只畫 L2、Ridge、同場擬合 $\tau_k$／$R_{\mathrm{P41},k}$。算分事件參與選模，無獨立外測 | [Ridge 報告](../phases/phase5-trial/trial29/reports/storm_r_ridge_report.md)、[密度圖](../phases/phase5-trial/trial29/figures/ridge_density_25_storms_5x5_v3.png)、[資料血緣](../phases/phase5-trial/trial29/docs/lineage/storm_r_ridge.md) |

## Phase5 殘差模型試驗

Trial 1 到 26、28、29 的資料夾都在 [Phase 5 Trial](../phases/phase5-trial/README.md)。

共同規則：Trial2--Trial5 對固定的 Phase 4 A 模型 D 做 20-train/5-test storm-group 評估，基線對數 RMSE 為 0.11005。Trial1 是同資料描述，不能與後四者並列為驗證成績。下表的 M1 是舊名，指 Phase 4 A 報告的模型 A；其他舊名見 [GLOSSARY](../GLOSSARY.md#舊報告的符號)。

| Trial | 狀態 | 特徵／方法 | 結果 | 報告 |
| --- | --- | --- | --- | --- |
| 1 | [historical] | `H_tau_k, H_24h, SME, SYM-H, altitude` 的資料內 GPR | RMSE 0.02029；只代表貼合能力 | [Trial1](../phases/phase5-trial/trial1/reports/phase_5_trial4_altitude_gpr_report.md) |
| 2 | [done: negative] | 同五特徵固定 20/5 GPR | RMSE 0.11028，較基線 +0.00023 | [Trial2](../phases/phase5-trial/trial2/reports/phase_5_trial4_groupcv20_5_report.md) |
| 3 | [done: negative] | 移除高度的四 geomagnetic 特徵 nested GPR | RMSE 0.12014，較基線 +0.01009 | [Trial3](../phases/phase5-trial/trial3/reports/phase_5_trial4_nested_groupcv_report.md) |
| 4 | [done: negative] | `relative_time, tau, season_sin, season_cos` nested GPR | RMSE 0.11323，較基線 +0.00318；`tau` 只可回溯使用 | [Trial4](../phases/phase5-trial/trial4/reports/phase_5_time_tau_season_report.md) |
| 5 | [done: negative] | `dSYM-H/dt, ap_step, F10.7` nested GPR | RMSE 0.13203，較基線 +0.02198 | [Trial5](../phases/phase5-trial/trial5/reports/phase_5_trial5_driver_report.md) |
| 6 | [done: descriptive] | 同場短缺口內插；$t_0$、強變化區及事前選擇規則 | 定期選段全補 RMSE 0.04737；部分缺口補壞，尚無已驗證選擇器 | [Trial6 報告](../phases/phase5-trial/trial6/reports/trial6_within_storm_ridge_report.md) |
| 7 | [done: descriptive] | 原生一分鐘 L2 與 Phase 4 A 公式的點尺度延伸；只用前 60 分鐘殘差移動平均 | 20/25 場改善；合併 RMSE 0.18056 → 0.15374，仍非獨立預測 | [25 場 Trial7 報告](../phases/phase5-trial/trial7/reports/trial7_25storm_past_mean_report.md) |
| 8 | [done: descriptive] | 同場逐圈 GPR，只用過去 L2 估計下一圈 | 在相同 2,115 圈上，四輸入 GPR 0.04581，直接沿用上一圈 0.04211 | [Trial8 報告](../phases/phase5-trial/trial8/reports/trial8_next_orbit_gpr_report.md) |
| 9 | [historical] | 20 場訓練／5 場整場留出的共用逐圈 GPR；需上一圈 L2 | 在相同 2,115 圈上，GPR 0.03926；逐場 17/25 場勝過直接沿用；不作無 L2 終版 | [Trial9 報告](../phases/phase5-trial/trial9/reports/trial9_pooled_orbit_gpr_report.md) |
| 10 | [done: negative] | M1 大小、前一圈變化與三圈彎曲的 GPR | 2,235 圈對數密度 RMSE 0.20663 → 0.21960；不採用 | [Trial10 報告](../phases/phase5-trial/trial10/reports/trial10_m1_shape_gpr_report.md) |
| 11 | [done: negative] | M1、事件時間與局部斜率的 GPR | 2,235 圈對數密度 RMSE 0.20663 → 0.21922；不採用 | [Trial11 報告](../phases/phase5-trial/trial11/reports/trial11_temporal_shape_gpr_report.md) |
| 12 | [done: negative] | M1 峰值與累積高密度的 GPR | 2,235 圈對數密度 RMSE 0.20663 → 0.21395；不採用 | [Trial12 報告](../phases/phase5-trial/trial12/reports/trial12_peak_context_gpr_report.md) |
| 13 | [done: negative] | 相同 25 場與 2,235 圈統一核對 Trial10--Trial12，無新 GPR 訓練 | 三版對數密度 RMSE 均高於 M1；沒有可採用的無同場 L2 修正 | [Trial13 報告](../phases/phase5-trial/trial13/reports/trial13_m1_gpr_final_audit.md) |
| 14 | [done: negative] | 重做的 Phase 5：只用平靜期 R 與天氣、軌道資料估計每場 `ln(R_fit / R_quiet)`；6 個固定特徵、M0--M3、20 組巢狀留一組 | 20 次外層都選 M0；對數密度 RMSE 0.205127，等於平靜期 R；上限 0.113044 | [Trial14 報告](../phases/phase5-trial/trial14/reports/trial14_r_estimate_report.md) |
| 15 | [done: negative] | Trial 14 加季節 `sin`，7 個特徵 | 仍都選 M0；0.205127 | [Trial15 報告](../phases/phase5-trial/trial15/reports/trial15_r_estimate_report.md) |
| 16 | [done: negative] | Trial 14 每折用 19 組重擬合 `G_fit` | 仍都選 M0；0.204860；固定 `G_fit` 的影響可忽略 | [Trial16 報告](../phases/phase5-trial/trial16/reports/trial16_r_estimate_report.md) |
| 17 | [done: negative] | 檢驗「弱磁暴把 G 的偏差擠進 R」；特徵 `H` 平均與 `H` 變異；挑選改為逐組相減的 `ln R` 誤差 | G 偏差吸收量 RMS 0.058，與強度無關；外層 0.210443，比平靜期 R 差 | [Trial17 報告](../phases/phase5-trial/trial17/reports/trial17_gain_leverage_report.md) |
| 18 | [done: negative] | 我們的模型與完整 MSIS 在對數密度上加權，權重固定或隨 `h` 改變 | 外層 0.205838，未打敗我們的模型 0.205127；權重與 `h` 無關 | [Trial18 報告](../phases/phase5-trial/trial18/reports/trial18_msis_blend_report.md) |
| 19 | [done: negative] | 在新框架重做 Phase 5 V2 的 Ridge 三特徵 | 外層 0.217877，比 M0 差；V2 固定 Ridge 0.180893 但特徵看過資料、各組不穩 | [Trial19 報告](../phases/phase5-trial/trial19/reports/trial19_ridge_report.md) |
| 20 | [done: negative] | 平靜期往前拉長到 1–5 天、門檻放寬到 `|H|` <= 25–100 nT，資料截止時間不變 | 20 次都選平靜期 R，0.205127；拉長後的 R 與平靜期 R 相關 0.95–0.99 | [Trial20 報告](../phases/phase5-trial/trial20/reports/trial20_long_quiet_report.md) |
| 21 | [done: partial] | 放寬平靜條件，資料截止在 SYM-H 最低點前 24 h，取最近 0.5–3 天的安靜圈；只用截止點之後評分 | 0.204149，平靜期 R 0.210643；1 d、100 nT 時有安靜圈的 16 場中 11 場變好 | [Trial21 報告](../phases/phase5-trial/trial21/reports/trial21_near_quiet_report.md) |
| 22 | [done: positive] | Ridge 用 `ln R_near - ln R_quiet`、有沒有近期安靜圈等 4 個特徵學 `R_est`；只用 t0 - 24 h 之後訓練與評分 | 0.160378；`R_quiet` 0.210643、`R_near` 0.167152；20 次都選同一個 Ridge | [Trial22 報告](../phases/phase5-trial/trial22/reports/trial22_ridge_near_report.md) |
| 23 | [done: partial] | `R_near2`：截止點前最近的安靜 3 圈（每分鐘 `|H|` <= 100 nT），往前找 2 或 7 天 | 外層都選 2 天，0.169318；`R_near` 0.168025、`R_quiet` 0.223897；一樣準但沒有更準，先不取代 `R_near` | [Trial23 報告](../phases/phase5-trial/trial23/reports/trial23_near2_report.md) |
| 24 | [done: negative] | `R_near2` 往前找到有安靜 3 圈為止；Ridge 從 `R_near2` 與 `R_quiet` 的中點開始，用 10 個特徵學該信哪一個 | 外層 20 次都選中點，0.178380；只用 `R_near2` 0.172412、`R_near` 0.168025、`R_quiet` 0.223897 | [Trial24 報告](../phases/phase5-trial/trial24/reports/trial24_ridge_choice_report.md) |
| 25 | [done: negative] | 學一個權重 `w`：`ln R_est = ln R_quiet + w * (ln R_near2 - ln R_quiet)`，`w` 固定、常數、隨 3 圈天數線性或分段 | 外層 17 次選 `w = 1`，0.194941；只用 `R_near2` 0.172412；25 場一起學時 3 天內 `w` 0.92、更遠 0.41，但不穩定 | [Trial25 報告](../phases/phase5-trial/trial25/reports/trial25_weight_report.md) |
| 26 | [done: negative] | 從 `R_near2` 往 `R_quiet` 或反方向調整，不限大小；調整量隨 3 圈天數（有上限）與 `|H|` 最大值或 3 圈標準差改變 | 0.180071，比不調整的 `R_near2` 0.172412 差；最需要調整的場，真正的 R 比兩個 R 都低或都高 | [Trial26 報告](../phases/phase5-trial/trial26/reports/trial26_adjust_report.md) |
| 27 | [done: partial]，已改為 Phase 5 主線 | 三年每分鐘算一圈 R，用 2,640 個遠離磁暴的假截止點訓練卡爾曼濾波、Ridge 與梯度提升，再只在 25 場磁暴測一次 | 事先選定的 Ridge 0.160231，低於 `R_near` 0.168025；逐場比較 15/25 場變好，差距在一個標準誤內 | [Phase 5 報告](../phases/phase5/report.md) |
| 28 | [done: negative] | 原 Phase 5 主線：整場沒有 L2 時的 GPR 終版判定，彙整 Trial 1 到 13；也保存 Trial 14 到 22 的 R 計畫書與總報告 | 沒有可採用的無 L2 GPR 修正 | [Trial28 README](../phases/phase5-trial/trial28/README.md) |
| 29 | [done: exploratory] | 原 Phase 5 V2：以 Phase 4 B 事件 R 為目標，固定三因素 Ridge | 同批事件參與選特徵，不能當外測 | [Trial29 README](../phases/phase5-trial/trial29/README.md) |

十三個 Trial 的共同解讀見[Phase 5 整合報告](../phases/phase5-trial/trial28/reports/phase_5_trial1_13_report.md)。[最終報告](../phases/phase5-trial/trial28/reports/phase_5_report.md)記錄整場沒有目標 L2 時不採用已測 GPR 的決定；重算與歷史入口見[Phase 5 README](../phases/phase5-trial/trial28/README.md)。這批測試沒有完成端到端無 L2 密度預報驗證。Trial1--Trial5 的特徵與消融見[特徵貢獻整理](../phases/phase5-trial/trial2/reports/phase_5_feature_contribution_summary.md)及[單一特徵 GPR 消融](../phases/phase5-trial/trial2/reports/phase_5_feature_ablation_report.md)。

## 採用界線

```text
Phase3 historical trials ──> retained only
Phase4 A (model D) ───────> retained; old Phase 5 only
Phase4 (shared tau) ──────> current descriptive density baseline; Phase4 B gives the same fit
Phase3 Trial5 ────────────> working; not downstream
Phase5 Trial1--Trial13 ───> research evidence
Phase5 historical Trial9 -> Phase4 A + previous-orbit L2 to pooled GPR
Phase5 final ─────────────> no GPR correction selected without target L2
```

Phase 4 A 與 Phase 4 B 都是資料內回溯擬合，不是 forecast。Phase 5 的無同場 L2 留場測試只檢查 GPR 殘差層；模型 A（舊稱 M1）的每場倍率也曾使用 L2，因此沒有端到端無 L2 密度預報成績。
