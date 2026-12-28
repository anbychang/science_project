# Swarm-A 磁暴與軌道衰減研究

研究目標是釐清地磁暴與 Swarm-A 軌道衰減的關係。目前已完成事件資料整理、密度響應建模，以及密度換算軌道下降的比較。**尚未建立可驗證的「磁暴額外造成多少下降」結論，也未證明修正密度能穩定改善軌道下降估計。**

Phase 0、1 收進 2014-07-01 起的全部資料，結束日只在 [`project_range.py`](phases/phase0/code/data/project_range.py) 設定。Phase 2–6 只用 2023-07-01 至 2026-07-01 三年，正式資料流程從原始觀測接到磁暴期間的半長軸下降比較。 [專案範圍](docs/project_memory.md#專案範圍)

## 研究主線

研究依序檢查三個問題：

1. 磁暴期間，地磁活動與大氣密度如何變化？Phase 2 提供三年事件窗口，Phase 3 提供平靜時的密度基準。
2. 能否用地磁與環境資料描述密度響應？Phase 3–5 建立基線並測試修正方法。
3. 密度修正能否改善軌道下降估計？Phase 6 比較三年範圍內的磁暴，Phase 7 用三年以外的 5 場做外部比較。

```text
資料流程
Phase 0 原始來源（2014-07-01 起）
  -> Phase 1 合併分鐘資料（2014-07-01 起；十秒 mean 供重建）
  -> Phase 2 三年磁暴事件資料（只讀 2023-07-01 至 2026-07-01）
  -> Phase 3 平靜期、平靜期 R 與平靜密度
  -> Phase 4 三年磁暴密度擬合（一圈平均）
  -> Phase 5 每場磁暴的密度倍率估計
  -> Phase 6 磁暴期間的半長軸下降比較
  -> Phase 7 三年以外磁暴的外部比較（讀 Phase 1 與凍結的 Phase 4–6）
```

三年資料流見[三年資料交接](#三年資料交接)。

Phase 4 用 Phase 1 的同場 L2 密度觀測與 Phase 3 的平靜密度擬合。L2 是 Swarm 的二級資料產品。Phase 5 用三年資料做練習樣本，學習如何從截止點以前的資料估計密度倍率，再用 Phase 4 的磁暴一圈密度對 25 場評分。

M0 是作為比較對象的 NRLMSIS 2.0 大氣密度模型。Phase 6 的 M0 讀 Phase 4 的 MSIS 一圈平均，Ridge 讀 Phase 5 的 `R_est`。兩種密度的來源見 [Phase 6 報告](phases/phase6/report.md)。兩者用同一固定有效比例 `B_eff` 換算半長軸下降，再與精密軌道資料（POD）比較。這是密度到下降的簡化比較，尚未完成完整軌道推進器或 XYZ 位置預報。

Phase 4–6 的既有報告保留研究結果。引用已退役 Phase 0–3 資料的舊流程，需使用當時的程式與資料。

## 已完成的部分

「完成」指該階段的指定工作已結束，不代表物理校準、因果歸因或預報能力已通過驗證。

| 階段 | 已完成內容 | 結果與限制 |
| --- | --- | --- |
| [Phase 0](phases/phase0/README.md) | 2014-07-01 起的原始 SQLite、驅動 SQLite 及共用來源整理。 | 封存的資料基礎，無獨立研究結論。 |
| [Phase 1](phases/phase1/README.md) | 正式交付為一張合併分鐘表，範圍與 Phase 0 相同。十秒 mean 供重建。 | 資料／工程驗收完成，物理衰減率未校準。 |
| [Phase 2](phases/phase2/README.md) | 只讀 Phase 1 合併分鐘表，交付 25 場磁暴的起訖。 | [SQLite 交接規格](phases/phase2/sqlite_handoff.md) |
| [Phase 3](phases/phase3/README.md) | 25 場磁暴前的平靜期與平靜期 R，以及磁暴期間每分鐘的平靜模型密度。 | 使用 Phase 2 的事件分鐘與 Phase 1 的完整 SME、ap、SYM-H 時序。 |
| [Phase 4](phases/phase4/README.md) | Phase 1 地磁與觀測密度、Phase 3 平靜密度的 25 場共同響應擬合。 | 一圈平均密度的整體誤差約 12%。共同響應時間固定為 4.75 小時；使用同場觀測擬合，不是預報。 |
| [Phase 5](phases/phase5/README.md) | 用 2,640 個練習樣本訓練 Ridge，以截止點前的資料估每場密度倍率。 | 25 場等權對數密度 RMSE 為 0.160，`R_near` 為 0.172。逐場配對的平均差約 1.4 個標準誤。 |
| [Phase 6](phases/phase6/README.md) | 固定 `B_eff`，比較 25 場 M0、Ridge 與 POD 的總下降。 | 回溯比較中，平均絕對誤差從 63.707 m 降至 37.177 m，改善率 41.64%。 |
| [Phase 7](phases/phase7/README.md) | 固定 Phase 4–6 的參數與 Ridge，用 2023 年上半年 4 場與 2026 年 1 場三年以外的磁暴比較總下降。 | 回溯比較中，平均絕對誤差從 56.180 m 降至 21.910 m，改善率 61.00%（95% 區間 34.00% 至 76.01%）。只有 5 場。 |

## 還沒回答的問題

| 問題 | 現有證據的缺口 |
| --- | --- |
| 磁暴額外造成多少軌道下降？ | Phase 6 主結果比較整個事件窗口，包含背景下降。尚缺經驗證的「沒有這場磁暴時會下降多少」基準，不能直接把總下降歸因於磁暴。 |
| POD 衍生的下降能否當作真實阻力衰減？ | 尚未完成物理校準；可追溯的逐筆軌道品質與機動標記仍不足，不能只靠工程驗收排除其他影響。 |
| 地磁活動到密度峰值的時間差，是否代表同一個響應？ | 目前窗口內各取最大峰，可能配到不同脈衝。峰值時間差是描述性結果，尚非可信的因果延遲。 |
| 修正密度能否穩定改善新事件的下降估計？ | Phase 6 使用同一批三年資料擬合與比較。Phase 7 用三年以外的 5 場做回溯比較，方向一致，但樣本很小、區間很寬。 |
| 能否在事件發生前預報？ | 現有流程仍含回溯選段、L2 校準與使用未來觀測的環境量，且尚未建立資料發布時間規則。外部事件比較不等於事前預報。 |

這些是目前證據的缺口，不是已核准的新工作包。既有細節與暫緩條件見 [docs/issues.md](docs/issues.md)；方法差異見[公式稽核](reports/formula_audit.md)。

## 文件分工

同一資訊只在負責文件保存完整內容，其他文件只放必要摘要與連結。沿用現有文件，不為每次任務新增一份記憶檔。

| 文件 | 負責內容 | 更新時機 |
| --- | --- | --- |
| [AGENTS.md](AGENTS.md) | 工作規則、寫作要求與資料保護；不放研究進度或規格。 | Anby 要求調整規則，或確認需要跨任務約束時。 |
| 本 README | 研究主線、完成範圍、未回答問題與文件導覽。 | 研究方向或整體結論改變時。 |
| [專案記憶](docs/project_memory.md) | 資料範圍、仍有效的跨任務決策與暫緩工作。 | 決策確認、取代或失效時。 |
| [工作狀態](docs/work_state.md) | 目前任務、已做事項、驗證證據、阻礙與下一步。 | 任務進展或交接時；取代過期狀態，不累積所有舊任務。 |
| 各 Phase README | 該階段目前交付、使用方式與詳細文件入口。 | 該階段入口或交付改變時。 |
| 各 Phase 的 `execution_plan.md`、`sqlite_handoff.md`、`lineage.md` | 計畫管方法與步驟，規格管欄位契約，血緣管實際輸入與輸出。見[血緣索引](docs/data_lineage/README.md)。 | 方法或資料契約經授權變更時。 |
| 各 Phase 的 `report.md` | 該階段的驗證數字與限制。另有獨立審查時使用 `audit.md`。見[報告索引](docs/reports.md)。 | 研究完成或核對結果時。 |
| 根目錄 `docs/`、`reports/` | 跨 Phase 的文件，分界與各 Phase 相同，見[分界規則](docs/writing_style.md#docs-與-reports-的分界)。 | 同上。 |
| [docs/file_catalog.md](docs/file_catalog.md) | 本機資料庫、程式與文件位置。 | 檔案位置或現行交付改變時。 |
| [docs/outputs.md](docs/outputs.md) | 已發布成果捷徑；不另存完整結果。 | 可公開閱讀的成果改變時。 |
| [docs/issues.md](docs/issues.md) | 已確認但暫不處理的問題及解除條件。 | 問題確認、排程或解決時。 |
| [reports/work_log.md](reports/work_log.md) | 按日期保存當時的決策與執行紀錄。 | 重要變更完成時；舊紀錄不當作現行狀態。 |
| [GLOSSARY.md](GLOSSARY.md)、[公式稽核](reports/formula_audit.md) | 一般術語與舊符號對照，以及公式核對證據。變數由各 Phase 的交接規格定義。 | 定義或稽核結果改變時。 |
| [寫作規則](docs/writing_style.md)、[血緣規則](docs/data_lineage/RULES.md) | 表達與排版，以及血緣專用格式；不另存 Phase 現況或欄位規格。 | 寫作要求變更時。 |
| [跨 Phase 方法比較](docs/method_comparison.md) | 不同版本的比較前提與限制；不另列進度或分數。 | 比較條件改變時。 |

接續工作先讀專案記憶與工作狀態，再依任務讀所屬 Phase 的現行文件。資訊衝突時，核對當次授權、現行契約及實際輸出；不能只因記憶檔較新就覆蓋研究契約。

任務完成後，將可重用的決策與理由留在專案記憶，詳細證據放在所屬報告；工作狀態只留交接摘要與連結。決策被取代時，先保留必要歷史依據，再移除失效摘要。原始資料、Trial 與凍結成果仍依資料保護規則處理。

## 關係圖入口

查文件分工與跨 Phase 導覽，先用專案總圖；查某一階段的程式細節，再用該階段圖。圖的範圍、來源指紋與限制以各自圖報告為準。

| 範圍 | 互動圖 | 圖報告 |
| --- | --- | --- |
| 三年 Phase 0–4 資料鏈 | [專案總圖](graphify-out/graph.html) | [總圖報告](graphify-out/GRAPH_REPORT.md) |
| Phase 0 共用來源 | [Phase 0 圖](phases/phase0/graphify-out/graph.html) | [圖報告](phases/phase0/graphify-out/GRAPH_REPORT.md) |
| Phase 1 分鐘資料準備 | [Phase 1 圖](phases/phase1/graphify-out/graph.html) | [圖報告](phases/phase1/graphify-out/GRAPH_REPORT.md) |
| Phase 2 三年事件分析 | [Phase 2 圖](phases/phase2/graphify-out/graph.html) | [圖報告](phases/phase2/graphify-out/GRAPH_REPORT.md) |
| Phase 3 平靜基準 | [Phase 3 圖](phases/phase3/graphify-out/graph.html) | [圖報告](phases/phase3/graphify-out/GRAPH_REPORT.md) |
| Phase 4 磁暴密度擬合 | [Phase 4 圖](phases/phase4/graphify-out/graph.html) | [圖報告](phases/phase4/graphify-out/GRAPH_REPORT.md) |
| Phase 5 密度倍率估計 | [Phase 5 圖](phases/phase5/graphify-out/graph.html) | [圖報告](phases/phase5/graphify-out/GRAPH_REPORT.md) |
| Phase 6 半長軸下降比較 | [Phase 6 圖](phases/phase6/graphify-out/graph.html) | [圖報告](phases/phase6/graphify-out/GRAPH_REPORT.md) |
| Phase 7 外部驗證 | 尚無關係圖 | 程式入口見 [Phase 7 檔案入口](phases/phase7/README.md#檔案入口) |

Graphify 只用來找來源與關係。它不讀取原始觀測或 SQLite 數值，也不能證明資料品質、物理校準或模型優劣。互動頁面使用 CDN，離線環境可能無法載入；可改讀 JSON 或圖報告。

## 執行入口

從專案根目錄執行各 Phase 首頁的重跑或測試命令。若輸出另存，下游仍會讀取已設定的來源。大型 SQLite 與多數原始檔保存在本機。位置見[本機檔案目錄](docs/file_catalog.md)，可公開成果見 [OUTPUT](docs/outputs.md)。

一般 Python 依賴見 [requirements.txt](requirements.txt)。Phase 1 的 Orekit 計算另用本機 `.orekitvenv/`，其中包含 `orekit-jpype`、`jdk4py` 和 `orekit-data`。

## 三年資料交接

三年範圍從 2023-07-01 UTC 起，到 2026-07-01 UTC 為止，含起日、排除終日。Phase 2–6 讀 Phase 1 時只取這三年，Phase 7 讀這三年以外的列。擴大範圍後的數值差異見[專案範圍](docs/project_memory.md#專案範圍)。

程式以 SQLite 交接。每個 Phase 的 README 指出輸入、正式輸出與讀取方，並提供程式與測試、圖、SQLite 和 Markdown 的入口。讀表前先查該 Phase 的交接規格。文件維護依 [Phase 檔案與交接格式](docs/writing_style.md#正式-phase-檔案與交接格式)。

| 階段 | 輸入 | 正式輸出 |
| --- | --- | --- |
| [Phase 0](phases/phase0/README.md#sqlite-交接) | 原始來源檔 | 原始庫、驅動庫 |
| [Phase 1](phases/phase1/README.md#sqlite-交接) | Phase 0 | 合併分鐘表（2014-07-01 起） |
| [Phase 2](phases/phase2/README.md#sqlite-交接) | Phase 1 | 25 場磁暴起訖 |
| [Phase 3](phases/phase3/README.md#sqlite-交接) | Phase 1、2 | 平靜密度、平靜期和倍率 |
| [Phase 4](phases/phase4/README.md#sqlite-交接) | Phase 1、3 | 磁暴一圈平均、逐場擬合參數 |
| [Phase 5](phases/phase5/README.md#sqlite-交接) | Phase 1、2、3、4 | 25 場密度倍率估計、練習樣本與評分 |
| [Phase 6](phases/phase6/README.md#sqlite-交接) | Phase 1、2、4、5 | 每場總下降、逐圈比較與總下降改善率 |
| [Phase 7](phases/phase7/README.md#sqlite-交接) | Phase 1、4、5、6 | 三年以外磁暴的每場總下降誤差與總下降改善率 |
