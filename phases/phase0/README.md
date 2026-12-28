# Phase 0：把原始檔整理成兩個 SQLite

狀態：[done]。原始資料、欄位、來源篩選與共用計算介面已固定。

## 這個階段做什麼

讀取各機構的原始檔，統一使用 UTC 時間。範圍從 2014-07-01 到 `LAST_DAY`（含），只在 [project_range.py](code/data/project_range.py) 設定。原始庫保存軌道、太空天氣、地磁與密度。驅動庫保存 SME 和大氣模型用的 ap、F10.7。來源缺口不補值。

## SQLite 交接

**輸入**是本階段 `data/raw/` 的來源檔。來源格式和實際範例見[資料血緣](lineage.md)。

### 正式交付

| SQLite | 交接表 | 讀取方 |
| --- | --- | --- |
| [原始庫](data/sqlite/swarm_a_raw_2014_2026.sqlite) | `swarm_a_states`、`space_weather`、`geomagnetic`、`swarm_a_density` | Phase 1 |
| [驅動庫](data/sqlite/swarm_a_drivers_2014_2026.sqlite) | `supermag_sme`、`gfz_ap`、`solar_daily`、`driver_metadata` | Phase 1 |

觀測和驅動資料用 UTC Unix 微秒 `time_us` 識別。`gfz_ap` 和 `solar_daily` 多含研究範圍前 3 天。

## 使用前要知道

- 以 `mode=ro` 讀取，依 `time_us` 排序。
- `space_weather` 取所在時段的 Ap，MSIS 取 GFZ 前一個已完成時段的 ap。F10.7A 的平均包含未來日期。
- SME 在 2026-04-30 以前來自 SuperMAG，從 2026-04-30 起來自 CDPP 鏡像。CDPP 沒有測站數，所以這段的 `sme_station_count` 是 NULL。切換日記在 `driver_metadata.sme_cdpp_first_day`。
- ESA 沒有 2020-10-19 至 2020-10-28 的 POD，也沒有 2020-10-18 至 2020-10-29 的 DNSAPOD。這是來源缺口，不補值。
- 整個範圍的 SYM-H 與 AE 都是京都的速報值或暫定值，沒有最終值。版本碼見[交接規格](sqlite_handoff.md#每個欄位的意思)，三年內的核對結果見 [Phase 0–1 審查](../../reports/phase0_1_audit.md#2-phase-0-原始資料)。

## 重跑

收進新資料時，只改 `project_range.py` 的 `LAST_DAY`，再依[執行規格](execution_plan.md)下載、建庫，然後依序重跑 Phase 1–7。不帶參數時，兩個建庫命令都用 `project_range.py` 的範圍並取代正式檔。原始庫試跑時，從專案根目錄指定別的輸出路徑與起訖日（終日不含）。

```powershell
python -B -m phases.phase0.code.data.database.prep_raw_database NEW_RAW.sqlite 2014-07-01 2026-10-01
```

## 測試

```powershell
python -m pytest phases/phase0/tests -q
```

## 檔案入口

| 類別 | 入口 |
| --- | --- |
| 程式與測試 | [共用計算](code/calculation/)、[原始庫建置](code/data/database/prep_raw_database.py)、[驅動庫建置](code/data/database/prep_driver_database.py)、[測試](tests/) |
| 圖 | [程式關係圖](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md) |
| SQLite | [正式交付](#正式交付) |
| Markdown | [交接規格](sqlite_handoff.md)、[執行規格](execution_plan.md)、[資料血緣](lineage.md)、[審查報告](../../reports/phase0_1_audit.md#2-phase-0-原始資料) |
