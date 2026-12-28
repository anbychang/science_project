# Phase 4 A 三年 25 場自由 R／tau 資料血緣

變數定義見[報告的變數表](../../reports/trial4_joint_fit_tau15_report.md#變數)，四個模型見[報告第 3 節](../../reports/trial4_joint_fit_tau15_report.md#3-四個模型)。模型 A、C 固定 `R_quiet[k]`；模型 B 擬合 `R_mB[k]`；模型 D 擬合 `R_4A[k]`。SQLite 欄名 `r_rq` 就是 `R_quiet[k]`。

## 狀態與資料邊界

狀態：[done]。2026-12-26 改讀正式 Phase 4 的一圈平均、tau 格點每 0.25 h 後重建。Phase 4 A 是描述性擬合輸出，不寫入 Phase 1、3、4。它唯讀開啟：

2026-12-28 註：Phase 1 分鐘表現為 `phases/phase1/data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite`；Phase 2–6 仍只讀 2023-07-01 至 2026-07-01。下列為當時的路徑。

- `phases/phase1/data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite`（`swarm_a_minute_features`）
- `phases/phase3/data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite`（`quiet_density`、`quiet_r`）
- `phases/phase4/data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite`（`storm_orbit_minute`、`analysis_metadata`）

結果寫入：

- `phases/phase4-a/data/sqlite/swarm_a_phase4_a_storm_tau.sqlite`

此庫的 `trial4_joint_fit_minute` 以 `{storm_id, time_us}` 為 key，`trial4_25storm_overview` 以 `storm_id` 為 key；兩表都保存 `algorithm_version`。`time_us` 是一圈窗口的結束分鐘（UTC）；密度與 SME 響應都是這一分鐘以前一整圈的平均，窗口規則見 [Phase 4 交接規格](../../../phase4/sqlite_handoff.md#一圈平均固定規則)。參數用同場 L2 擬合，所以不是即時 Forecast。

```text
Phase 4 one-orbit means + Phase 1 SME + Phase 3 quiet R
  -> P4.1 event-equal A--D joint fit
  -> P4.2 model D minute table and 25-storm overview
  -> P4.3 25-storm overview table and retrospective figures
  -> P4.4 fixed model A residual screen
  -> P4.5 L2 + M0 + model A + model D comparison figure
```

#### [P4.1] Phase 4 一圈平均 + Phase 1 SME + Phase 3 平靜期 R -> A--D joint-fit 參數 [done]

```text
prep_trial4_joint_fit.py -> main()

密度讀 Phase 4 的一圈平均，共 214912 分鐘。SME 響應用 tau=0.0..15.0 h、每 0.25 h 的記憶平均減 65 nT，
再用 Phase 4 的同一窗口取一圈平均；tau=4.75 h 時必須等於 Phase 4 的 h_orbit_nt。SME 缺值就重新起算，每段前 3 天不用。
目標為 25 場等權的對數密度 MSE。模型 A 固定 R_quiet，選一個共同 tau 與 G；
C、D 從 2.5 h 起，每輪固定 tau 更新 0<R[k]<2 與共同 G>0，再固定 R[k]、G 掃每場 tau；最多 20 輪。
```

```text
swarm_a_minute_features (derived；Phase 1；欄位節錄)
[
  {
    minute_time_us: 1715393640000000 (us),
    sym_h_nt: -518 (nT),
    sme_nt: 1.665e+3 (nT),
  },
  ...
]

storm_orbit_minute (derived；Phase 4；欄位節錄)
[
  {
    storm_id: S20240511T0214,
    minute_time_us: 1715393640000000 (us),
    h_orbit_nt: 1.580e+3 (nT),
    rho_l2_orbit_kg_m3: 4.290e-12 (kg/m^3),
    rho_msis_quiet_orbit_kg_m3: 1.689e-12 (kg/m^3),
    rho_msis_orbit_kg_m3: 3.322e-12 (kg/m^3),
  },
  ...
]

quiet_r (derived；Phase 3；欄位節錄)
[
  {
    storm_id: S20240511T0214,
    quiet_density_multiplier: 6.465e-1,
  },
  ...
]
```

```text
trial4_joint_fit_models (derived；`swarm_a_phase4_a_storm_tau.sqlite`；欄位節錄)
[
  {
    model: D_free_r_tau,
    gain_per_nt: 7.050e-4 (1/nT),
    event_equal_rmse_log_density: 1.099e-1,
    outer_iterations: 5,
  },
  ...
]

trial4_joint_fit_events (derived；`swarm_a_phase4_a_storm_tau.sqlite`；欄位節錄)
[
  {
    model: D_free_r_tau,
    storm_id: S20240511T0214,
    r_rq: 6.455e-1,
    r_fit: 6.212e-1,
    tau_hours: 3.000e+0 (h),
    tau_within_1pct_low_hours: 2.750e+0 (h),
    tau_within_1pct_high_hours: 3.250e+0 (h),
  },
  ...
]
```

`1715393640000000` 是 2024-05-11T02:14:00Z 的 `t0` 分鐘，也就是該場 SYM-H 最低的分鐘，不是磁暴開始的時刻。所有對數使用自然對數；SQLite 的 `log()` 不參與此擬合。A 固定 `R_quiet[k]` 並選一個共同 tau（4.75 h），B 只自由 `R_mB[k]`，C 只自由 `tau_mC[k]`，D 同時自由 `R_4A[k]`、`tau_4A[k]`。D 的 25 場 `tau_4A[k]` 都在 3.00–10.00 h，沒有到 15 h 搜尋上界。

#### [P4.2] 模型 D 參數 + Phase 4 一圈平均 -> Phase 4 A SQLite [done]

```text
prep_trial4_joint_prediction.py -> main()

讀取 P4.1 的模型 D parameter tables；每場按保存的 r_fit、tau_hours 與 gain_per_nt 重建
rho_4A = rho_quiet * R_4A[k] * exp(G_4A * H_4A)。
寫入新 SQLite 前檢查 25 場、214912 個分鐘、0<R_4A[k]<2、0<=tau_4A[k]<=15、G_4A>0；
寫後檢查每場分鐘數、table key 與 PRAGMA integrity_check。來源 SQLite 全以 ro URI 開啟。
```

```text
trial4_joint_fit_events (derived；`swarm_a_phase4_a_storm_tau.sqlite`；欄位節錄)
[
  {
    storm_id: S20240511T0214,
    r_fit: 6.212e-1,
    tau_hours: 3.000e+0 (h),
  },
  ...
]

swarm_a_minute_features、storm_orbit_minute：同 P4.1 的列。
```

```text
trial4_joint_fit_minute (derived；欄位節錄)
[
  {
    storm_id: S20240511T0214,
    time_us: 1715393640000000 (us),
    h_orbit_nt: 1.735e+3 (nT),
    rho_l2_orbit_kg_m3: 4.290e-12 (kg/m^3),
    rho_msis_quiet_orbit_kg_m3: 1.689e-12 (kg/m^3),
    rho_trial4_joint_orbit_kg_m3: 3.564e-12 (kg/m^3),
    residual_log_density: 1.856e-1,
    r_fit: 6.212e-1,
    tau_hours: 3.000e+0 (h),
    gain_per_nt: 7.050e-4 (1/nT),
    algorithm_version: trial4_joint_fit_tau15_v1,
  },
  ...
]

trial4_25storm_overview (derived；欄位節錄)
[
  {
    storm_id: S20240511T0214,
    t0_time_us: 1715393640000000 (us),
    valid_minutes: 8654,
    r_fit: 6.212e-1,
    tau_hours: 3.000e+0 (h),
    trial4_joint_rmse_log_density: 1.934e-1,
    algorithm_version: trial4_joint_fit_tau15_v1,
  },
  ...
]
```

分鐘列的 `time_us` 延續 Phase 4 `storm_orbit_minute` 的分鐘 key。`h_orbit_nt` 是 `tau_4A[k]` = 3.00 h 的值，所以和 Phase 4 存的 4.75 h 值不同。`residual_log_density = ln(rho_l2_orbit / rho_4A)`；它是回溯模型殘差，不是獨立測試誤差。庫內另有 `trial4_joint_fit_metadata` 保存共同 `G_4A`、tau 格點與唯讀來源界線。

#### [P4.3] Phase 4 SQLite -> 分析總覽與圖 [done]

```text
prep_trial4_joint_prediction.py -> draw_examples(), draw_overview()

以 P4.2 同一組模型 D minute rows 寫 `trial4_25storm_overview` table。
兩場圖比較 L2、full-MSIS M0 與模型 D；25 場圖用相同三條曲線與 t0 垂線。
每 30 分鐘畫一點只影響顯示，不改 SQLite 或任何 estimator。
```

```text
trial4_joint_fit_minute (derived；欄位節錄)
[
  {
    storm_id: S20240511T0214,
    time_us: 1715393640000000 (us),
    rho_trial4_joint_orbit_kg_m3: 3.564e-12 (kg/m^3),
  },
  ...
]
```

```text
trial4_25storm_overview (derived；`swarm_a_phase4_a_storm_tau.sqlite`；欄位節錄)
[
  {
    storm_id: S20240511T0214,
    t0_time_us: 1715393640000000 (us),
    r_fit_over_r_rq: 9.624e-1,
    tau_hours: 3.000e+0 (h),
    trial4_joint_rmse_log_density: 1.934e-1,
  },
  ...
]

phases/phase4-a/figures/trial4_joint_fit_tau15_25storm_overview.png (figure)
```

圖是訓練資料的回溯檢查。參數用同場 L2 擬合，因此圖不能當成即時預報或獨立 25 場外測證據。

#### [P4.4] 固定模型 A -> 25 場 residual screen [done]

```text
prep_trial4_residual_panels.py -> main()

以固定模型 A 的 ln(L2 / 模型 A)（圖上寫 ln(L2 / M1)）計算每場平均、對 H 的 slope 與 correlation。
背景門檻為 |mean residual| >= ln(1.10)；形狀門檻為 |correlation| >= 0.30。
```

```text
swarm_a_minute_features、storm_orbit_minute、quiet_r：同 P4.1 的列。

trial4_joint_fit_models (derived；`swarm_a_phase4_a_storm_tau.sqlite`；欄位節錄)
[
  {
    model: A_phase3_baseline,
    gain_per_nt: 7.035e-4 (1/nT),
    event_equal_rmse_log_density: 2.050e-1,
  },
  ...
]
```

```text
trial4_25storm_residual_screen (derived；`swarm_a_phase4_a_storm_tau.sqlite`；欄位節錄)
[
  {
    storm_id: S20240511T0214,
    valid_minutes: 8654,
    mean_residual_ln: -3.890e-2,
    geometric_l2_over_m1: 9.618e-1,
    residual_slope_per_nt: -8.840e-5 (1/nT),
    residual_h_correlation: -2.648e-1,
    screening_flags: none,
  },
  ...
]
```

#### [P4.5] L2 + M0 + 模型 A + 模型 D -> 四曲線總覽圖 [done]

```text
prep_phase4_model_comparison.py -> main()

以 {storm_id, time_us} 對齊 L2、M0、模型 A 與模型 D 的一圈平均密度。模型 A 由 P4.1 的參數與 Phase 4 一圈平均重算。
每 30 分鐘畫一點只影響顯示，不改 SQLite 或任何 estimator。L2 是誤差計算的觀測參考；M0 使用實際 ap 回溯計算，不是 Forecast。
```

```text
swarm_a_minute_features、storm_orbit_minute、quiet_r：同 P4.1 的列；trial4_joint_fit_models：同 P4.4 的列。

trial4_joint_fit_minute (derived；`swarm_a_phase4_a_storm_tau.sqlite`；欄位節錄)
[
  {
    storm_id: S20240511T0214,
    time_us: 1715393640000000 (us),
    rho_trial4_joint_orbit_kg_m3: 3.564e-12 (kg/m^3),
  },
  ...
]
```

```text
phases/phase4-a/figures/phase4_model_comparison_25storm.png (figure)

25 event panels; each panel shows L2 observation, M0 full-MSIS, model A, and model D.
```

圖是同一批訓練資料的回溯比較。模型 A 到模型 D 的差異顯示 Phase 4 的模型變動；它不建立外測、Forecast 或物理因果主張。
