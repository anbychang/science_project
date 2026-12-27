# Phase 0：原始來源到 SQLite

狀態：[done]。本頁列出每個原始檔變成哪張表，各附一筆實際資料。欄位意義見[交接規格](sqlite_handoff.md)，使用限制見 [Phase 0 首頁](README.md)。

讀法：每一節有三個區塊，依序是「來源 -> 表」、原始檔的樣子、SQLite 裡的樣子。

## 原始庫

SQLite 位於 `phases/phase0/data/sqlite/`，Phase 1 直接唯讀使用，沒有另一份 checkpoint copy：

| 範圍 | SQLite | UTC 範圍，終點不含 |
| --- | --- | --- |
| 2014-07-01 至 `LAST_DAY` | `swarm_a_raw_2014_2026.sqlite` | `[2014-07-01, LAST_DAY 的隔天)`；2026-12-27 為 `[2014-07-01, 2026-10-01)` |

下表是 2026-12-27 建庫的筆數（檔案 3.5 GB）。三年欄是擴大範圍前三年庫的筆數。

| 最終表 | 全範圍筆數 | 三年筆數（舊三年庫） |
| --- | ---: | ---: |
| `swarm_a_states` | 38,577,598 | 9,469,438 |
| `space_weather` | 35,800 | 8,768 |
| `geomagnetic` | 6,444,000 | 1,578,240 |
| `swarm_a_density` | 12,798,137 | 3,151,490 |

在 [2023-07-01, 2026-07-01) 內，新庫每一列都和舊三年庫相同。只有 `swarm_a_states` 多 2 列：2026-06-30 23:59:42 與 23:59:52。這 2 列存在 2026-07-01 的 POD 檔裡，舊建庫沒有讀這個檔。

範例取 2023-07-01 起的第一筆有效觀測，已對回原始檔與當時的三年庫。Output 列出全部欄位，浮點數只縮短顯示。`time_us` 是 UTC 觀測時刻的 Unix 微秒。缺口不補值。

#### [P0.A1] POD SP3 ZIP -> `swarm_a_states` [done]

```text
POD SP3 ZIP + manifest_swarm_a_pod.json -> swarm_a_states
```

```text
SW_OPER_SP3ACOM_2__20230630T235942_20230701T235942_0203.ZIP (raw；SP3 節錄；GPS；ITRF；P 為 km，V 為 dm/s)
*  2023 07 01 00 00 20.00000000
PL47  4150.4502306  -959.0360703  5372.3620504 999999.999999
VL47 58690.8177056-10941.8563443-47163.4826237 999999.999999
```

```text
swarm_a_states (raw；ITRF；完整欄位)
[
  {
    time_us: 1688169602000000 (us),
    x_m: 4.150e6 (m),
    y_m: -9.590e5 (m),
    z_m: 5.372e6 (m),
    vx_m_s: 5.869e3 (m/s),
    vy_m_s: -1.094e3 (m/s),
    vz_m_s: -4.716e3 (m/s)
  },
  ...
]
```

#### [P0.A2] SW-All.csv -> `space_weather` [done]

```text
SW-All.csv -> space_weather
```

```text
SW-All.csv (raw；前一日與當日；欄位節錄)
[
  {
    DATE: 2023-06-30,
    F10.7_OBS: 1.586e2 (sfu),
    F10.7_DATA_TYPE: OBS
  },
  {
    DATE: 2023-07-01,
    F10.7_OBS_CENTER81: 1.676e2 (sfu),
    AP1: 7.000e0,
    F10.7_DATA_TYPE: OBS
  }
]
```

```text
space_weather (raw；完整欄位)
[
  {
    time_us: 1688169600000000 (us),
    f107_sfu: 1.586e2 (sfu),
    f107a_sfu: 1.676e2 (sfu),
    f107a_last81_sfu: 1.574e2 (sfu),
    ap_daily: 4.000e0,
    ap_now: 7.000e0,
    ap_3h: 0.000e0,
    ap_6h: 2.000e0,
    ap_9h: 6.000e0,
    ap_12_to_33h_avg: 1.325e1,
    ap_36_to_57h_avg: 1.088e1,
    f107_data_type: OBS
  },
  ...
]
```

#### [P0.A3] SYM-H / AE CSV -> `geomagnetic` [done]

```text
SYM-H／AE CSV + manifest_geomagnetic.json -> geomagnetic
```

```text
sym_h_2023-01-01_2023-12-31.csv (raw；CSV 節錄；UTC，nT，來源版本)
2023-07-01T00:00:00Z,-14,10
ae_2023-01-01_2023-12-31.csv (raw；CSV 節錄；UTC，nT，來源版本)
2023-07-01T00:00:00Z,51,0
```

```text
geomagnetic (raw；完整欄位)
[
  {
    time_us: 1688169600000000 (us),
    sym_h_nt: -1.400e1 (nT),
    ae_nt: 5.100e1 (nT),
    sym_h_version: 10,
    ae_version: 0
  },
  ...
]
```

#### [P0.A4] DNSAPOD CDF ZIP -> `swarm_a_density` [done]

```text
DNSAPOD CDF ZIP + manifest_dnsapod_20140701_20260930.json -> swarm_a_density
```

```text
SW_OPER_DNSAPOD_2__20230701T000000_20230701T235930_0301.ZIP (raw；欄位節錄)
[
  {
    time: 2023-07-01T00:00:00Z (UTC),
    altitude: 4.913e5 (m),
    density: 4.401e-13 (kg/m^3)
  }
]
```

```text
swarm_a_density (raw；完整欄位)
[
  {
    time_us: 1688169600000000 (us),
    latitude_deg: 5.189e1 (deg),
    longitude_deg: -1.302e1 (deg),
    altitude_m: 4.913e5 (m),
    rho_l2_kg_m3: 4.401e-13 (kg/m^3),
    rho_l2_orbitmean_kg_m3: 5.422e-13 (kg/m^3)
  },
  ...
]
```

## 驅動庫

驅動庫位於 `phases/phase0/data/sqlite/swarm_a_drivers_2014_2026.sqlite`，Phase 1 直接唯讀使用，沒有 checkpoint copy。

`gfz_ap` 與 `solar_daily` 從範圍前 3 天（2014-06-28）開始。MSIS 需要前幾天的 ap，也需要前一日的 F10.7。

下表是 2026-12-27 建庫的筆數。三年欄是擴大範圍前三年庫的筆數（範圍前 3 天當時是 2023-06-28）。

| 最終表 | 全範圍筆數 | 三年筆數（舊三年庫） |
| --- | ---: | ---: |
| `supermag_sme` | 6,444,000（2026-04-30 至 2026-09-30 的 221,760 分鐘來自 CDPP，`sme_station_count` 為 NULL） | 1,578,240（`sme_nt` 非 NULL 1,499,195） |
| `gfz_ap` | 35,824 | 8,792（範圍內 8,768，加上前 3 天的 24 格） |
| `solar_daily` | 4,478 | 1,099（`OBS` 1,095，`INT` 4） |

在 [2023-07-01, 2026-07-01) 內，驅動表和舊驅動庫相同。舊庫範圍前 3 天（2023-06-28 至 06-30）的列在新範圍內，新庫也有。

#### [P0.B1] SME 日檔 -> `supermag_sme` [done]

```text
SME_YYYYMMDD.csv + manifest_sme.json -> supermag_sme（2026-04-29 以前，SuperMAG）
sme_cdpp/SME_YYYYMMDD.csv + manifest_sme_cdpp.json -> supermag_sme（從 2026-04-30 起，CDPP）
```

```text
SME_20230701.csv (raw；UTC；欄位節錄)
[
  {
    tval: 1688169600 (s),
    SME: 7.471e1 (nT),
    SMEnum: 121
  },
  ...
]
```

```text
supermag_sme (raw；完整欄位)
[
  {
    time_us: 1688169600000000 (us),
    sme_nt: 7.471e1 (nT),
    sme_station_count: 121
  },
  ...
]
```

`time_us` 是 2023-07-01T00:00:00Z 的分鐘起點。

從 2026-04-30 起，SME 讀 CDPP 日檔。CDPP 檔沒有標頭，每行是 UTC 時間與 SME，沒有測站數，所以寫入的 `sme_station_count` 是 NULL。原始檔節錄如下：

```text
sme_cdpp/SME_20260430.csv (raw；UTC；欄位節錄)
[
  {
    time: 2026-04-30T00:00:00.000Z (UTC),
    sme: 1.645e2 (nT)
  },
  ...
]
```

#### [P0.B2] GFZ ap JSON -> `gfz_ap` [done]

```text
gfz_ap_2014-06-28_2026-09-30.json -> gfz_ap
```

```text
gfz_ap_2014-06-28_2026-09-30.json (raw；UTC；欄位節錄)
{
  datetime: [
    ...,
    "2023-07-01T00:00:00Z",
    ...
  ],
  ap: [
    ...,
    7.000e0,
    ...
  ],
  status: [
    ...,
    "def",
    ...
  ]
}
```

```text
gfz_ap (raw；完整欄位)
[
  ...,
  {
    time_us: 1688169600000000 (us),
    ap: 7.000e0
  },
  ...
]
```

`time_us` 是 2023-07-01T00:00:00Z 的 3 小時格起點。

#### [P0.B3] SW-All.csv -> `solar_daily` [done]

```text
SW-All.csv -> solar_daily
```

```text
SW-All.csv (raw；UTC day；欄位節錄)
[
  {
    DATE: 2023-08-02,
    F10.7_OBS: 1.729e2 (sfu),
    F10.7_DATA_TYPE: OBS,
    F10.7_OBS_CENTER81: 1.626e2 (sfu)
  },
  ...
]
```

```text
solar_daily (raw；完整欄位)
[
  {
    time_us: 1690934400000000 (us),
    f107_obs_sfu: 1.729e2 (sfu),
    f107_obs_center81_sfu: 1.626e2 (sfu),
    f107_data_type: OBS
  },
  ...
]
```

`time_us` 是 2023-08-02T00:00:00Z 的日起點。
