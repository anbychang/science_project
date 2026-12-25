# Phase 0：固定資料與 Phase 1 對接

狀態：[done]。Phase 0 的資料、schema、來源篩選與共用計算介面已固定；後續變更須由 Anby 明確要求；變更後用同一檔名重建並取代舊檔。2026-12-24 依 Anby 要求新增驅動庫；原始四表庫未改。

```text
POD SP3 ZIP + manifest       -> swarm_a_states
SW-All.csv                   -> space_weather
SYM-H / AE CSV + manifest    -> geomagnetic
DNSAPOD CDF ZIP + manifest   -> swarm_a_density

SME 日檔 + manifest -> supermag_sme
GFZ ap JSON         -> gfz_ap
SW-All.csv          -> solar_daily

swarm_a_states -> Phase 1 原始 10 秒 mean
mean + 其餘三張 raw 表 -> Phase 1 一分鐘 feature
```

- [三年資料血緣](docs/lineage/raw_sources_to_sqlite.md)列出原始來源與四張交付表。
- [Graphify 互動圖](graphify-out/graph.html)、[圖資料](graphify-out/graph.json)、[圖報告](graphify-out/GRAPH_REPORT.md)：位於 `phases/phase0/graphify-out/`，用於導覽。
- [Phase 1 執行計畫](../phase1/docs/plans/phase_1_execution_plan.md)。

## Phase 1 對接契約

本工作區交付兩份三年 SQLite。後續 Phase 只讀這兩份庫，不直接讀 `data/raw/`。

| SQLite | 內容 | UTC 範圍，終點不含 |
| --- | --- | --- |
| `swarm_a_raw_2023_2026.sqlite` | 軌道、天氣、地磁、密度四表 | `[2023-07-01, 2026-07-01)` |
| `swarm_a_drivers_2023_2026.sqlite` | MSIS 與 SME 用的三張來源表及 `driver_metadata` | SME 同上；`gfz_ap`、`solar_daily` 另含範圍前 3 天 |

四表皆以 `time_us` 為主鍵；它是 UTC Unix epoch 微秒。完整欄位、型別與 NULL 約束以 [prep_raw_database_schema.py](code/data/database/prep_raw_database_schema.py) 為準；[共用 lineage](docs/lineage/raw_sources_to_sqlite.md) 列出完整 Output 範例。

| table | 取樣與值 | 缺值規則 |
| --- | --- | --- |
| `swarm_a_states` | 原始 POD 時刻，約 10 s；ITRF `x_m, y_m, z_m` 為 m，`vx_m_s, vy_m_s, vz_m_s` 為 m/s | 七欄皆非 NULL；未提供觀測時不產生 row |
| `space_weather` | UTC 00／03／06／09／12／15／18／21 時；F10.7 三欄為 sfu；Ap 七欄為來源指數 | 只有 `f107a_last81_sfu` 可為 NULL；缺 driver 不補值 |
| `geomagnetic` | UTC 分鐘起點；`sym_h_nt, ae_nt` 為 nT；兩個 `*_version` 保留來源版本 | 各指數可獨立為 NULL；99999 不作觀測值 |
| `swarm_a_density` | 原始 DNSAPOD 時刻，約 30 s；經緯度為 deg，高度為 m，兩種密度為 kg/m^3 | 兩種密度可各自為 NULL，但至少一種有效 |
| `supermag_sme` | UTC 分鐘起點；`sme_nt` 為 nT | 來源填值（999999 且 0 站）存 NULL |
| `gfz_ap` | GFZ definitive ap 的 3 小時格起點；`ap` 為來源指數 | 只收 `def` 狀態；非 `def` 時建庫失敗 |
| `solar_daily` | UTC 日起點；`f107_obs_sfu` 為當日 `F10.7_OBS`，`f107_obs_center81_sfu` 為當日 `F10.7_OBS_CENTER81` | 只收 `OBS`、`INT`；其他類型不產生 row |

`driver_metadata` 記錄方法版本 `phase0_model_drivers_v1`、範圍與三個來源檔的 SHA-256。`space_weather` 的 Ap 來自 CelesTrak 並取當期格；MSIS 用的 ap 來自 `gfz_ap`，取前一完成格。兩者用途不同。2026-12-24 核對：兩個來源在全部 8,768 個 3 小時格的值相同，差別只在取哪一格。

地磁版本：`geomagnetic` 的 `ae_version` 有 1,571,040 分鐘為 0（即時速報，real-time），7,200 分鐘為 10（暫定值，provisional）；`sym_h_version` 全為 10。京都 WDC 的版本碼十位數為 0、1、2，分別代表即時、暫定與最終。三年資料沒有最終值。 [ISSUE](../../ISSUE.md#研究與資料)

Weather 欄位：`f107_sfu` 取前一日 `F10.7_OBS`；`f107a_sfu` 取當日 `F10.7_OBS_CENTER81`；`f107a_last81_sfu` 取當日 `F10.7_OBS_LAST81`。`f107_data_type` 沿用前一日來源標記，包含 `OBS` 與 `INT`。`ap_daily` 取當日來源平均；`ap_now` 為所在三小時格，`ap_3h, ap_6h, ap_9h` 向前取格，另兩欄平均前 12--33 h 與 36--57 h。

Phase 1 先在原始 POD `time_us` 計算 mean，才進行 UTC 分鐘對齊。它自行決定分鐘選點與連接規則，所有衍生值寫入 Phase 1 的獨立 SQLite。Phase 0 不新增衰減率、mean 或分鐘 feature。

讀庫須用 `mode=ro`，查詢時明寫欄位及 `ORDER BY time_us`；表本身不保證回傳順序。缺 row 與 NULL 直接交由 Phase 1 處理，不能改寫 raw 資料或在 Phase 0 補值。

共用座標介面為 `itrf_states_to_gcrf([state, ...])`，state 使用 `{time, frame, position_m, velocity_m_s}`；輸入 `frame=ITRF`，時間為 UTC datetime。輸出實際由 Astropy ITRS→GCRS 轉換，沿用 `GCRF` 標籤供 Orekit 使用；此標籤不表示兩個 frame 精確等同。DNSAPOD 經緯度保留既有 deg 介面，新增物理計算在邊界轉 rad。

Phase 1 與 Phase 3 使用 `calc_msis_density.py` 計算模型密度。完整模型採前一日 F10.7、當日 centered F10.7A、前一完成 Ap 格及前一日 daily Ap。Phase 0 原始天氣表保存當期格和當日 daily Ap。Centered F10.7A 含未來資料，現行資料只供回溯分析。

## 程式與維護

原始四表的建庫入口為 `code/data/database/prep_raw_database.py`；驅動庫的入口為 `code/data/database/prep_driver_database.py`。下載、讀取、writer 分置於 `code/data/` 的各來源目錄。各表只保存資料與時間鍵，不加原因表或診斷附檔。

新建庫先寫 `.building`，成功後發布到新路徑。建庫參數為輸出路徑與 `[start_day, stop_day)`。三年下載器保留驗證所需的來源清單。

原始四表庫只讀清單列出的檔案，讀檔前核對 SHA-256；指紋不同時建庫失敗，資料夾裡的其他檔案不讀。地磁檔依清單順序寫入。

| 來源 | 清單 | 產生方式 |
| --- | --- | --- |
| POD | `data/raw/swarm_a_pod/manifest_swarm_a_pod.json`（1,096 檔） | 2026-12-24 依本機檔案補做，不是下載時記錄 |
| SYM-H、AE | `data/raw/geomagnetic/manifest_geomagnetic.json`（各 12 檔） | 2026-12-24 依本機檔案補做，不是下載時記錄 |
| DNSAPOD | `data/raw/swarm_density_pod/manifest_dnsapod_20230701_20260630.json`（1,096 檔） | 下載時記錄 |

補做清單的命令如下。清單已存在時用目前的檔案重新產生：

```powershell
python -B -m phases.phase0.code.data.database.source_manifest FOLDER MANIFEST_NAME "PATTERN"
```

[三年 DNSAPOD 下載入口](code/data/density/down_dnsapod_three_year.py)按日期準備完整來源。驅動庫建庫時用 `data/raw/sme/manifest_sme.json` 核對每個 SME 日檔。兩份庫都使用已保存的原始檔。

驗證使用 `python -m pytest phases/phase0/tests -q`。三年 SQLite 的表結構、筆數與來源範例見[資料血緣](docs/lineage/raw_sources_to_sqlite.md)。
