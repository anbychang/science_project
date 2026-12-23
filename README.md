# Swarm-A 磁暴與軌道衰減研究

研究目標是釐清地磁暴與 Swarm-A 軌道衰減的關係。目前已完成事件資料整理、密度響應建模，以及密度換算軌道下降的比較。**尚未建立可驗證的「磁暴額外造成多少下降」結論，也未證明修正密度能穩定改善軌道下降估計。**

三年資料流程從原始觀測接到磁暴分鐘密度。

## 研究主線

研究依序檢查三個問題：

1. 磁暴期間，地磁活動與大氣密度如何變化？Phase 2 提供三年事件窗口，Phase 3 比較分鐘密度。
2. 能否用地磁與環境資料描述密度響應？Phase 3–5 建立基線並測試修正方法。
3. 密度修正能否改善軌道下降估計？Phase 6 比較開發事件，Phase 7 檢查五場外部事件。

```text
三年資料流程
Phase 0 原始來源
  -> Phase 1 三年合併分鐘資料（mean 另作精確時刻查核）
  -> Phase 2 三年磁暴事件資料
  -> Phase 3 磁暴分鐘密度
  -> Phase 4 三年分鐘密度擬合

已保存的研究流程（使用各研究原有來源）
歷史 Phase 2／3 -> Phase 4 v2 描述性密度基線
  -> Phase 5 V2 Ridge 密度候選
  -> Phase 6 與 M0 比較軌道下降
  -> Phase 7 五場外部事件比較
```

三年資料流見[三年資料交接](#三年資料交接)。

Phase 4 使用 Phase 3 的同場 L2 密度觀測擬合。L2 是 Swarm 的二級資料產品。Phase 5 V2 再嘗試估計事件密度倍率，所用 25 場也參與特徵選擇。

M0 是作為比較對象的 NRLMSIS 2.0 大氣密度模型。Phase 6 的 M0 直接讀 Phase 3 保存資料；Ridge 密度則來自 Phase 5 V2。兩者用同一固定有效比例 `B_eff` 換算半長軸下降，再與精密軌道資料（POD）比較。這是密度到下降的簡化比較，尚未完成完整軌道推進器或 XYZ 位置預報。

歷史分支分開保留：Phase 3 M1 是歷史基線；Phase 4 v1 供歷史比較與舊 Phase 5 使用。舊 Phase 5 的 GPR 試驗不屬於 Phase 5 V2 Ridge 主線，不能混用版本或分數。

## 已完成的部分

「完成」指該階段的指定工作已結束，不代表物理校準、因果歸因或預報能力已通過驗證。

| 階段 | 已完成內容 | 結果與限制 |
| --- | --- | --- |
| [Phase 0](phases/phase0/README.md) | 三年與十二年原始 SQLite 及共用來源整理。 | 封存的資料基礎，無獨立研究結論。 |
| [Phase 1](phases/phase1/README.md) | 三年正式交付為一張合併分鐘表，1,578,240 列、51 欄；mean 另作精確時刻輔助。 | 資料／工程驗收完成，物理衰減率未校準。 |
| [Phase 2](phases/phase2/README.md) | 只讀 Phase 1 合併分鐘表，交付 25 場磁暴的起訖。 | [SQLite 交接規格](phases/phase2/docs/sqlite_handoff.md) |
| [Phase 3](phases/phase3/README.md) | 三年 25 場的觀測、完整模型和平靜模型分鐘密度。 | 使用 Phase 2 的事件分鐘與 Phase 1 的完整 SME 時序。 |
| [Phase 4](phases/phase4/README.md) | Phase 1 地磁與 Phase 3 分鐘密度的 25 場共同響應擬合。 | 共同響應時間 4.91 小時，使用同場觀測。 |
| [Phase 5](phases/phase5/reports/phase_5_report.md) | Trial1–13 的 GPR 試驗及統一核對。 | 整場沒有目標 L2 時，已測修正未勝過 M1，沒有可採用的無 L2 終版。Trial9 需要上一圈 L2，保留為不同條件的歷史結果。 |
| [Phase 5 V2](phases/phase5-v2/README.md) | 固定三因素 Ridge 估計事件密度倍率，產出留場密度候選。 | 探索性結果；同批事件參與特徵選擇，尚未支持正式採用。 |
| [Phase 6](phases/phase6/reports/phase_6_final_report.md) | 固定 `B_eff`，比較 25 場 M0、Ridge 與 POD 的逐圈下降。 | 每場等權平均誤差只差 0.035 m/orbit，沒有明顯優勢。 |
| [Phase 7](phases/phase7/reports/five_storm_orbit_scores.md) | 固定既有模型與比例，比較五場外部事件、453 個圈間區間。 | 平均誤差只差約 0.005 m/orbit，未顯示穩定改善；仍是回溯性比較。 |

Phase 6／7 的主要指標是每場逐圈平均絕對誤差（MAE）：先算各場誤差，再讓每場磁暴等權。圈數是底層資料量，不是獨立磁暴數。

| 比較集合 | M0 MAE（m/orbit） | Ridge MAE（m/orbit） | Ridge／M0 勝場 |
| --- | ---: | ---: | ---: |
| Phase 6：25 場 | 5.460 | 5.425 | 15／10 |
| Phase 7：五場外部事件 | 5.309 | 5.304 | 4／1 |

兩組結果的改善量都很小。勝場較多不足以證明 Ridge 有穩定優勢；兩組也不是相同驗證條件，不能直接比較分數高低。Phase 7 排除 2018 年舊試算，且未將五場回灌訓練。

## 還沒回答的問題

| 問題 | 現有證據的缺口 |
| --- | --- |
| 磁暴額外造成多少軌道下降？ | Phase 6 主結果比較整個事件窗口，包含背景下降。尚缺經驗證的「沒有這場磁暴時會下降多少」基準，不能直接把總下降歸因於磁暴。 |
| POD 衍生的下降能否當作真實阻力衰減？ | 尚未完成物理校準；可追溯的逐筆軌道品質與機動標記仍不足，不能只靠工程驗收排除其他影響。 |
| 地磁活動到密度峰值的時間差，是否代表同一個響應？ | 目前窗口內各取最大峰，可能配到不同脈衝。峰值時間差是描述性結果，尚非可信的因果延遲。 |
| 修正密度能否穩定改善新事件的下降估計？ | Phase 6／7 的 M0 與 Ridge 差距極小，外部事件僅五場；現有證據不足以採用 Ridge。 |
| 能否在事件發生前預報？ | 現有流程仍含回溯選段、L2 校準與使用未來觀測的環境量，且尚未建立資料發布時間規則。外部事件比較不等於事前預報。 |

這些是目前證據的缺口，不是已核准的新工作包。既有細節與暫緩條件見 [ISSUE.md](ISSUE.md)；方法差異見[公式稽核](docs/formula_audit.md)。

## 文件分工

同一資訊只在負責文件保存完整內容，其他文件只放必要摘要與連結。沿用現有文件，不為每次任務新增一份記憶檔。

| 文件 | 負責內容 | 更新時機 |
| --- | --- | --- |
| [AGENTS.md](AGENTS.md) | 工作規則、寫作要求與資料保護；不放研究進度或規格。 | Anby 要求調整規則，或確認需要跨任務約束時。 |
| 本 README | 研究主線、完成範圍、未回答問題與文件導覽。 | 研究方向或整體結論改變時。 |
| [專案記憶](docs/project_memory.md) | 仍有效的跨任務決策、理由與依據；不複製規則或詳細規格。 | 決策確認、取代或失效時。 |
| [工作狀態](docs/work_state.md) | 目前任務、已做事項、驗證證據、阻礙與下一步。 | 任務進展或交接時；取代過期狀態，不累積所有舊任務。 |
| 各 Phase README | 該階段目前交付、使用方式與詳細文件入口。 | 該階段入口或交付改變時。 |
| 各 Phase 計畫、規格與血緣 | 計畫管執行順序與方法；規格管欄位契約；血緣管原始輸入與最終輸出，見[血緣索引](docs/data_lineage/README.md)。 | 方法或資料契約經授權變更時。 |
| 各 Phase 報告與 Trial 報告 | 方法、數值、驗證與限制的完整證據；見[報告索引](docs/reports.md)及[Trial 索引](docs/trial_index.md)。 | 研究完成或核對結果時；凍結內容不回寫。 |
| [CATALOG.md](CATALOG.md) | 本機資料庫、程式與文件位置。 | 檔案位置或現行交付改變時。 |
| [OUTPUT.md](OUTPUT.md) | 已發布成果捷徑；不另存完整結果。 | 可公開閱讀的成果改變時。 |
| [ISSUE.md](ISSUE.md) | 已確認但暫不處理的問題及解除條件。 | 問題確認、排程或解決時。 |
| [TIMELOG.md](TIMELOG.md) | 按日期保存當時的決策與執行紀錄。 | 重要變更完成時；舊紀錄不當作現行狀態。 |
| [GLOSSARY.md](GLOSSARY.md)、[VARIABLES.md](VARIABLES.md)、[公式稽核](docs/formula_audit.md) | 術語、符號與單位，以及公式核對證據。 | 定義或稽核結果改變時。 |
| [寫作規則](docs/writing_style.md)、[血緣規則](docs/data_lineage/RULES.md) | 表達與排版，以及血緣專用格式；不另存 Phase 現況或欄位規格。 | 寫作要求變更時。 |
| [跨 Phase 方法比較](docs/method_comparison.md) | 不同版本的比較前提與限制；不另列進度或分數。 | 比較條件改變時。 |

接續工作先讀專案記憶與工作狀態，再依任務讀所屬 Phase 的現行文件。資訊衝突時，核對當次授權、現行契約及實際輸出；不能只因記憶檔較新就覆蓋研究契約。

任務完成後，將可重用的決策與理由留在專案記憶，詳細證據放在所屬報告；工作狀態只留交接摘要與連結。決策被取代時，先保留必要歷史依據，再移除失效摘要。原始資料、Trial 與凍結成果仍依資料保護規則處理。

## 關係圖入口

查文件分工與跨 Phase 導覽，先用專案總圖；查某一階段的程式細節，再用該階段圖。圖的範圍、來源指紋與限制以各自圖報告為準。

| 範圍 | 互動圖 | 圖報告 |
| --- | --- | --- |
| 全專案程式與文件導覽 | [專案總圖](graphify-out/graph.html) | [總圖報告](graphify-out/GRAPH_REPORT.md) |
| 三年 Phase 0–2 資料流程 | [跨階段圖](docs/phase0_to_2/graphify-out/graph.html) | [三年資料交接](#三年資料交接) |
| Phase 0 共用來源 | [Phase 0 圖](phases/phase0/graphify-out/graph.html) | [圖報告](phases/phase0/graphify-out/GRAPH_REPORT.md) |
| Phase 1 分鐘資料準備 | [Phase 1 圖](phases/phase1/graphify-out/graph.html) | [圖報告](phases/phase1/graphify-out/GRAPH_REPORT.md) |
| Phase 2 三年事件分析 | [Phase 2 圖](phases/phase2/graphify-out/graph.html) | [圖報告](phases/phase2/graphify-out/GRAPH_REPORT.md) |
| Phase 3 分鐘密度 | [Phase 3 圖](phases/phase3/graphify-out/graph.html) | [圖報告](phases/phase3/graphify-out/GRAPH_REPORT.md) |
| Phase 4 分鐘密度擬合 | [Phase 4 圖](phases/phase4/graphify-out/graph.html) | [圖報告](phases/phase4/graphify-out/GRAPH_REPORT.md) |

Graphify 只用來找來源與關係。它不讀取原始觀測或 SQLite 數值，也不能證明資料品質、物理校準或模型優劣。互動頁面使用 CDN，離線環境可能無法載入；可改讀 JSON 或圖報告。

## 執行入口

各 Phase 的程式放在 `code/`，SQLite 在 `data/sqlite/`，報告在 `reports/`，圖在 `figures/`。大型 SQLite 與多數原始檔只存本機，GitHub 可讀成果以 `OUTPUT.md` 為準。

三年 Phase 1 正式分鐘交付為 `swarm_a_analysis_minutes_2023_2026.sqlite`；Phase 2 的磁暴窗口為 `swarm_a_storm_windows_2023_2026.sqlite`。

從專案根目錄、使用固定環境執行。以下輸出檔須尚不存在；先依所屬首頁確認輸入與設定。

```powershell
# Phase 1: publish the unified three-year minute product
.\.orekitvenv\Scripts\python.exe -B -m phases.phase1.code.prep_analysis_inputs --output NEW_MINUTES.sqlite

# Phase 2: build storm data from its configured Phase 1 sources
.\.orekitvenv\Scripts\python.exe -B -m phases.phase2.code.prep_storm_analysis --output NEW_STORMS.sqlite
```

第二個命令使用其設定的 Phase 1 來源，不會自動改讀第一個命令的新檔。輸入設定、十二年流程及其他研究的重算方式依各自 Phase 首頁，不以這兩個命令取代。

一般 Python 依賴見 [requirements.txt](requirements.txt)。Phase 1 的 Orekit 計算另需本機 `.orekitvenv/` 內的 `orekit-jpype`、`jdk4py` 與 `orekit-data`；環境未提交 GitHub。執行細節見 [Phase 1 首頁](phases/phase1/README.md)。

## 三年資料交接

三年涵蓋 2023-07-01 至 2026-07-01 UTC，含起日。 [跨階段圖](docs/phase0_to_2/graphify-out/graph.html) · [圖報告](docs/phase0_to_2/graphify-out/GRAPH_REPORT.md)

- Phase 0 的 `swarm_a_raw_2023_2026.sqlite` 包含軌道、太空天氣、地磁、密度四張原始表，以 `time_us` 記錄來源時間。 [Phase 0 Lineage](phases/phase0/docs/lineage/raw_sources.md)
- Phase 1 讀四張原始表，加入 SME 和模型天氣。觀測密度與 MSIS 逐筆配對後取分鐘平均。合併分鐘庫是 `swarm_a_analysis_minutes_2023_2026.sqlite`，以 `minute_time_us` 識別每分鐘，缺值留 `NULL`。十秒 mean 供精確時刻查核。 [Phase 1 Lineage](phases/phase1/docs/lineage/minute_features.md) · [欄位規格](phases/phase1/docs/sqlite_handoff.md)
- Phase 2 用 Phase 1 的 SYM-H 選事件，再按分鐘相位取前 31 圈、後 62 圈。每場只交付編號與起訖。 [Phase 2 Lineage](phases/phase2/docs/lineage/storm_analysis.md) · [執行規格](phases/phase2/docs/plans/phase_2_execution_plan.md)
- Phase 3 按 Phase 2 的窗口從 Phase 1 取分鐘資料，用分鐘代表位置及太陽資料算平靜模型密度。 [Phase 3 現行交付](phases/phase3/README.md#現行交付)
- Phase 4 用 Phase 1 的完整 SME 時序及 Phase 3 的分鐘密度做共同響應擬合。 [Phase 4 現行交付](phases/phase4/README.md#正式交付)
