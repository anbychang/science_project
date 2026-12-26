# Phase 6 重建來源隔離重跑驗證

日期：2026-12-20。使用固定 `.orekitvenv/Scripts/python.exe` 與原研究方法；未放寬容差，未重跑 density／Ridge。來源是明示 `rebuilt` 的重建庫，不是找回原始歷史庫。

狀態：[done] 本報告範圍的隔離重跑與逐欄比較完成。執行前已記錄來源與保存結果的 size／mtime，結束後逐項核對未變。

- P6.4：25 場、2,262 圈；全部 key、chunk、版本、模型預測與勝負標籤相同。2,167 圈有數值差，最大為 `3.4458935260772705e-08 m`；不能宣稱逐位元一致。
- P6.1：1,096 天 DNSAPOD、3,151,490 筆有效 density、9,469,438 筆 usable POD；1,575,708 列 minute pairs 全欄完全相同。
- 兩庫 metadata 只改 `phase1_database` 來源路徑，明示改用重建庫。

P6.4 差異直接出現在重建的逐圈 POD mean，並傳入 observed delta 與 error；模型預測欄未變。其量級與浮點聚合差異相容，但未找回原始 iter5000 庫，不能把浮點運算順序認定為已證明的唯一原因。保留差異，不修改方法或容差。

重建來源：`phases/phase1/data/sqlite/swarm_a_legacy_2023_2026_rebuilt.sqlite`。比較輸入：`phases/phase6/data/sqlite/swarm_a_phase6_4_decay_comparison_v1.sqlite`，唯讀開啟。
隔離輸出：`phases/phase6/data/sqlite/rebuilt_2023_2026/`（2026-12-26 已刪除，因為它是重複的驗證複本）。DNSAPOD manifest 共 1096 天，原 `load_manifest` 的檔案、日期及 SHA-256 驗證通過。

## 逐鍵逐欄比較

### `phase6_4_orbit_event_summary_v1`

保存列數 25；重建列數 25。共同 key 25；只在保存庫 0；只在重建庫 0；共同 key 中有差異 24 列。

| 欄位 | 差異列數 | 最大絕對數值差 |
| --- | ---: | ---: |
| `m0_mean_error_m` | 23 | 1.637490143480136e-10 |
| `m0_mean_absolute_error_m` | 24 | 2.6056108382022103e-09 |
| `m0_median_absolute_error_m` | 23 | 2.2351741790771484e-08 |
| `m0_root_mean_square_error_m` | 24 | 2.898634221537577e-09 |
| `ridge_mean_error_m` | 23 | 1.637490143480136e-10 |
| `ridge_mean_absolute_error_m` | 24 | 2.7530298041256174e-09 |
| `ridge_median_absolute_error_m` | 21 | 2.2351741790771484e-08 |
| `ridge_root_mean_square_error_m` | 24 | 2.9047697580608656e-09 |
| `mae_margin_m` | 23 | 1.4123360259077344e-09 |

### `phase6_4_orbit_score_metadata_v1`

保存列數 8；重建列數 8。共同 key 8；只在保存庫 0；只在重建庫 0；共同 key 中有差異 1 列。

| 欄位 | 差異列數 | 最大絕對數值差 |
| --- | ---: | ---: |
| `value` | 1 | 文字／NULL |

`value` 首筆文字／NULL 差異：`[('phase1_database',), 'phases\\phase1\\data\\sqlite\\swarm_a_analysis_2023_2026_p1_5_iter5000.sqlite', 'phases\\phase1\\data\\sqlite\\swarm_a_legacy_2023_2026_rebuilt.sqlite']`。

### `phase6_4_orbit_score_v1`

保存列數 2262；重建列數 2262。共同 key 2262；只在保存庫 0；只在重建庫 0；共同 key 中有差異 2167 列。

| 欄位 | 差異列數 | 最大絕對數值差 |
| --- | ---: | ---: |
| `previous_pod_mean_a_m` | 2043 | 2.3283064365386963e-08 |
| `current_pod_mean_a_m` | 2042 | 2.3283064365386963e-08 |
| `observed_orbit_delta_a_m` | 2067 | 3.4458935260772705e-08 |
| `m0_error_m` | 2067 | 3.4458935260772705e-08 |
| `ridge_error_m` | 2067 | 3.4458935260772705e-08 |

### `phase6_4_orbit_summary_v1`

保存列數 2；重建列數 2。共同 key 2；只在保存庫 0；只在重建庫 0；共同 key 中有差異 2 列。

| 欄位 | 差異列數 | 最大絕對數值差 |
| --- | ---: | ---: |
| `mean_error_m` | 2 | 1.852767939070077e-11 |
| `mean_absolute_error_m` | 2 | 3.2732128119050685e-10 |
| `median_absolute_error_m` | 2 | 5.587935447692871e-09 |
| `root_mean_square_error_m` | 2 | 3.068745257905903e-11 |

### `phase6_4_storm_summary_v1`

保存列數 1；重建列數 1。共同 key 1；只在保存庫 0；只在重建庫 0；共同 key 中有差異 1 列。

| 欄位 | 差異列數 | 最大絕對數值差 |
| --- | ---: | ---: |
| `m0_macro_mean_orbit_mae_m` | 1 | 1.1755396656099038e-10 |
| `ridge_macro_mean_orbit_mae_m` | 1 | 3.247846436238433e-10 |

### `phase6_1_l2_pod_minute_metadata_v1`

保存列數 6；重建列數 6。共同 key 6；只在保存庫 0；只在重建庫 0；共同 key 中有差異 1 列。

| 欄位 | 差異列數 | 最大絕對數值差 |
| --- | ---: | ---: |
| `value` | 1 | 文字／NULL |

`value` 首筆文字／NULL 差異：`[('phase1_database',), 'phases\\phase1\\data\\sqlite\\swarm_a_analysis_2023_2026_p1_5_iter5000.sqlite', 'phases\\phase1\\data\\sqlite\\swarm_a_legacy_2023_2026_rebuilt.sqlite']`。

### `phase6_1_l2_pod_minute_pair_v1`

保存列數 1575708；重建列數 1575708。共同 key 1575708；只在保存庫 0；只在重建庫 0；共同 key 中有差異 0 列。

全部欄位完全相同；最大數值差為 0。

## 來源與保存結果保護

下列檔案前後 `{size_bytes, mtime_ns}` 完全相同；1096 份 DNSAPOD ZIP 的 size／mtime 亦無變化。此檢查不宣稱原保存結果等於已重新校準。

| 檔案 | size_bytes | mtime_ns |
| --- | ---: | ---: |
| `phases\phase1\data\sqlite\swarm_a_legacy_2023_2026_rebuilt.sqlite` | 1646080000 | 1797737407093973900 |
| `phases\phase6\data\sqlite\swarm_a_phase6_4_decay_comparison_v1.sqlite` | 46235648 | 1793531166641663700 |
| `phases\phase6\data\sqlite\swarm_a_phase6_4_orbit_scores_v1.sqlite` | 544768 | 1793546401280985200 |
| `phases\phase6\data\sqlite\swarm_a_phase6_1_l2_minute_pairs_v1.sqlite` | 308563968 | 1793454992908268600 |
| `phases\phase0\data\raw\swarm_density_pod\manifest_dnsapod_20230701_20260630.json` | 496714 | 1792691386127792300 |

差異保留原樣。重建來源的 chunk／方法與保存資料不一致時，不以改標籤或數值容差強行視為同一歷史版本。
