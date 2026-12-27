# Phase 0 原始庫與驅動庫執行規格

狀態：[done]。原始資料、來源篩選與建庫契約已固定。欄位與時間語意見[交接規格](sqlite_handoff.md)，實際來源和輸出範例見[資料血緣](lineage.md)。

## 執行步驟

範圍從 `FIRST_DAY` 2014-07-01 到 `LAST_DAY`（含），只在 [project_range.py](code/data/project_range.py) 設定。2026-12-27 的 `LAST_DAY` 是 2026-09-30，即 DNSAPOD 的最後一天。下載程式、GFZ ap 檔名與 DNSAPOD 清單檔名都由這個檔推得。收進新資料時，只改 `LAST_DAY`，再從步驟 1 重跑。

1. 準備 `data/raw/` 的來源檔與清單。下載與建庫是分開的操作。下載程式先核對已有的檔，只補下載缺少的檔。入口：[POD](code/data/pod/down_swarm_pod.py)（同時寫 POD 清單）、[DNSAPOD](code/data/density/down_dnsapod_range.py)、[SuperMAG SME](code/data/geomagnetic/down_supermag_sme.py)、[CDPP SME](code/data/geomagnetic/down_cdpp_sme.py)、[GFZ ap](code/data/geomagnetic/down_gfz_ap.py)、[SYM-H 與 AE](code/data/geomagnetic/down_geomagnetic.py)。2014-07-01 至 2023-06-30 的 POD、DNSAPOD、SuperMAG SME、SYM-H 與 AE 原檔從十二年工作區複製，再由下載程式核對。
2. 建原始庫。按清單讀取 POD、地磁與 DNSAPOD，另讀 SW-All.csv。統一使用 UTC Unix 微秒。原始庫命令接受輸出路徑及 UTC 起訖日，起日含、終日不含。
3. 建驅動庫。按清單核對每日 SME 檔，並讀取 GFZ ap 和 SW-All.csv。2026-04-30 以前讀 SuperMAG 日檔；從 `SME_CDPP_FIRST_DAY` 2026-04-30 起讀 CDPP 日檔。CDPP 沒有測站數，`sme_station_count` 寫 NULL。GFZ ap 和太陽資料包含研究範圍前 3 天，供 MSIS 取得歷史輸入。
4. 原始庫和驅動庫各自先寫 `.building` 暫存檔，成功後取代同名輸出。驅動庫命令使用固定輸出路徑與 `project_range.py` 的範圍，沒有命令列參數。兩個命令若使用預設路徑，都會取代正式檔。

原始庫試跑命令見 [Phase 0 首頁](README.md#重跑)。在專案根目錄執行下列命令會寫入正式驅動庫。

```powershell
python -B -m phases.phase0.code.data.database.prep_driver_database
```

## 來源檔清單

建庫前按清單核對檔案的 SHA-256。POD、地磁與 DNSAPOD 只讀清單列出的檔案，地磁檔依清單順序寫入。下列路徑以 Phase 0 目錄為基準。

| 來源 | 清單 | 產生方式 |
| --- | --- | --- |
| POD | `data/raw/swarm_a_pod/manifest_swarm_a_pod.json`（4,465 檔） | POD 下載程式的 `write_pod_manifest` 依本機檔案寫入，每天取最新的檔 |
| SYM-H、AE | `data/raw/geomagnetic/manifest_geomagnetic.json`（共 66 檔） | 依本機檔案產生 |
| DNSAPOD | `data/raw/swarm_density_pod/manifest_dnsapod_20140701_20260930.json`（4,463 檔） | 下載時記錄；ESA 沒有的日子列在 `missing_days_utc` |
| SME（SuperMAG） | `data/raw/sme/manifest_sme.json`（4,321 檔，至 2026-04-29） | 驅動庫依此清單核對日檔 |
| SME（CDPP） | `data/raw/sme_cdpp/manifest_sme_cdpp.json`（154 檔，從 2026-04-30 起） | CDPP 下載程式寫入；驅動庫依此清單核對日檔 |
| GFZ ap | `data/raw/geomagnetic/gfz_ap_2014-06-28_2026-09-30.json` | 檔名由 `project_range.py` 推得，含範圍前 3 天 |
| F10.7 | `data/raw/space_weather/SW-All.csv` | CelesTrak，2026-12-27 下載 |

從本機產生清單時，命令會更新同名檔。

```powershell
python -B -m phases.phase0.code.data.database.source_manifest FOLDER MANIFEST_NAME "PATTERN"
```
