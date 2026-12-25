# Phase 0：把原始檔整理成兩個 SQLite

狀態：[done]。資料、欄位（schema）、來源篩選與共用計算介面都已固定。只有 Anby 明確要求時才改。

## 這個階段做什麼

原始資料來自不同機構，格式和時間寫法都不同。Phase 0 把它們讀進兩個 SQLite，統一用 UTC 時間，讓後面的階段不必再碰原始檔。

Phase 0 只整理，不做研究計算。缺少的資料不補值。平均軌道、衰減率和分鐘表都由 Phase 1 之後處理。

```text
原始庫 swarm_a_raw_2023_2026.sqlite
  POD SP3 ZIP（精密軌道）      -> swarm_a_states
  SW-All.csv（太空天氣）       -> space_weather
  SYM-H / AE CSV（地磁指數）   -> geomagnetic
  DNSAPOD CDF ZIP（大氣密度）  -> swarm_a_density

驅動庫 swarm_a_drivers_2023_2026.sqlite
  SME 日檔（極區地磁指數）     -> supermag_sme
  GFZ ap JSON（全球地磁指數）  -> gfz_ap
  SW-All.csv（太陽活動）       -> solar_daily

兩個庫 -> Phase 1 分鐘表
```

「驅動」指推動模型計算的輸入。這裡是給 MSIS 大氣密度模型用的太陽與地磁資料，加上後續階段用的 SME。

## Phase 1 對接契約

後續階段只讀下面兩個 SQLite，不直接讀 `data/raw/`。

| SQLite | 內容 | UTC 範圍，終點不含 |
| --- | --- | --- |
| `swarm_a_raw_2023_2026.sqlite` | 軌道、天氣、地磁、密度四張表 | `[2023-07-01, 2026-07-01)` |
| `swarm_a_drivers_2023_2026.sqlite` | SME、ap、太陽資料三張表，加上 `driver_metadata` | SME 同上；`gfz_ap`、`solar_daily` 另含範圍前 3 天 |

原始庫沿用原本的內容，沒有改過。驅動庫於 2026-12-24 新增，2026-12-25 重建，多了測站數和範圍前 3 天的 ap。

| 表 | 內容 | 間隔 |
| --- | --- | --- |
| `swarm_a_states` | 衛星位置與速度 | 約 10 秒 |
| `swarm_a_density` | 由軌道反推的大氣密度 | 約 30 秒 |
| `geomagnetic` | SYM-H 與 AE 地磁指數 | 1 分鐘 |
| `space_weather` | F10.7 與 Ap | 3 小時 |
| `supermag_sme` | SME 地磁指數與測站數 | 1 分鐘 |
| `gfz_ap` | MSIS 用的 ap | 3 小時 |
| `solar_daily` | MSIS 用的 F10.7 | 1 日 |

所有資料表都用 UTC 時間 `time_us` 識別每一列。欄位、單位與缺值規則見[交接規格](docs/sqlite_handoff.md)。

## 使用前要知道

1. **有兩份 ap，用途不同。** `space_weather` 的 Ap 來自 CelesTrak，取目前所在的格。MSIS 用 `gfz_ap`，取前一個已完成的格。2026-12-24 核對：兩個來源在全部 8,768 個 3 小時格的值相同，差別只在取哪一格。
2. **MSIS 的輸入用到未來資料。** 完整模型採前一日 F10.7、當日 F10.7A、前一個已完成的 ap 格，以及前一日的 daily Ap。F10.7A 以當天為中心，包含未來的日子，所以現行資料只能做回溯分析，不能當成預報。
3. **地磁指數還不是最終值。** 京都 WDC 用版本碼標示品質，十位數 0、1、2 分別代表即時、暫定與最終。`ae_version` 有 1,571,040 分鐘為 0（即時速報，real-time），7,200 分鐘為 10（暫定值，provisional）。`sym_h_version` 全為 10。三年沒有最終值。 [ISSUE](../../ISSUE.md#研究與資料)
4. **讀庫用唯讀模式。** 用 `mode=ro` 開啟，明寫欄位並加上 `ORDER BY time_us`，因為表不保證回傳順序。遇到缺列或 NULL，由 Phase 1 處理；不要改寫原始資料，也不要在 Phase 0 補值。

## 程式與維護

| 工作 | 入口 |
| --- | --- |
| 建原始庫 | `code/data/database/prep_raw_database.py` |
| 建驅動庫 | `code/data/database/prep_driver_database.py` |
| 下載、讀取、寫入各來源 | `code/data/` 的各來源目錄 |
| 準備三年 DNSAPOD 檔案 | [down_dnsapod_three_year.py](code/data/density/down_dnsapod_three_year.py) |

建庫時先寫 `.building` 暫存檔，成功後才取代同名的舊檔。原始庫的參數是輸出路徑與 `[start_day, stop_day)`，驅動庫沒有參數。**不加參數執行會取代正式庫。** 兩個庫都只存資料與時間鍵，不存除錯原因或診斷附檔。

### 來源檔清單

清單（manifest）記錄應該讀哪些檔案，以及每個檔案的 SHA-256。建原始庫的 POD、地磁和 DNSAPOD 時，只讀清單列出的檔案。指紋不同就停止，資料夾裡的其他檔案不讀。地磁檔依清單順序寫入。

| 來源 | 清單 | 產生方式 |
| --- | --- | --- |
| POD | `data/raw/swarm_a_pod/manifest_swarm_a_pod.json`（1,096 檔） | 2026-12-24 依本機檔案補做，不是下載時記錄 |
| SYM-H、AE | `data/raw/geomagnetic/manifest_geomagnetic.json`（各 12 檔） | 2026-12-24 依本機檔案補做，不是下載時記錄 |
| DNSAPOD | `data/raw/swarm_density_pod/manifest_dnsapod_20230701_20260630.json`（1,096 檔） | 下載時記錄 |

驅動庫用 `data/raw/sme/manifest_sme.json` 核對每個 SME 日檔。

用本機現有檔案產生清單的命令如下。清單已存在時會重新產生：

```powershell
python -B -m phases.phase0.code.data.database.source_manifest FOLDER MANIFEST_NAME "PATTERN"
```

### 測試

```powershell
python -m pytest phases/phase0/tests -q
```

## 要看細節

| 想知道什麼 | 看哪份 |
| --- | --- |
| 每個欄位的意義、單位與缺值規則；共用計算函式 | [交接規格](docs/sqlite_handoff.md) |
| 每張表的筆數與實際範例 | [資料血緣](docs/lineage/raw_sources_to_sqlite.md) |
| 原始資料查過哪些疑點 | [Phase 0–1 完整審查](../phase1/reports/phase0_1_audit.md#2-phase-0-原始資料) |
| Phase 1 怎麼使用這些資料 | [Phase 1 首頁](../phase1/README.md) |
| 程式之間的關係 | [Graphify 互動圖](graphify-out/graph.html)、[圖資料](graphify-out/graph.json)、[圖報告](graphify-out/GRAPH_REPORT.md) |
