# Phase 0 SQLite 交接規格

狀態：[done]。本頁說明兩個 SQLite 每張表的欄位、單位、取樣時間與缺值規則。要寫程式讀這些表時，看這頁。檔案、範圍與使用限制見 [Phase 0 首頁](README.md)。

## 檔案與鍵

正式交付之一是[原始庫](data/sqlite/swarm_a_raw_2014_2026.sqlite)。

| 資料表 | 鍵 | 粒度 |
| --- | --- | --- |
| `swarm_a_states` | `time_us` | 位置與速度，約每 10 秒一列 |
| `space_weather` | `time_us` | 每個 3 小時格一列 |
| `geomagnetic` | `time_us` | 每分鐘一列 |
| `swarm_a_density` | `time_us` | 密度觀測，約每 30 秒一列 |

另一份正式交付是[驅動庫](data/sqlite/swarm_a_drivers_2014_2026.sqlite)。

| 資料表 | 鍵 | 粒度 |
| --- | --- | --- |
| `supermag_sme` | `time_us` | 每分鐘一列 |
| `gfz_ap` | `time_us` | 每個 3 小時格一列 |
| `solar_daily` | `time_us` | 每個 UTC 日一列 |
| `driver_metadata` | `name` | 每項建庫資訊一列 |

`time_us` 是 UTC Unix 微秒。範圍從 UTC 2014-07-01 起，到 `LAST_DAY` 的隔天前（`LAST_DAY` 在 [project_range.py](code/data/project_range.py) 設定）。ESA 缺 2020-10-19 至 2020-10-28 的 POD 與 2020-10-18 至 2020-10-29 的 DNSAPOD，這些日子沒有 row。`gfz_ap` 和 `solar_daily` 另含前 3 天。完整型別與約束見 [prep_raw_database_schema.py](code/data/database/prep_raw_database_schema.py)。

## 各表內容

| 資料表 | 取樣與值 | 缺值規則 |
| --- | --- | --- |
| `swarm_a_states` | 原始 POD 時刻，約 10 s；ITRF `x_m, y_m, z_m` 為 m，`vx_m_s, vy_m_s, vz_m_s` 為 m/s | 七欄皆非 NULL；未提供觀測時不產生 row |
| `space_weather` | UTC 00／03／06／09／12／15／18／21 時；F10.7 三欄為 sfu；Ap 七欄為來源指數 | 只有 `f107a_last81_sfu` 可為 NULL；缺 driver 不補值 |
| `geomagnetic` | UTC 分鐘起點；`sym_h_nt, ae_nt` 為 nT；兩個 `*_version` 保留來源版本 | 各指數可獨立為 NULL；99999 不作觀測值 |
| `swarm_a_density` | 原始 DNSAPOD 時刻，約 30 s；經緯度為 deg，高度為 m，兩種密度為 kg/m^3 | 兩種密度可各自為 NULL，但至少一種有效 |
| `supermag_sme` | UTC 分鐘起點；`sme_nt` 為 nT；`sme_station_count` 為該分鐘的測站數 | SuperMAG 填值（999999 且 0 站）與 CDPP 填值（-1e31）的 `sme_nt` 存 NULL。從 2026-04-30 起 SME 來自 CDPP，`sme_station_count` 都是 NULL |
| `gfz_ap` | GFZ definitive ap 的 3 小時格起點；`ap` 為來源指數 | 只收 `def` 狀態；非 `def` 時建庫失敗 |
| `solar_daily` | UTC 日起點；`f107_obs_sfu` 為當日 `F10.7_OBS`，`f107_obs_center81_sfu` 為當日 `F10.7_OBS_CENTER81` | 只收 `OBS`、`INT`；其他類型不產生 row |

### driver_metadata

驅動庫另有 `driver_metadata(name, value)`，共 8 列。`value` 都是文字。原始庫沒有 metadata 表。

| `name` | 定義 |
| --- | --- |
| `method_version` | 建庫方法，值為 `phase0_model_drivers_v1`；Phase 1 用它核對輸入 |
| `start_time_us`, `stop_time_us` | 正式範圍 `[2014-07-01, LAST_DAY 的隔天)`，UTC Unix 微秒；不含 `gfz_ap` 與 `solar_daily` 多收的前 3 天。Phase 1 從這兩列讀自己的範圍 |
| `sme_cdpp_first_day` | SME 改用 CDPP 的第一天，值為 `2026-04-30` |
| `sme_manifest_sha256`, `sme_cdpp_manifest_sha256` | SuperMAG 與 CDPP SME 日檔清單的指紋（SHA-256） |
| `gfz_ap_sha256`, `solar_sha256` | GFZ ap 原始檔、`SW-All.csv` 的指紋 |

## 每個欄位的意思

欄名的組成方式見[命名規則](../../docs/writing_style.md#變數怎麼命名怎麼定義)。這裡的值都直接取自來源，Phase 0 沒有擬合任何變數。

| 欄位 | 意思 | 單位 | 容易誤解的地方 |
| --- | --- | --- | --- |
| `x_m`, `y_m`, `z_m` | 衛星位置，取自官方精密軌道（POD） | m | 座標系隨地球轉動（ITRF） |
| `vx_m_s`, `vy_m_s`, `vz_m_s` | 衛星速度，取自 POD | m/s | 同上 |
| `latitude_deg`, `longitude_deg`, `altitude_m` | 密度觀測當下的緯度、經度、高度 | deg、deg、m | 角度是度，不是 rad |
| `rho_l2_kg_m3` | 衛星觀測的大氣密度。`l2` 是官方產品等級（Level 2） | kg/m^3 | 由衛星資料反推的官方產品，不是直接量到的 |
| `rho_l2_orbitmean_kg_m3` | 同一產品提供的整圈軌道平均密度 | kg/m^3 | 不是本專案自己算的平均 |
| `sym_h_nt` | SYM-H 指數。磁暴越強，數值越低 | nT | 負值才是強磁暴 |
| `ae_nt` | AE 指數，極光區的地磁活動。數值越大，活動越強 | nT | 與 `sme_nt` 的測站不同，不可互換 |
| `sme_nt` | SME 指數，SuperMAG 用較多測站算出的極光區地磁活動。從 2026-04-30 起取自 CDPP 鏡像 | nT | 測站太少時不可靠，要看 `sme_station_count` |
| `sme_station_count` | 算出該分鐘 SME 的測站數 | 個 | 少於 50 個時，SME 不可靠；只有 1 個時，SME 一定是 0。CDPP 段是 NULL，表示來源沒有測站數，不表示 0 站 |
| `sym_h_version`, `ae_version` | 京都 WDC 的版本碼。十位數 0、1、2 分別是即時、暫定、最終 | 無 | 現有資料沒有最終值 |
| `ap` | GFZ 每 3 小時一個的全球地磁活動指數 | 無 | 名稱沒有單位字尾 |
| `ap_*` | CelesTrak 的 Ap。取哪一格或哪一日見[下節](#天氣欄位取哪一天的值) | 無 | 不是 MSIS 實際用的 ap；MSIS 用 `gfz_ap` |
| `f107_*` | F10.7，太陽 10.7 公分電波強度，代表太陽活動 | sfu | `f107` 是單日值，`f107a` 和 `center81` 是 81 天平均 |
| `f107_data_type` | F10.7 的來源標記：`OBS` 是觀測，`INT` 是內插 | 無 | 在 `space_weather` 是前一日的標記，在 `solar_daily` 是當日的標記 |

## 天氣欄位取哪一天的值

`space_weather` 每 3 小時一列。各欄取值的時間不同：

| 欄位 | 取哪個值 |
| --- | --- |
| `f107_sfu` | 前一日的 `F10.7_OBS` |
| `f107_data_type` | 前一日的來源標記，包含 `OBS` 與 `INT`（內插值） |
| `f107a_sfu` | 當日的 `F10.7_OBS_CENTER81`，以當天為中心的 81 天平均 |
| `f107a_last81_sfu` | 當日的 `F10.7_OBS_LAST81`，往前的 81 天平均 |
| `ap_daily` | 當日的來源平均 |
| `ap_now` | 目前所在的 3 小時格 |
| `ap_3h`, `ap_6h`, `ap_9h` | 往前 3、6、9 小時的格 |
| `ap_12_to_33h_avg`, `ap_36_to_57h_avg` | 往前 12 至 33 小時、36 至 57 小時的平均 |

## 共用計算

- **座標轉換**：`itrf_states_to_gcrf([state, ...])` 把隨地球轉動的座標（ITRF）換成不隨地球轉動的座標。`state` 的格式是 `{time, frame, position_m, velocity_m_s}`，輸入須為 `frame=ITRF`，時間為 UTC datetime。
- **座標標籤**：實際轉換由 Astropy 做 ITRS→GCRS。輸出沿用 `GCRF` 標籤給 Orekit 使用，不表示兩個座標系完全相同。
- **角度單位**：DNSAPOD 的經緯度保留 deg。新的物理計算在呼叫邊界轉成 rad。
- **模型密度**：Phase 1 與 Phase 3 都用 `calc_msis_density.py`。
