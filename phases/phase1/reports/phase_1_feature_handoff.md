# Phase 1 特徵交付與驗證

日期：2026-12-20。狀態：[done] 資料與工程驗收完成。兩期間完整 UTC 一分鐘表已產製並通過全量內容驗證。Phase 0 與保存的舊研究結果未改；本次不包含物理衰減率校準。

## 交付

下列四份 SQLite 位於 `phases/phase1/data/sqlite/`，各庫只有一張 feature table。

| SQLite | table | 列數 | 欄數 |
| --- | --- | ---: | ---: |
| `swarm_a_minute_features_2023_2026.sqlite` | `swarm_a_minute_features` | 1,578,240 | 51 |
| `swarm_a_minute_features_2014_2026.sqlite` | `swarm_a_minute_features` | 6,311,520 | 51 |
| `swarm_a_mean_features_2023_2026.sqlite` | `swarm_a_mean_features` | 9,469,438 | 34 |
| `swarm_a_mean_features_2014_2026.sqlite` | `swarm_a_mean_features` | 37,782,718 | 34 |

三年範圍 `[2023-07-01, 2026-07-01)`，十二年 `[2014-07-01, 2026-07-01)`，皆為 UTC。三年是十二年的子集合，不是獨立驗證資料。

分鐘表是主要分析交付。每分鐘一列，`minute_time_us` 是分鐘標籤；精確時刻的座標或動力學計算回到 mean 的原始 `time_us`，不能把分鐘標籤當成觀測時刻。Mean 是中間計算與查核資料。

## 修改

- 三年、十二年共用程式，依時間範圍分開 SQLite。先在原始 POD 時刻計算 mean，再對齊 UTC 分鐘。
- 無 POD 時仍保留分鐘，軌道欄位全為 `NULL`、`usable=0`；環境按自己的時間規則保留。
- 有 POD 時選同分鐘最早可用列，全不可用時選最早列。Density 選距代表 POD 最近的同分鐘觀測，平手選較早；無 POD 時選同分鐘最早觀測。兩種 density 不互補，不內插、不跨分鐘或 weather 槽補值。
- Cache 與新算 mean 共用完整、有限、正半長軸檢查。核對 mean／raw 的鍵、六個 POD 值、frame、mean payload、`u_rad` 與 `usable`；既有 mean 重用也檢查 SQLite 完整性。缺快取或方法不符可重算；損壞或 schema 錯誤明確停止。
- Mean／minute 在 staged 庫成對驗證，通過才依序發布。單獨 mean CLI 不發布正式庫；輸入同檔別名與既存 staged 檔會阻擋覆寫。

這是離線發布。兩次檔案替換不是跨檔 crash 原子交易；發布期間與失敗後停用兩檔，重建並重驗後才能恢復讀取。不新增 manifest 或 generation。

## 驗證

| 檢查 | 實測結果 |
| --- | --- |
| Phase 1 與 Phase 2 共用入口測試 | 38 項通過 |
| Phase 6／7 歷史程式測試 | 57 項通過 |
| 全量成對建置 | 兩期間 mean key／POD／payload 與分鐘完整 key／全部 51 欄均通過 |
| 三年與原分鐘表比較 | 1,578,240 列，全部 51 欄零差異 |
| 十二年與原分鐘表共同分鐘比較 | 原有 6,297,121 列，全部 51 欄零差異；新增 14,399 列 |
| 三年／十二年重疊區 | 9,469,438 mean 與 1,578,240 minute，全部 34／51 欄零差異 |
| 分層無快取重算 | 30 個十分鐘窗、1,798 筆 POD；全部 34 欄與十二年 mean 零差異 |
| 重算窗的三年重疊部分 | 8 窗、478 筆；全部 34 欄與三年 mean 零差異 |
| 無 POD 分鐘 | 十二年 14,399 列，軌道欄全空、`usable=0`；三年沒有無 POD 分鐘 |
| 四份交付庫與重建歷史輸入的 SQLite `quick_check(1)` | 全部 `ok`；SHA256 計算完成 |

重算窗涵蓋各年、平靜／候選磁暴、閏秒前後、2020 缺口邊界與期間邊界；逐窗時間與套件、JVM、IERS、重力場證據見[驗收環境](phase_1_environment.md)。尚未執行兩份 mean 全量無快取重算；這些檢查不等於獨立驗證平均化理論。

測試涵蓋無 POD 但有 density、選點平手、不可用 mean、Inf／缺值、快取 schema 錯誤、來源覆寫保護、發布第二檔失敗，以及重疊事件窗不重複計數。本輪 Phase 1 程式與新增入口函式都有 Input／Output docstring，且不超過 50 行。

固定環境沒有 pytest。驗收只從 base Python 加入 pytest 工具所在的 `Lib/site-packages` 至搜尋路徑尾端，計算套件仍優先取固定環境；沒有安裝或升級套件。

歷史程式測試找出 Phase 6 手工拼接 SQLite URI 的讀檔問題：含 `#` 的路徑會被當作 URI fragment。七個讀取位置改用標準庫 `Path.as_uri()` 編碼，再保留 `mode=ro`；未改變計算公式。原失敗測試重跑通過。

從專案根目錄執行以下查核，只建立測試的暫存資料，不修改正式研究庫：

```powershell
@'
import sys
from pathlib import Path
sys.path.append(str(Path(sys.base_prefix) / "Lib/site-packages"))
import pytest
raise SystemExit(pytest.main([
    "phases/phase1/tests", "phases/phase2/tests/test_prep_rebuilt_storms.py",
    "phases/phase6/tests", "phases/phase7/tests",
    "-q", "-p", "no:cacheprovider", "-p", "no:faulthandler",
]))
'@ | .\.orekitvenv\Scripts\python.exe -B -
```

## 缺值

| 分鐘欄位 | 三年缺值列數 | 十二年缺值列數 |
| --- | ---: | ---: |
| POD／mean 軌道欄 | 0 | 14,399 |
| `rho_l2_kg_m3` | 2,495 | 44,255 |
| `rho_l2_orbitmean_kg_m3` | 5,640 | 73,127 |
| SYM-H／AE | 0 | 0 |

十二年無 POD 分鐘集中在 `[2020-10-19T00:00:00Z, 2020-10-28T23:59:00Z)`。本次保留這些分鐘，沒有補造軌道或密度。

按年、全部 49 個 P2R.2 候選窗、新增九年／重疊三年的統計見[完整性查核](../../../../science_project_3y_12y/phases/phase1/reports/phase_1_coverage.md)與其 SQLite。原始資料同分鐘任一密度可用，與選定觀測的密度可用分開列出；不把缺值假設為隨機。

## 舊程式與 Phase 2 整合

恢復舊程式需要的最小數學 helper，保留原算法。缺失三年輸入另建 `swarm_a_legacy_2023_2026_rebuilt.sqlite`，由保留十二年來源取三年子集，含 16,843 個原方法逐圈結果。這是明示的重建來源，不能冒充已刪除的原 checkpoint；歷史逐圈資料不屬於現行 34／51 欄 feature。

Phase 2／2R 已依 Phase 1 方式整合為[單一入口](../../phase2/README.md)，用 `3y`／`12y` 選範圍，新 SQLite 檔名包含期間。保留原事件選擇與兩種窗口規則；舊入口仍可用，舊結果留原位。

| 隔離重跑 | 實際結果與限制 |
| --- | --- |
| [Phase 2 三年](../../phase2/reports/rebuilt_validation_2023_2026.md) | 25 場、217,912 分鐘。54,025 列 smooth 與 25 場 QC 全欄一致；rate 最大差 `8.078e-13 m/s`，另有 564 列附帶 orbitmean 差異 |
| [Phase 2 十二年](../../../../science_project_3y_12y/phases/phase2/reports/rebuilt_validation_2014_2026.md) | 46 場、400,696 分鐘。99,406 列 smooth 與 46 場 QC 全欄一致；1,283 列附帶 orbitmean 值／有效樣本數不同 |
| [Phase 6](../../phase6/reports/rebuilt_validation.md) | 1,096 天 ZIP SHA 驗證通過；1,575,708 列分鐘配對全欄一致。25 場、2,262 圈計分的最大軌道差 `3.4458935260772705e-08 m`，預測與勝負標籤不變 |
| [Phase 7](../../phase7/reports/rebuilt_validation.md) | 可對照數值欄完全一致，五場 453 圈僅部分版本文字不同；未保存舊 score 的 main 範圍只能驗證可執行與完整性 |

Phase 2 的 orbitmean 差異對應原始 CDF 的 `FILLVAL=9.99e32`，現行唯讀 loader 排除該缺值。這是本輪開始前已有的 Phase 0 規則，不是本輪改動；沒有取消過濾以迎合舊值。Phase 6 微差不能證明唯一原因，因原三年輸入已不存在。所有差異均未放寬容差或改寫版本文字來消除。

本次恢復受 Phase 1 整理影響的工具並驗證上述路徑，沒有重跑保存的全部 density／Ridge 研究，也沒有改寫歷史試驗使用的版本。

## 證據與界線

來源、四份交付庫、重建歷史輸入與程式 SHA256 見[內容指紋](phase_1_fingerprints.md)；指紋只記報告，不加進 feature。開工前記錄的 95 份 Phase 0 與保存研究檔案，其大小與修改時間核對無變更。

全量比較與重建恢復使用的三份本輪暫存 SQLite 副本已移除，正式交付、查核 SQLite、隔離重跑結果與報告保留。

`usable=1` 只表示 mean 計算有效。Astropy ITRS→GCRS 沿用專案 `GCRF` 標籤，不保證嚴格同座標；centered F10.7A 含未來資訊，只供回溯分析。實際 NumPy 2.2.6 與根目錄 requirements 的 `<2` 不一致，已如實記錄，不宣稱該 requirements 能重建本次環境。

Graphify 舊圖缺少新 writer 且含已移除程式，只供歷史導覽。現行流程以 [README](../README.md)、[執行計畫](../docs/plans/phase_1_execution_plan.md)與兩份 lineage 為準。
