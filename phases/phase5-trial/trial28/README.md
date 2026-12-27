# Phase 5 Trial 28：原 Phase 5，無同場 L2 的 GPR 終版判定與實驗紀錄

共用術語與符號：[GLOSSARY.md](../../../GLOSSARY.md)。

本資料夾原是 Phase 5 主線，2026-12-27 改為 Trial 28；新的主線見 [Phase 5](../../phase5/README.md)。內容與資料都沒有改，只更新了路徑。下文的「Phase 5」指本資料夾。R 的舊計畫書 `docs/plans/phase_5_execution_plan.md` 與 Trial 14–22 的總報告 `reports/phase_5_r_estimate_report.md` 也在這裡。[Phase 6](../../phase6/README.md) 仍讀本資料夾的 `data/sqlite/swarm_a_phase5_pooled_orbit_gpr_v1.sqlite`。

狀態：[done: negative]。Phase 5 終版以「目標磁暴整場沒有可用 L2」為條件。Trial10--Trial13 的留場核對未找到可採用的 GPR 修正；**目前沒有部署用的無 L2 密度終版**。Phase 4 D-model 是已保存的描述性基線，但事件參數曾用同場 L2 擬合，不能直接移用到這個目標條件。各 Trial 的原始數據、程式與圖保留供核對。

本階段原名 Phase 4，現已整套改名為 Phase 5。既有 SQLite 表名、分析資料檔名與模型 `algorithm_version` 中的 `phase4` 保留為原實驗識別碼；它們不是另一套仍需執行的 Phase 4。搬遷不改動既有數據與模型內容。

先讀[Phase 5 最終報告](reports/phase_5_report.md)，看無同場 L2 時的證據、決定與限制。[Trial1--Trial13 整合報告](reports/phase_5_trial1_13_report.md)按實驗順序解釋每一步並附圖。Trial9 用上一圈 L2 得到的正向結果保留為**不同資料條件的歷史實驗**，不是本終版的修正入口。

## Trial 導覽

各 Trial 的資料條件、方法、結果與報告見[Trial 索引](../../../docs/trial_index.md)；試驗脈絡與圖見[整合報告](reports/phase_5_trial1_13_report.md)。不同 L2 可用條件的試驗不能直接排名。

## 終版使用規則

| 目標場可用資料 | Phase 5 決定 |
| --- | --- |
| 整場沒有 Swarm-A L2 | 不套用 Trial9；不採用 Trial10--Trial12 的 GPR 修正。現有 Phase 3 M1 和 Phase 4 D-model 的事件參數都曾使用同場 L2，不能直接改名為無 L2 基線。 |
| 已有上一圈 Swarm-A L2 | Trial9 曾在這個條件下得到 0.03926 的留場對數 RMSE，低於直接沿用上一圈的 0.04211；它是歷史的條件性方法，不是本終版。 |

完整分數與同圈核對見[最終報告](reports/phase_5_report.md)及[Trial13 報告](../trial13/reports/trial13_m1_gpr_final_audit.md)。重現用 SQLite 與程式依報告，不在首頁另存分數表。

## 歷史 Trial9 輸出

本目錄 `code/prep_phase5_direct_gpr.py`、`code/prep_phase5_density_overview.py`、`data/sqlite/swarm_a_phase5_pooled_orbit_gpr_v1.sqlite`、`data/models/` 與 `figures/phase5_density_25storm_overview.png` 重現的是**有上一圈 L2**的 Trial9 延伸版。原檔保留供查核，不作無 L2 終版的推論入口。[歷史資料血緣](docs/lineage/phase5_pooled_orbit_gpr.md)記錄來源、欄位與相位錨點。

`code/` 也保留 Trial1--Trial5 的共用計算程式；[原 Trial1--Trial7 計畫](docs/plans/PLAN.md)是歷史方法紀錄。這些檔案與 Trial9 模型都不因終版判定而刪除；它們的數字不能被改稱為整場無 L2 的修正效果。
