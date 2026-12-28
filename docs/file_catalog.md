# 本機檔案目錄

本頁只列位置與查找入口。研究現況見 [README](../README.md)，欄位與使用方式依各 Phase 首頁及規格。SQLite 與多數原始檔只存本機；以下程式碼路徑以專案根目錄為基準。

## 資料與程式

| 用途 | 本機位置 | 使用入口 |
| --- | --- | --- |
| 原始來源檔 | `phases/phase0/data/raw/` | [Phase 0](../phases/phase0/README.md) |
| SME 日檔清單（SuperMAG、CDPP） | `phases/phase0/data/raw/sme/manifest_sme.json`、`phases/phase0/data/raw/sme_cdpp/manifest_sme_cdpp.json` | [Phase 0 來源](../phases/phase0/execution_plan.md#來源檔清單) |
| POD、地磁、DNSAPOD 檔案清單 | `phases/phase0/data/raw/swarm_a_pod/manifest_swarm_a_pod.json`、`phases/phase0/data/raw/geomagnetic/manifest_geomagnetic.json`、`phases/phase0/data/raw/swarm_density_pod/manifest_dnsapod_20140701_20260930.json` | [Phase 0 來源](../phases/phase0/execution_plan.md#來源檔清單) |
| Phase 0 範圍（2014-07-01 至 `LAST_DAY`） | `phases/phase0/code/data/project_range.py` | [project_range.py](../phases/phase0/code/data/project_range.py) |
| raw SQLite | `phases/phase0/data/sqlite/swarm_a_raw_2014_2026.sqlite` | [Phase 0 交接規格](../phases/phase0/sqlite_handoff.md) |
| 驅動 SQLite（SME、GFZ ap、F10.7） | `phases/phase0/data/sqlite/swarm_a_drivers_2014_2026.sqlite` | [Phase 0 交接規格](../phases/phase0/sqlite_handoff.md) |
| Phase 1 重建用十秒 mean | `phases/phase1/data/sqlite/swarm_a_mean_features_2014_2026.sqlite` | [十秒 mean 血緣](../phases/phase1/orbit_mean_10s_lineage.md) |
| Phase 1 正式一分鐘表 | `phases/phase1/data/sqlite/swarm_a_analysis_minutes_2014_2026.sqlite` | [Phase 1](../phases/phase1/README.md#正式交付) |
| 三年磁暴窗口 | `phases/phase2/data/sqlite/swarm_a_storm_windows_2023_2026.sqlite` | [Phase 2](../phases/phase2/README.md) |
| Phase 3 三年平靜基準 | `phases/phase3/data/sqlite/swarm_a_phase3_quiet_baseline_2023_2026.sqlite` | [Phase 3](../phases/phase3/README.md#正式交付) |
| Phase 4 三年磁暴密度擬合 | `phases/phase4/data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite` | [Phase 4](../phases/phase4/README.md) |
| Phase 4 A、4 B 保存研究 | `phases/phase4-a/data/sqlite/swarm_a_phase4_a_storm_tau.sqlite`、`phases/phase4-b/data/sqlite/swarm_a_phase4_b_shared_tau.sqlite`、`swarm_a_phase4_b_tau_grid.sqlite` | [Phase 4 A](../phases/phase4-a/README.md)、[Phase 4 B](../phases/phase4-b/README.md) |
| Phase 5 一圈倍率庫（本階段使用） | `phases/phase5/data/sqlite/swarm_a_phase5_orbit_r_2023_2026.sqlite` | [Phase 5 檔案與鍵](../phases/phase5/sqlite_handoff.md#檔案與鍵) |
| Phase 5 倍率估計庫 | `phases/phase5/data/sqlite/swarm_a_phase5_r_history_2023_2026.sqlite` | [Phase 5 正式交付](../phases/phase5/README.md#正式交付) |
| Phase 6 有效比例庫（本階段使用） | `phases/phase6/data/sqlite/swarm_a_phase6_beff_2023_2026.sqlite` | [Phase 6 檔案與鍵](../phases/phase6/sqlite_handoff.md#檔案與鍵) |
| Phase 6 磁暴下降庫 | `phases/phase6/data/sqlite/swarm_a_phase6_storm_decay_2023_2026.sqlite` | [Phase 6 正式交付](../phases/phase6/README.md#正式交付) |
| Phase 7 外部驗證分數 | `phases/phase7/data/sqlite/swarm_a_phase7_storm_scores.sqlite` | [Phase 7](../phases/phase7/README.md) |

各 Phase 的 README 指向實際存在的檔案及正式交付。目錄與文件格式見 [Phase 檔案與交接格式](writing_style.md#正式-phase-檔案與交接格式)。

## Phase 0–7 正式程式

| 用途 | 入口 |
| --- | --- |
| Phase 0 原始四表 | [prep_raw_database.py](../phases/phase0/code/data/database/prep_raw_database.py) |
| Phase 0 驅動三表 | [prep_driver_database.py](../phases/phase0/code/data/database/prep_driver_database.py) |
| Phase 0 原始檔清單 | [source_manifest.py](../phases/phase0/code/data/database/source_manifest.py) |
| Phase 0 軌道時間從 GPS 換成 UTC | [calc_pod_gps_to_utc.py](../phases/phase0/code/calculation/pod/calc_pod_gps_to_utc.py) |
| Phase 0 軌道座標從 ITRF 換成 GCRF | [calc_pod_itrf_to_gcrf.py](../phases/phase0/code/calculation/pod/calc_pod_itrf_to_gcrf.py) |
| Phase 1 正式分鐘表 | [prep_analysis_minutes.py](../phases/phase1/code/prep_analysis_minutes.py) |
| Phase 1 重建用十秒平均軌道 | [prep_orbit_mean_10s.py](../phases/phase1/code/prep_orbit_mean_10s.py) |
| Phase 1 重建用軌道與天氣分鐘 | [prep_orbit_weather_minutes.py](../phases/phase1/code/prep_orbit_weather_minutes.py) |
| Phase 1 分鐘表不理想值的讀取檢查 | [minute_limits.py](../phases/phase1/code/minute_limits.py) |
| Phase 2 磁暴起訖 | [prep_storm_windows.py](../phases/phase2/code/prep_storm_windows.py) |
| Phase 2 依 SYM-H 辨識磁暴 | [calc_symh_storm_events.py](../phases/phase2/code/calc_symh_storm_events.py) |
| Phase 3 平靜期、平靜期 R 與平靜密度 | [prep_quiet_baseline.py](../phases/phase3/code/prep_quiet_baseline.py) |
| Phase 3 平靜期規則 | [calc_quiet_period.py](../phases/phase3/code/calc_quiet_period.py) |
| SME 響應（Phase 3、Phase 4 共用）與逐圈平均 | [calc_sme_filter_and_orbit_average.py](../phases/phase3/code/calc_sme_filter_and_orbit_average.py) |
| Phase 4 三年磁暴密度擬合 | [prep_storm_fit.py](../phases/phase4/code/prep_storm_fit.py) |
| Phase 4 以後共用的一圈平均 | [calc_orbit_average.py](../phases/phase4/code/calc_orbit_average.py) |
| Phase 5 一圈倍率庫 | [prep_orbit_r.py](../phases/phase5/code/prep_orbit_r.py) |
| Phase 5 倍率估計庫 | [prep_r_history.py](../phases/phase5/code/prep_r_history.py) |
| Phase 6 有效比例庫 | [prep_beff.py](../phases/phase6/code/prep_beff.py) |
| Phase 6 磁暴下降庫 | [prep_storm_decay.py](../phases/phase6/code/prep_storm_decay.py) |
| Phase 7 外部驗證分數庫 | [prep_phase7_scores.py](../phases/phase7/code/prep_phase7_scores.py) |
| Phase 7 逐場下降圖 | [prep_phase7_figures.py](../phases/phase7/code/prep_phase7_figures.py) |

## 文件入口

文件職責與更新時機見 [README 分工表](../README.md#文件分工)。成果捷徑見 [OUTPUT](outputs.md)，完整報告見[報告索引](reports.md)，資料來源見[血緣索引](data_lineage/README.md)。

程式與文件關係從 [README 關係圖入口](../README.md#關係圖入口)進入；各圖輸出位於專案根目錄或所屬 Phase 的 `graphify-out/`。
