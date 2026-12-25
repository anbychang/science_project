# Phase 1 三年 SQLite 交接規格

狀態：[done]。三年只交付一張正式分鐘表，Phase 2 不再連接獨立 environment 庫。三年 Phase 2 的軌道窗口直接用分鐘相位計算。

## 檔案與鍵

| 用途 | 檔案 | 表名 | 鍵 | 列／欄 |
| --- | --- | --- | --- | ---: |
| 唯一正式交付 | `swarm_a_analysis_minutes_2023_2026.sqlite` | `swarm_a_minute_features` | `minute_time_us` | 1,578,240／51 |

正式檔位於 `phases/phase1/data/sqlite/`，範圍為 UTC `[2023-07-01,2026-07-01)`。`minute_time_us` 是以 UTC Unix 微秒記錄的分鐘標籤。下游唯讀此庫，結果另存。

Phase 2 讀此分鐘表決定磁暴窗口。Phase 3 依窗口直接讀此表的分鐘位置、太陽資料、SME 與配對密度。 [Phase 2 窗口規格](../../phase2/docs/sqlite_handoff.md)

## 分鐘表完整欄位

時間鍵、`usable` 與兩個樣本數為 INTEGER，frame 為 TEXT，其餘 REAL。

| 欄位 | 意義與單位 |
| --- | --- |
| `minute_time_us` | UTC 分鐘標籤，us |
| `pod_frame` | 原始 POD frame，ITRF |
| `x_m`, `y_m`, `z_m` | POD 位置，m |
| `vx_m_s`, `vy_m_s`, `vz_m_s` | POD 速度，m/s |
| `mean_frame` | mean frame 標記，GCRF |
| `mean_semi_major_axis_m` | mean 半長軸，m |
| `mean_eccentricity` | mean 離心率 |
| `mean_inclination_rad` | mean 傾角，rad |
| `mean_longitude_rad`, `mean_eccentric_longitude_rad`, `mean_true_longitude_rad` | 三種軌道經度，rad |
| `mean_equinoctial_ex`, `mean_equinoctial_ey`, `mean_equinoctial_hx`, `mean_equinoctial_hy` | equinoctial 元素 |
| `mean_keplerian_period_s` | 軌道週期，s |
| `mean_keplerian_mean_motion_rad_s` | 平均角速度，rad/s |
| `mean_argument_of_perigee_rad`, `mean_raan_rad` | 近地點幅角、升交點赤經，rad |
| `mean_anomaly_rad`, `mean_eccentric_anomaly_rad`, `mean_true_anomaly_rad` | 三種近點角，rad |
| `mean_x_m`, `mean_y_m`, `mean_z_m` | mean 位置，m |
| `mean_vx_m_s`, `mean_vy_m_s`, `mean_vz_m_s` | mean 速度，m/s |
| `u_rad` | wrapped 軌道相位，rad |
| `usable` | mean 計算有效標記，0／1 |
| `sym_h_nt`, `ae_nt`, `sme_nt` | 三種分鐘地磁指標，nT |
| `f107_sfu`, `f107a_sfu`, `f107a_last81_sfu` | 既有背景太陽活動資料，sfu |
| `ap_daily`, `ap_now`, `ap_3h`, `ap_6h`, `ap_9h`, `ap_12_to_33h_avg`, `ap_36_to_57h_avg` | 既有背景 Ap 資料 |
| `rho_l2_kg_m3` | 成功與模型配對的觀測分鐘平均，kg/m^3 |
| `rho_msis_kg_m3` | 同組配對的模型分鐘平均，kg/m^3 |
| `l2_sample_count` | 有效原生觀測數，0 至 2 |
| `paired_sample_count` | 有效模型配對數，0 至觀測數 |

保留的軌道、地磁及背景天氣欄位沿用原計算定義。背景 Ap 欄是原有當期槽／當日值；MSIS 仍用完成槽／前日慣例，不能把背景 Ap 欄直接當成模型驅動。

現行程式已改正這一點，下次重建分鐘表時生效：7 個 Ap 欄改存 MSIS 在分鐘起點 `m` 用的值，由 GFZ ap 依同一規則計算。每天有 8 個 3 小時格起點的分鐘，`m−30秒` 那筆樣本用的是前一組 Ap，其他分鐘的兩筆樣本與表中的值相同。另加 `sme_station_count`，共 52 欄。

## 各欄的時間窗

同一列的 `minute_time_us` 對所有欄位是同一個標籤，但各欄取樣的時間窗不同。最大差距是 30 秒，相對約 94 分鐘的軌道週期很小。

| 欄位 | 時間窗 |
| --- | --- |
| POD 與 mean 欄位 | `[m, m+60秒)` 內第一筆 POD 時刻 |
| `rho_l2_kg_m3`, `rho_msis_kg_m3` 與兩個樣本數 | `[m−30秒, m+30秒)` 內成功配對的樣本平均 |
| `sym_h_nt`, `ae_nt`, `sme_nt` | 分鐘起點 `m` |
| F10.7 與背景 Ap 欄位 | `m` 所在的 3 小時格；日值取 `m` 所在 UTC 日或前一日，定義見 [Phase 0 契約](../../phase0/README.md#phase-1-對接契約) |

## 密度只有一種觀測定義

先在原生觀測時刻與位置計算 MSIS，再於 `[t−30秒,t+30秒)` 以成功配對的同組樣本各自平均。`rho_l2_kg_m3` 不再表示挑出的一筆；不保留 `rho_l2_orbitmean_kg_m3`。`latitude_deg`、`longitude_deg`、`altitude_m` 原本屬於被挑出的密度樣本，不能代表平均值，因此移除。

缺配對時兩個密度為 NULL、配對數 0，不退回單筆密度補值。三年共有 6,061 個這類分鐘，列仍保留。SME 缺值 79,045 分鐘，亦保留 NULL。Ap 起始歷史不足不補值，三年邊界不跨範圍取樣。

已知的邊界缺口：

- 2023-07-01 00:00 至 2023-07-03 12:00 UTC 有 3,600 分鐘有 L2 觀測但沒有配對。GFZ ap 從 2023-07-01 開始，MSIS 需要前 57 小時的 Ap 歷史。這段時間在第一場磁暴窗口（2023-08-03 開始）之前，不補下載。
- 第一分鐘 2023-07-01 00:00 只用到 `[00:00, 00:00:30)` 的半個密度窗。
- POD 最後一筆是 2026-06-30 23:59:32 UTC，最後一分鐘只有 4 筆 POD。

## Metadata 與使用

分鐘庫另有 `feature_metadata(name,value)`，記錄合併方法 `phase1_unified_paired_minutes_3y_v2`、模型方法與來源指紋。它不是第二張特徵表。

```sql
SELECT minute_time_us, usable, mean_semi_major_axis_m,
       sme_nt, rho_l2_kg_m3, rho_msis_kg_m3, paired_sample_count
FROM swarm_a_minute_features
WHERE minute_time_us >= 1715385600000000
  AND minute_time_us < 1715386200000000
ORDER BY minute_time_us;
```

下游讀分鐘表前，先呼叫 [`check_minute_use`](../code/minute_limits.py)，傳入要用的欄位與時間範圍。用到下列不理想的值時，它會報錯：

| 限制名稱 | 欄位 | 時間 | 原因 |
| --- | --- | --- | --- |
| `ap_not_msis_input` | 7 個 Ap 欄 | 三年 | 不是 MSIS 用的 Ap；分鐘表重建後才可用 |
| `ae_real_time` | `ae_nt` | 三年 | 京都即時速報值 |
| `sme_few_stations` | `sme_nt` | 2026-04-30 起 | 測站不足，2026-05-07 02:35 以後沒有資料 |
| `mean_short_period` | `mean_*` | 三年 | 約 60 m 的短週期殘差，要先做軌道平均 |

讀者確認自己的用法不受影響時，才可在 `allowed` 傳入限制名稱，並在程式寫明理由。Phase 3 與 Phase 4 讀整段 SME 時允許 `sme_few_stations`：SME 濾波只往後算，所有磁暴窗口都在 2026-04-30 前結束。

內部重建使用 `swarm_a_mean_features_2023_2026.sqlite` 的 `swarm_a_mean_features`。此表有 9,469,438 列、34 欄，時間鍵 `time_us` 沿用原始 POD 時刻。

[執行方式](../README.md)、[現行血緣](lineage/analysis_minutes.md)、[合併驗證](../reports/analysis_minutes_validation.md)。
