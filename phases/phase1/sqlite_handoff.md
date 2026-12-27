# Phase 1 SQLite 交接規格

狀態：[done]。本頁說明分鐘表每個欄位的意義、單位、取樣時間與限制。要寫程式讀這張表時，看這頁。

## 檔案與鍵

正式交付為[分鐘庫](data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite)。

| 資料表 | 鍵 | 粒度 |
| --- | --- | --- |
| `swarm_a_minute_features` | `minute_time_us` | 每分鐘一列。2026-12-27 重建：6,444,000 列、46 欄，範圍 [2014-07-01, 2026-10-01) |
| `feature_metadata` | `name` | 每項建庫資訊一列 |

[十秒平均軌道庫](data/sqlite/swarm_a_mean_features_2014_2026.sqlite)供本階段重建。

| 資料表 | 鍵 | 粒度 |
| --- | --- | --- |
| `swarm_a_mean_features` | `time_us` | 每筆十秒軌道狀態一列 |

- 正式分鐘表範圍與 Phase 0 相同：UTC `[2014-07-01, LAST_DAY 的隔天)`。建庫時從 Phase 0 驅動庫的 `start_time_us`、`stop_time_us` 讀取。
- Phase 2–6 只讀 `[2023-07-01, 2026-07-01)` 的列：`WHERE minute_time_us >= START_US AND minute_time_us < STOP_US`。Phase 7 讀這三年以外的列。
- `minute_time_us` 是分鐘的標籤，格式為 UTC Unix 微秒。它不是觀測發生的精確時刻。
- 下游唯讀此庫，結果另存。Phase 2 用它決定磁暴窗口；Phase 3 用它的位置、太陽資料、SME、ap、SYM-H 與觀測密度；Phase 4 用它的 SME 與觀測密度。窗口的定義見 [Phase 2 交接規格](../phase2/sqlite_handoff.md)。

## 分鐘表完整欄位

共 46 欄。時間鍵、`usable`、`sme_station_count` 與兩個樣本數為 INTEGER，兩個 frame 欄為 TEXT，其餘為 REAL。`mean_*` 是平均軌道根數，意思是扣除部分週期變化後的軌道。

| 欄位 | 意義與單位 |
| --- | --- |
| `minute_time_us` | UTC 分鐘標籤，us |
| `pod_frame` | 原始 POD frame，ITRF |
| `x_m`, `y_m`, `z_m` | POD 位置，m |
| `vx_m_s`, `vy_m_s`, `vz_m_s` | POD 速度，m/s |
| `mean_frame` | mean frame 標記，GCRF |
| `mean_semi_major_axis_m` | 修正半長軸：扣除短週期攝動後的半長軸，m。正式名稱是平均半長軸（mean semi-major axis） |
| `mean_eccentricity` | mean 離心率 |
| `mean_inclination_rad` | mean 傾角，rad |
| `mean_longitude_rad`, `mean_eccentric_longitude_rad`, `mean_true_longitude_rad` | 三種軌道經度，rad。算法是升交點赤經＋近地點幅角，再分別加平近點角、偏近點角、真近點角 |
| `mean_equinoctial_ex`, `mean_equinoctial_ey`, `mean_equinoctial_hx`, `mean_equinoctial_hy` | 用來代替離心率與傾角的 4 個無單位元素，在近圓軌道較穩定，見下方公式 |
| `mean_keplerian_period_s` | 軌道週期，s |
| `mean_keplerian_mean_motion_rad_s` | 平均角速度，rad/s |
| `mean_argument_of_perigee_rad`, `mean_raan_rad` | 近地點幅角、升交點赤經，rad |
| `mean_anomaly_rad`, `mean_eccentric_anomaly_rad`, `mean_true_anomaly_rad` | 三種近點角，rad |
| `mean_x_m`, `mean_y_m`, `mean_z_m` | mean 位置，m |
| `mean_vx_m_s`, `mean_vy_m_s`, `mean_vz_m_s` | mean 速度，m/s |
| `u_rad` | 軌道相位，衛星在一圈中的位置，0 至 2π，rad。`u_rad = (mean_argument_of_perigee_rad + mean_anomaly_rad) mod 2π` |
| `usable` | mean 計算有效標記，0／1 |
| `sym_h_nt`, `ae_nt`, `sme_nt` | 三種分鐘地磁指標，nT |
| `f107_sfu`, `f107a_sfu`, `f107a_last81_sfu` | 太陽活動指標 F10.7 與其 81 天平均，sfu |
| `ap_now` | 分鐘所在 3 小時格的 ap，不是 MSIS 用的 ap，見下方說明 |
| `sme_station_count` | SME 的測站數；從 2026-04-30 起 SME 來自 CDPP，此欄為 NULL |
| `rho_l2_kg_m3` | 成功與模型配對的觀測分鐘平均，kg/m^3 |
| `rho_msis_kg_m3` | 同組配對的模型分鐘平均，kg/m^3 |
| `l2_sample_count` | 有效原生觀測數，0 至 2 |
| `paired_sample_count` | 有效模型配對數，0 至觀測數 |

### 容易混淆的名稱

欄名的組成方式見[命名規則](../../docs/writing_style.md#變數怎麼命名怎麼定義)。

- **`x_m` 與 `mean_x_m`**：`x_m` 是衛星實際位置，座標系是 ITRF。`mean_x_m` 是平均軌道上的位置，座標系是 GCRF。兩者不可相減。
- **`mean_` 不是時間平均**：它是用 Brouwer-Lyddane 方法，從單一時刻的狀態換算出的平均軌道。
- **`mean_longitude_rad` 不是地理經度**：它是軌道上的角度。
- **`rho_l2_kg_m3` 與 `rho_msis_kg_m3`**：前者是觀測，後者是 MSIS 模型用實際 ap 算出的密度。後者不是平靜密度；平靜密度是 [Phase 3 的 `rho_msis_quiet_kg_m3`](../phase3/sqlite_handoff.md)。
- **`l2_sample_count` 與 `paired_sample_count`**：前者只數觀測，後者只數觀測和模型都有值的樣本。

4 個 equinoctial 元素的公式如下。`e` 是離心率，`i` 是傾角，`w` 是近地點幅角，`W` 是升交點赤經：

```text
mean_equinoctial_ex = e * cos(w + W)
mean_equinoctial_ey = e * sin(w + W)
mean_equinoctial_hx = tan(i / 2) * cos(W)
mean_equinoctial_hy = tan(i / 2) * sin(W)
```

### `ap_now` 怎麼用

ap 是全球地磁活動指數，每 3 小時一個值。`ap_now` 是分鐘所在 3 小時格的值。以 11:30 為例，`ap_now` 是 09:00–12:00 的值。

- **判斷當時平不平靜，用 `ap_now`。** Phase 3 就是這樣用。
- **不能把 `ap_now` 當成 MSIS 的輸入。** 建表時，MSIS 直接從 Phase 0 的 `gfz_ap` 取值，而且只用已經完成的格：11:30 從 06:00–09:00 開始往回取，日平均用前一日。

2026-12-22 的舊三年表另有 6 個往回取的 ap 欄。Phase 2–4 只用 `ap_now`，所以 2026-12-27 重建時拿掉這 6 欄，另加 `sme_station_count`。需要時可以從 Phase 0 重算。從 2026-04-30 起 SME 來自 CDPP，`sme_station_count` 是 NULL，表示來源沒有測站數。

## 各欄的時間窗

`t` 是分鐘起點，也就是 `minute_time_us`。同一列的 `minute_time_us` 對所有欄位是同一個標籤，但各欄取樣的時間窗不同。最大差距是 30 秒，相對約 94 分鐘的軌道週期很小。

| 欄位 | 時間窗 |
| --- | --- |
| POD 與 mean 欄位 | `[t, t+60秒)` 內第一筆 POD 時刻 |
| `rho_l2_kg_m3`, `rho_msis_kg_m3` 與兩個樣本數 | `[t−30秒,t+30秒)` 內成功配對的樣本平均 |
| `sym_h_nt`, `ae_nt`, `sme_nt` | 分鐘起點 `t` |
| F10.7 與背景 Ap 欄位 | `t` 所在的 3 小時格；日值取 `t` 所在 UTC 日或前一日，定義見 [Phase 0 交接規格](../phase0/sqlite_handoff.md#天氣欄位取哪一天的值) |

## 密度只有一種觀測定義

密度的算法是先算模型，再平均：

1. 在每筆密度觀測的原始時刻與位置計算 MSIS。
2. 取 `[t−30秒,t+30秒)` 內觀測和模型都有值的樣本，各自平均。

因為是平均值，不再保留單筆樣本的 `latitude_deg`、`longitude_deg`、`altitude_m`，也不保留 `rho_l2_orbitmean_kg_m3`。

缺值規則（2026-12-27 重建的表）：

| 情況 | 全表分鐘 | 三年內分鐘 | 處理 |
| --- | ---: | ---: | --- |
| 沒有成功配對 | 44,616 | 2,461 | 兩個密度為 NULL，配對數 0；不用單筆密度代替 |
| 沒有 SME | 0 | 0 | `sme_nt` 為 NULL |

全表 6,444,000 分鐘中，6,399,384 分鐘有配對密度，6,429,601 分鐘 `usable = 1`。舊三年表沒有配對的是 6,061 分鐘，沒有 SME 的是 79,045 分鐘（2026-05-07 以後）；現在這段 SME 來自 CDPP。

Ap 起始歷史不足時不補值，範圍邊界不跨範圍取樣。

和舊三年表比較的邊界變化：

- 舊表 2023-07-01 00:00 至 2023-07-03 12:00 UTC 有 3,600 分鐘有 L2 觀測但沒有配對，因為建表時的 GFZ ap 從 2023-07-01 才開始。新表從 2014-07-01 開始，這 3,600 分鐘都有配對。2023-07-01 00:00 也多配對了 2023-06-30 23:59:30 的樣本。這段時間在第一場磁暴窗口（2023-08-03 開始）之前，不影響磁暴。
- 三年最後一分鐘 2026-06-30 23:59 現在有 2026-07-01 POD 檔裡的 2 筆 POD（23:59:42、23:59:52），見 [Phase 0 血緣](../phase0/lineage.md#原始庫)。

## Metadata 與使用

分鐘庫另有 `feature_metadata(name,value)`，共 9 列。`value` 都是文字。它不是觀測資料。

| `name` | 定義 |
| --- | --- |
| `method_version` | 合併方法，值為 `phase1_unified_paired_minutes_3y_v2`；下游用它核對輸入 |
| `model_method_version` | 計算模型密度與配對的方法，值為 `phase1_minute_environment_3y_v1` |
| `scope_utc` | 資料範圍，與 Phase 0 驅動庫的範圍相同；2026-12-27 為 `[2014-07-01,2026-10-01)` |
| `density_support` | 密度的時間窗與配對規則：分鐘前後 30 秒內的 L2 與 MSIS 配對 |
| `weather` | MSIS 天氣輸入的規則：已完成的 Ap 格、前一日的 daily Ap、當日為中心的 F10.7A、缺少的歷史不補 |
| `raw_sha256` | Phase 0 原始庫的指紋 |
| `drivers_sha256` | Phase 0 驅動庫的指紋 |
| `base_sha256` | 合併時使用的軌道與天氣分鐘庫的指紋 |
| `environment_sha256` | 合併時使用的 SME 與配對密度庫的指紋 |

查詢 10 分鐘資料的範例：

```sql
SELECT minute_time_us, usable, mean_semi_major_axis_m,
       sme_nt, rho_l2_kg_m3, rho_msis_kg_m3, paired_sample_count
FROM swarm_a_minute_features
WHERE minute_time_us >= 1715385600000000
  AND minute_time_us < 1715386200000000
ORDER BY minute_time_us;
```

### 使用前的檢查

下游讀分鐘表前，先呼叫 [`check_minute_use`](code/minute_limits.py)，傳入要用的欄位與時間範圍。用到下列不理想的值時，它會報錯：

| 限制名稱 | 欄位 | 時間 | 原因 |
| --- | --- | --- | --- |
| `ap_not_msis_input` | `ap_now`（程式另列出舊表的 6 個 ap 欄名） | 整張表 | 從目前的格開始取，不是 MSIS 用的 ap |
| `ae_real_time` | `ae_nt` | 整張表 | 京都即時速報值 |
| `sme_few_stations` | `sme_nt` | 2026-04-30 至 2026-07-01 | SuperMAG 在這段測站不足，2026-05-07 02:35 以後沒有資料。現在這段的值來自 CDPP，但三年鏈仍不使用這段 SME |
| `mean_short_period` | `mean_*` | 整張表 | 約 60 m 的短週期殘差，要先做軌道平均 |

讀者確認自己的用法不受影響時，才可在 `allowed` 傳入限制名稱，並在程式寫明理由。Phase 3 與 Phase 4 讀整段 SME 時允許 `sme_few_stations`：SME 記憶平均只用過去的值，所有磁暴窗口都在 2026-04-30 前結束。Phase 3 另外允許 `ap_not_msis_input`：它把 `ap_now` 當作目前 3 小時的觀測 ap，用來挑平靜期，不當作 MSIS 輸入。

### 重建用的十秒 mean

內部重建使用 `swarm_a_mean_features_2014_2026.sqlite` 的 `swarm_a_mean_features`。此表有 34 欄、38,577,598 列（2026-12-27 重建），時間鍵 `time_us` 沿用原始 POD 時刻。

[執行方式](README.md)、[現行血緣](lineage.md)、[Phase 1 報告](report.md)。
