# Phase 0 原始庫與驅動庫執行規格

狀態：[done]。原始資料、來源篩選與建庫契約已固定。欄位與時間語意見[交接規格](../sqlite_handoff.md)，實際來源和輸出範例見[資料血緣](../lineage/raw_sources_to_sqlite.md)。

## 執行步驟

1. 準備 `data/raw/` 的來源檔與清單。下載與建庫是分開的操作。DNSAPOD 的下載入口見 [down_dnsapod_three_year.py](../../code/data/density/down_dnsapod_three_year.py)。
2. 建原始庫。按清單讀取 POD、地磁與 DNSAPOD，另讀 SW-All.csv。統一使用 UTC Unix 微秒。原始庫命令接受輸出路徑及 UTC 起訖日，起日含、終日不含。
3. 建驅動庫。按清單核對每日 SME 檔，並讀取 GFZ ap 和 SW-All.csv。GFZ ap 和太陽資料包含研究範圍前 3 天，供 MSIS 取得歷史輸入。
4. 原始庫和驅動庫各自先寫 `.building` 暫存檔，成功後取代同名輸出。驅動庫命令使用固定輸出路徑，沒有命令列參數。兩個命令若使用預設路徑，都會取代正式檔。

原始庫試跑命令見 [Phase 0 首頁](../../README.md#重跑)。在專案根目錄執行下列命令會寫入正式驅動庫。

```powershell
python -B -m phases.phase0.code.data.database.prep_driver_database
```

## 來源檔清單

建庫前按清單核對檔案的 SHA-256。POD、地磁與 DNSAPOD 只讀清單列出的檔案，地磁檔依清單順序寫入。下列路徑以 Phase 0 目錄為基準。

| 來源 | 清單 | 產生方式 |
| --- | --- | --- |
| POD | `data/raw/swarm_a_pod/manifest_swarm_a_pod.json`（1,096 檔） | 2026-12-24 依本機檔案補做 |
| SYM-H、AE | `data/raw/geomagnetic/manifest_geomagnetic.json`（各 12 檔） | 2026-12-24 依本機檔案補做 |
| DNSAPOD | `data/raw/swarm_density_pod/manifest_dnsapod_20230701_20260630.json`（1,096 檔） | 下載時記錄 |
| SME | `data/raw/sme/manifest_sme.json` | 驅動庫依此清單核對日檔 |

從本機產生清單時，命令會更新同名檔。

```powershell
python -B -m phases.phase0.code.data.database.source_manifest FOLDER MANIFEST_NAME "PATTERN"
```
