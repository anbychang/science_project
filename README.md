# Swarm-A 磁暴與軌道衰減研究

研究目標是釐清地磁暴與 Swarm-A 軌道衰減的關係。目前已完成事件資料整理、密度響應建模，以及密度換算軌道下降的比較。**尚未建立可驗證的「磁暴額外造成多少下降」結論，也未證明修正密度能穩定改善軌道下降估計。**

本工作區只做三年，正式資料流程從原始觀測接到磁暴分鐘密度。 [專案範圍](docs/project_memory.md#專案範圍)

## 研究主線

研究依序檢查三個問題：

1. 磁暴期間，地磁活動與大氣密度如何變化？Phase 2 提供三年事件窗口，Phase 3 提供平靜時的密度基準。
2. 能否用地磁與環境資料描述密度響應？Phase 3–5 建立基線並測試修正方法。
3. 密度修正能否改善軌道下降估計？Phase 6 比較三年範圍內的磁暴。

```text
三年資料流程
Phase 0 原始來源
  -> Phase 1 三年合併分鐘資料（十秒 mean 供重建）
  -> Phase 2 三年磁暴事件資料
  -> Phase 3 平靜期、平靜期 R 與平靜密度
  -> Phase 4 三年磁暴密度擬合（一圈平均）

```

三年資料流見[三年資料交接](#三年資料交接)。

Phase 4 用 Phase 1 的同場 L2 密度觀測與 Phase 3 的平靜密度擬合。L2 是 Swarm 的二級資料產品。Phase 5 用三年的平常日子造練習題，學「截止點以前的資料」怎麼預測每場磁暴的密度倍率 R，最後只拿 25 場磁暴考一次。

M0 是作為比較對象的 NRLMSIS 2.0 大氣密度模型。Phase 6 的 M0 直接讀 Phase 3 保存資料；Ridge 密度則來自原 Phase 5 V2（現為 Trial 29）。兩者用同一固定有效比例 `B_eff` 換算半長軸下降，再與精密軌道資料（POD）比較。這是密度到下降的簡化比較，尚未完成完整軌道推進器或 XYZ 位置預報。

Phase 4–6 的既有報告保留研究結果。引用已退役 Phase 0–3 資料的舊流程，需使用當時的程式與資料。

## 已完成的部分

「完成」指該階段的指定工作已結束，不代表物理校準、因果歸因或預報能力已通過驗證。

| 階段 | 已完成內容 | 結果與限制 |
| --- | --- | --- |
| [Phase 0](phases/phase0/README.md) | 三年原始 SQLite 及共用來源整理。 | 封存的資料基礎，無獨立研究結論。 |
| [Phase 1](phases/phase1/README.md) | 三年正式交付為一張合併分鐘表，1,578,240 列、51 欄。十秒 mean 供重建。 | 資料／工程驗收完成，物理衰減率未校準。 |
| [Phase 2](phases/phase2/README.md) | 只讀 Phase 1 合併分鐘表，交付 25 場磁暴的起訖。 | [SQLite 交接規格](phases/phase2/docs/sqlite_handoff.md) |
| [Phase 3](phases/phase3/README.md) | 25 場磁暴前的平靜期與平靜期 R，以及磁暴期間每分鐘的平靜模型密度。 | 使用 Phase 2 的事件分鐘與 Phase 1 的完整 SME、ap、SYM-H 時序。 |
| [Phase 4](phases/phase4/README.md) | Phase 1 地磁與觀測密度、Phase 3 平靜密度的 25 場共同響應擬合。 | 一圈平均密度的整體誤差約 12%。共同響應時間固定為 4.75 小時；使用同場觀測擬合，不是預報。 |
| [Phase 5](phases/phase5/README.md) | 三年每分鐘算一圈 R，用 2,640 個遠離磁暴的練習題訓練 Ridge，只用截止點（t0 - 24 h）以前的資料估每場 R。 | 25 場截止點之後的對數密度 RMSE 0.160，低於 `R_near` 0.168；按 20 組配對比較 11/20 組變好，差距在一個標準誤內。舊的 Phase 5 與 Phase 5 V2 改為 [Trial 28、29](docs/trial_index.md)。 |
| [Phase 6](phases/phase6/reports/phase_6_final_report.md) | 固定 `B_eff`，比較 25 場 M0、Ridge 與 POD 的逐圈下降。 | 每場等權平均誤差只差 0.035 m/orbit，沒有明顯優勢。 |

Phase 6 先算每場的逐圈平均絕對誤差（MAE），再讓 25 場磁暴等權。

| 比較集合 | M0 MAE（m/orbit） | Ridge MAE（m/orbit） | Ridge／M0 勝場 |
| --- | ---: | ---: | ---: |
| Phase 6：25 場 | 5.460 | 5.425 | 15／10 |

平均誤差只差 0.035 m/orbit，現有資料不足以證明 Ridge 有穩定優勢。

## 還沒回答的問題

| 問題 | 現有證據的缺口 |
| --- | --- |
| 磁暴額外造成多少軌道下降？ | Phase 6 主結果比較整個事件窗口，包含背景下降。尚缺經驗證的「沒有這場磁暴時會下降多少」基準，不能直接把總下降歸因於磁暴。 |
| POD 衍生的下降能否當作真實阻力衰減？ | 尚未完成物理校準；可追溯的逐筆軌道品質與機動標記仍不足，不能只靠工程驗收排除其他影響。 |
| 地磁活動到密度峰值的時間差，是否代表同一個響應？ | 目前窗口內各取最大峰，可能配到不同脈衝。峰值時間差是描述性結果，尚非可信的因果延遲。 |
| 修正密度能否穩定改善新事件的下降估計？ | Phase 6 的 M0 與 Ridge 差距極小，三年結果不足以支持採用 Ridge。 |
| 能否在事件發生前預報？ | 現有流程仍含回溯選段、L2 校準與使用未來觀測的環境量，且尚未建立資料發布時間規則。外部事件比較不等於事前預報。 |

這些是目前證據的缺口，不是已核准的新工作包。既有細節與暫緩條件見 [ISSUE.md](ISSUE.md)；方法差異見[公式稽核](reports/formula_audit.md)。

## 文件分工

同一資訊只在負責文件保存完整內容，其他文件只放必要摘要與連結。沿用現有文件，不為每次任務新增一份記憶檔。

| 文件 | 負責內容 | 更新時機 |
| --- | --- | --- |
| [AGENTS.md](AGENTS.md) | 工作規則、寫作要求與資料保護；不放研究進度或規格。 | Anby 要求調整規則，或確認需要跨任務約束時。 |
| 本 README | 研究主線、完成範圍、未回答問題與文件導覽。 | 研究方向或整體結論改變時。 |
| [專案記憶](docs/project_memory.md) | 三年範圍、仍有效的跨任務決策與暫緩工作。 | 決策確認、取代或失效時。 |
| [工作狀態](docs/work_state.md) | 目前任務、已做事項、驗證證據、阻礙與下一步。 | 任務進展或交接時；取代過期狀態，不累積所有舊任務。 |
| 各 Phase README | 該階段目前交付、使用方式與詳細文件入口。 | 該階段入口或交付改變時。 |
| 各 Phase `docs/` | 現在怎麼做、怎麼用：計畫管方法與步驟，規格管欄位契約，血緣管原始輸入與最終輸出，見[血緣索引](docs/data_lineage/README.md)。 | 方法或資料契約經授權變更時。 |
| 各 Phase `reports/` | 某一天查到什麼：數值、驗證與限制的完整證據；見[報告索引](docs/reports.md)及[Trial 索引](docs/trial_index.md)。 | 研究完成或核對結果時；凍結內容不回寫。 |
| 根目錄 `docs/`、`reports/` | 跨 Phase 的文件，分界與各 Phase 相同，見[分界規則](docs/writing_style.md#docs-與-reports-的分界)。 | 同上。 |
| [CATALOG.md](CATALOG.md) | 本機資料庫、程式與文件位置。 | 檔案位置或現行交付改變時。 |
| [OUTPUT.md](OUTPUT.md) | 已發布成果捷徑；不另存完整結果。 | 可公開閱讀的成果改變時。 |
| [ISSUE.md](ISSUE.md) | 已確認但暫不處理的問題及解除條件。 | 問題確認、排程或解決時。 |
| [TIMELOG.md](TIMELOG.md) | 按日期保存當時的決策與執行紀錄。 | 重要變更完成時；舊紀錄不當作現行狀態。 |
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

Graphify 只用來找來源與關係。它不讀取原始觀測或 SQLite 數值，也不能證明資料品質、物理校準或模型優劣。互動頁面使用 CDN，離線環境可能無法載入；可改讀 JSON 或圖報告。

## 執行入口

各 Phase 的程式放在 `code/`，SQLite 在 `data/sqlite/`，報告在 `reports/`，圖在 `figures/`。大型 SQLite 與多數原始檔只存本機，GitHub 可讀成果以 `OUTPUT.md` 為準。

正式程式和 SQLite 的完整位置見[本機檔案目錄](CATALOG.md)。

從專案根目錄、使用固定環境執行。先依所屬首頁確認輸入與設定。建庫程式會取代同名的舊檔；沒有加 `--output` 時，會直接取代正式庫。

```powershell
# Phase 1: publish the unified three-year minute product
.\.orekitvenv\Scripts\python.exe -B -m phases.phase1.code.prep_analysis_minutes --output NEW_MINUTES.sqlite

# Phase 2: publish storm windows from the Phase 1 minute table
.\.orekitvenv\Scripts\python.exe -B -m phases.phase2.code.prep_storm_windows --output NEW_STORMS.sqlite

# Phase 3: publish the quiet period, quiet R and quiet density from Phase 1 and Phase 2
.\.orekitvenv\Scripts\python.exe -B -m phases.phase3.code.prep_quiet_baseline
```

各命令各自讀取設定好的正式 SQLite。若輸出另存，下一步仍依其設定讀取來源。詳細位置見各 Phase 首頁。

一般 Python 依賴見 [requirements.txt](requirements.txt)。Phase 1 的 Orekit 計算另需本機 `.orekitvenv/` 內的 `orekit-jpype`、`jdk4py` 與 `orekit-data`；環境未提交 GitHub。執行細節見 [Phase 1 首頁](phases/phase1/README.md)。

## 三年資料交接

三年範圍從 2023-07-01 UTC 起，到 2026-07-01 UTC 為止，含起日、排除終日。

- Phase 0 的 `swarm_a_raw_2023_2026.sqlite` 包含軌道、太空天氣、地磁、密度四張原始表，以 `time_us` 記錄來源時間。`swarm_a_drivers_2023_2026.sqlite` 包含 SME、GFZ ap 與每日 F10.7 三張來源表。下游只讀這兩份 SQLite。 [Phase 0 Lineage](phases/phase0/docs/lineage/raw_sources_to_sqlite.md)
- Phase 1 讀四張原始表和三張驅動表，加入 SME 和模型天氣。觀測密度與 MSIS 逐筆配對後取分鐘平均。合併分鐘庫是 `swarm_a_analysis_minutes_2023_2026.sqlite`，以 `minute_time_us` 識別每分鐘，缺值留 `NULL`。十秒 mean 供 Phase 1 重建使用。 [Phase 1 Lineage](phases/phase1/docs/lineage/analysis_minutes.md) · [欄位規格](phases/phase1/docs/sqlite_handoff.md)
- Phase 2 用 Phase 1 的 SYM-H 選事件，再按分鐘相位取前 31 圈、後 62 圈。每場只交付編號與起訖。 [Phase 2 Lineage](phases/phase2/docs/lineage/storm_windows.md) · [執行規格](phases/phase2/docs/plans/phase_2_execution_plan.md)
- Phase 3 找出每場磁暴之前的平靜期並算出平靜期 R，再按 Phase 2 的窗口用分鐘代表位置及太陽資料算平靜模型密度。 [Phase 3 正式交付](phases/phase3/README.md#正式交付)
- Phase 4 用 Phase 1 的完整 SME 時序與觀測密度，及 Phase 3 的平靜密度，先取以前一整圈的平均，再做共同響應擬合。 [Phase 4 正式交付](phases/phase4/README.md#正式交付)
