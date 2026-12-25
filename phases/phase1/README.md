# Phase 1：把所有資料對齊成一張分鐘表

狀態：[done]。

## 這個階段做什麼

Phase 0 的資料取樣間隔不同：軌道每 10 秒、密度每 30 秒、地磁每 1 分鐘、天氣每 3 小時。Phase 1 把它們對齊到同一個時間格，做成「一分鐘一列」的表。後面的階段只要讀這張表，就能取得同一分鐘的軌道、地磁、天氣和密度。

Phase 1 另外做兩項計算：

- **平均軌道根數**（表中的 `mean_*` 欄）：從位置和速度算出軌道的大小、形狀與方向，並扣除地球扁率等造成的部分週期變化。
- **模型密度**：在每筆密度觀測的時間和位置，用 NRLMSIS 2.0 大氣模型算出對應的密度，方便和觀測比較。

```text
Phase 0 原始庫 -> 十秒平均軌道（只供重建） -+
Phase 0 原始庫（地磁、天氣、密度）         -+-> 一張三年分鐘表 -> Phase 2、3、4
Phase 0 驅動庫（SME、ap、F10.7）           -+
```

## 正式交付

唯一正式交付是[三年一分鐘 SQLite](data/sqlite/swarm_a_analysis_minutes_2023_2026.sqlite)。

| 檔案 | 表 | 列／欄 |
| --- | --- | ---: |
| `swarm_a_analysis_minutes_2023_2026.sqlite` | `swarm_a_minute_features` | 1,578,240／51 |

- 範圍是 UTC `[2023-07-01,2026-07-01)`。每分鐘都有一列；沒有資料的欄位留 NULL，不補造觀測。
- 同一個檔案另有 `feature_metadata`，只記錄方法和來源，不是觀測資料。
- 表中有兩種密度。`rho_l2_kg_m3` 是觀測值，`rho_msis_kg_m3` 是模型值，不能混用。
- 兩種密度都是 `[t−30秒,t+30秒)` 內的平均，只採用觀測與模型都有值的樣本。

## 使用前要知道

1. **大部分分鐘都完整，但不是全部。** 9 個主要欄位全部有值的分鐘占 94.6%。
2. **2026-04-30 以後不要用 SME。** 測站逐漸減少，2026-05-07 02:35 以後完全沒有資料。25 場磁暴都在這之前結束。
3. **表中的 7 個 Ap 欄不是 MSIS 實際用的 Ap。** MSIS 在建表時直接從 Phase 0 取 ap。Phase 3 只用其中的 `ap_now`，也就是當下那 3 小時的 ap，用來挑平靜期。現行程式只輸出 `ap_now`，不再輸出其他 6 欄。
4. **不要直接比較單一分鐘的修正半長軸（`mean_semi_major_axis_m`）。** 它仍有約 60 m 的短週期殘差，要先做一圈軌道平均。
5. **`ae_nt` 幾乎全是即時速報值**，不是最終值。

程式讀表前先呼叫 [`check_minute_use`](code/minute_limits.py)。用到第 2 至 5 點的欄位時，它會報錯。完整說明見[交接規格](docs/sqlite_handoff.md#使用前的檢查)與[差距報告](reports/minute_table_against_ideal.md)。

## 重跑

Anby 於 2026-12-25 決定不重建正式分鐘表。需要試跑時，從專案根目錄輸出到新檔名：

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase1.code.prep_analysis_minutes --output NEW_MINUTES.sqlite
```

**不要省略 `--output`。** 省略時會直接取代正式表。現行程式的輸出是 46 欄，和正式表的 51 欄不同。

程式依序做三件事：

1. 在暫存目錄準備軌道和天氣分鐘（`prep_orbit_weather_minutes.py`）。
2. 計算模型密度，和觀測密度配對。加上 `--environment OLD_CACHE.sqlite` 時改用已驗證的配對結果，不重算模型。正式表就是用這個方式合併的。
3. 合併並驗證，只輸出一個分鐘庫，然後刪除暫存資料。輸出不可指到自己的輸入。

### 重建十秒平均軌道

`data/sqlite/swarm_a_mean_features_2023_2026.sqlite` 是重建分鐘表用的內部輸入，下游不讀。需要重建時，先輸出到新檔名，驗證後由 Anby 決定是否替換。輸出檔名已存在時會被取代。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase1.code.prep_orbit_mean_10s --output NEW_MEAN.sqlite
```

完成後印出 mean 筆數，以及 Orekit 算不出而標成 `usable=0` 的筆數。

## 測試

一般測試只用小型假資料：

```powershell
python -m pytest phases/phase1/tests -q
```

另有一個真實資料回歸測試。它重建 4 天（2023-07-01、2024-05-10、2025-01-01、2026-06-30），重新計算 MSIS，再和正式分鐘表逐欄比對。每天第一分鐘的配對密度會用到前一天的樣本，所以不比對。

**現在不要執行這個測試。** 現行程式已改 Ap 欄並加測站數，和未重建的正式表比對一定失敗。它也會讀大約 4 GB 的資料。分鐘表重建後，命令如下：

```powershell
$env:PHASE1_REAL_DATA = "1"; python -B -m pytest phases/phase1/tests/test_real_data_regression.py -q
```

## 要看細節

| 想知道什麼 | 看哪份 |
| --- | --- |
| 每個欄位的意義、單位、時間窗與 SQL 範例 | [交接規格](docs/sqlite_handoff.md) |
| 修正半長軸、攝動、`u` 是什麼 | [軌道術語](../../GLOSSARY.md#軌道術語) |
| 為什麼要用 Orekit | [執行計畫](docs/plans/phase_1_execution_plan.md#為什麼要用-orekit) |
| 計算步驟與方法選擇 | [執行計畫](docs/plans/phase_1_execution_plan.md) |
| 原始輸入與輸出的實際範例 | [分鐘血緣](docs/lineage/analysis_minutes.md)、[十秒 mean 血緣](docs/lineage/orbit_mean_10s.md) |
| 哪些值缺少、不可信或容易誤用；怎麼核對過 | [Phase 1 報告](reports/minute_table_against_ideal.md) |
| 查過哪些疑點、哪些還沒處理 | [Phase 0–1 完整審查](../../reports/phase0_1_audit.md) |
| 程式之間的關係 | [Graphify 互動圖](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md) |
