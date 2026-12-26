# Phase 4：擬合磁暴期間的大氣密度

狀態：[done]。

## 這個階段做什麼

Phase 4 回答一個問題：地磁活動增強時，大氣密度會增加多少？

它以 [Phase 3 的平靜密度](../phase3/README.md#正式交付)為起點，用 [Phase 1 的 SME](../phase1/docs/sqlite_handoff.md) 表示地磁活動，再調整模型，讓結果接近衛星觀測密度。

```text
Phase 1 的 SME 與觀測密度 + Phase 3 的平靜密度
  -> 把 SME 換成帶有先前影響的 SME 響應
  -> 三個量都取「這一分鐘以前的一整圈」平均
  -> 擬合 25 場共用的增益，以及每場各自的密度倍率
  -> storm_fit：25 場的倍率與誤差；storm_orbit_minute：擬合用的一圈平均
```

## 正式交付

唯一正式檔為 [swarm_a_phase4_storm_fit_2023_2026.sqlite](data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite)。一張逐場表、一張一圈平均表，加一張 metadata。

| 表 | 用途 | 列數 |
| --- | --- | ---: |
| `storm_fit` | 每場的密度倍率、擬合分鐘數及對數密度 RMSE，以 `storm_id` 識別 | 25 |
| `storm_orbit_minute` | 擬合用的一圈平均：SME 響應、觀測密度、平靜密度、完整 MSIS 密度，以 `{storm_id, minute_time_us}` 識別 | 214,912 |
| `analysis_metadata` | 方法、共用參數、一圈窗口、總誤差、來源指紋 | 11 |

**一圈平均只在這裡做一次。** 窗口是「這一分鐘以前的一整圈」，標在窗口的結束分鐘，不用前後各半圈，所以不用到之後的資料。4 A 與 4 B 已直接讀 `storm_orbit_minute`。Phase 5 與 Phase 6 之後重建時也要讀它，不另外計算；目前保存的結果仍是舊版。規則見[交接規格](docs/sqlite_handoff.md#一圈平均固定規則)。

用一圈平均的理由：軌道衰減是一圈一圈累積的阻力，Phase 6 需要的是一整圈的平均密度；模型也不描述圈內白天與夜晚、高緯與低緯的起伏。

## 模型與變數

```text
rho_fit[k,t] = rho_quiet_orbit[k,t] * R_fit[k] * exp(G_fit * H_orbit[t])
擬合密度     = 平靜密度的一圈平均   * 該場倍率 * 地磁活動造成的增加
```

`k` 是磁暴場次，`t` 是一圈窗口的結束分鐘。

| 名稱 | 一句話的意思 | 值 |
| --- | --- | --- |
| `R_fit[k]` | 該場的基準密度是平靜密度的幾倍 | 每場擬合一個，0.627 至 1.449 |
| `G_fit` | SME 響應 `H_orbit` 每增加 1 nT，密度的自然對數增加多少 | 25 場共用，0.000689835 /nT |
| `tau_shared` | 先前的地磁活動影響多久才消退 | 25 場共用，固定 4.75 小時 |
| `H_shared[t]` | 把先前的影響也算進去後，SME 比 65 nT 高多少 | 每分鐘重算，不保存 |
| `H_orbit[t]` | `H_shared` 的一圈平均，擬合用這個 | 存在 `storm_orbit_minute.h_orbit_nt` |

每個變數的完整定義、單位、欄位與算法見 [SQLite 交接規格](docs/sqlite_handoff.md#變數)。

`tau_shared` 在程式裡是固定值，不在這裡擬合。4.75 小時最早是從同一批 25 場掃描出來的，Anby 再決定固定使用；[怎麼定的](docs/plans/phase_4_execution_plan.md#響應時間-475-小時)。[Phase 4 B](../phase4-b/README.md) 用現在的一圈平均重新檢查，最低點仍是 4.75 小時。擬合時每場的權重相同。

## 結果與驗證

- 磁暴窗口共 217,912 分鐘，其中 214,912 分鐘有一圈平均並參與擬合。沒有的 3,000 分鐘中，2,358 分鐘是每場第一圈（每場 93 至 95 分鐘），642 分鐘是窗口內樣本不足 80%（來自 299 分鐘沒有觀測）。
- 25 場的整體誤差為 0.113044，約等於 12%。它是自然對數密度的 RMSE，每場權重相同。
- 拿掉地磁活動那一項，誤差是 0.222；加上後是 0.113，少了約一半。[比較表](reports/phase4_audit.md#與其他算法比較)
- 建置時會確認場次與 Phase 3 相同、SQLite 完整，以及輸入沒有改變。

## 使用前要知道

- **這不是預報能力。** 擬合和計算誤差用同一批資料。
- **模型在磁暴最強時偏低。** `t0` 後 12 小時內，一圈平均密度平均低估約 8%。[詳細](reports/phase4_audit.md#1-殘差有固定的時間形狀)
- **`R_fit` 混合了多種來源。** 不能把它當成 MSIS 的偏差。[詳細](reports/phase4_audit.md#3-r-混合了多種來源)
- **`R_fit` 不等於 Phase 3 的 `R_quiet`。** Phase 3 的欄名是 `quiet_density_multiplier`，本檔是 `density_multiplier`。
- **Phase 5 與 Phase 6 還沒有讀這個正式檔。** 它們保存的結果來自重建前的 4 A、4 B。目前只有 4 A 與 4 B 讀本檔。[詳細](reports/phase4_audit.md#下游與保存研究)

## 重跑

從專案根目錄執行。新檔驗證通過後，直接取代同名的舊檔；輸出不可指到 Phase 1 或 Phase 3 的輸入檔。重建本 Phase 後，4 A、4 B 也要重建。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase4.code.prep_storm_fit
```

測試：

```powershell
python -m pytest phases/phase4/tests phases/phase4-a/tests -q
```

## 保存研究

兩個保存研究各有自己的資料夾，不由本 Phase 重建：

- [Phase 4 A](../phase4-a/README.md)：讀本 Phase 的一圈平均，每場各自擬合倍率與響應時間。
- [Phase 4 B](../phase4-b/README.md)：讀本 Phase 的一圈平均，同樣固定 4.75 小時，R 和 G 與本 Phase 完全相同；另外檢查 tau 的敏感度。

報告索引見[保存報告索引](../../docs/reports.md#phase-4-保存研究)。

## 要看細節

| 想知道什麼 | 看哪份 |
| --- | --- |
| 每個欄位與變數的定義 | [SQLite 交接規格](docs/sqlite_handoff.md) |
| 擬合步驟，以及每個數字怎麼定的 | [執行規格](docs/plans/phase_4_execution_plan.md) |
| 輸入與輸出的實際資料範例 | [資料血緣](docs/lineage/storm_fit.md) |
| 疑點、限制，以及每場各自擬合 τ 的比較 | [Phase 4 審查](reports/phase4_audit.md) |
| 程式與文件的關係 | [Graphify](graphify-out/graph.html)、[圖報告](graphify-out/GRAPH_REPORT.md) |
