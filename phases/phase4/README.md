# Phase 4 三年分鐘密度擬合

Phase 4 用衛星觀測調整大氣密度模型，交付 25 場磁暴的分鐘密度和逐場倍率。輸入取自 [Phase 1 的一分鐘地磁資料](../phase1/docs/sqlite_handoff.md)和 [Phase 3 的觀測與平靜密度](../phase3/README.md#現行交付)。

[執行規格](docs/plans/phase_4_execution_plan.md) · [Lineage](docs/lineage/minute_density_fit.md) · [Graphify](graphify-out/graph.html) · [圖報告](graphify-out/GRAPH_REPORT.md)

疑點審查見 [Phase 4 審查](reports/phase4_audit.md)。

## 正式交付

唯一正式檔為 [swarm_a_phase4_minute_density_2023_2026.sqlite](data/sqlite/swarm_a_phase4_minute_density_2023_2026.sqlite)。

| 表 | 用途 | 列數 |
| --- | --- | ---: |
| `phase4_minute_density` | 每場每分鐘的地磁響應、擬合密度、對數密度誤差 | 217,912 |
| `phase4_event_fit` | 每場的密度倍率、擬合分鐘數及誤差 | 25 |
| `phase4_metadata` | 共用參數、擬合摘要、來源指紋 | 10 |

分鐘表用 `(storm_id, minute_time_us)` 識別，時間是 UTC Unix 微秒。擬合密度欄 `rho_phase4_kg_m3` 的單位為 kg/m³。觀測存在時保存 `residual_log_density = ln(觀測密度／擬合密度)`。事件表用 `storm_id` 識別。

## 模型與變數

下標 $k$ 表示磁暴場次，$t$ 表示分鐘。模型先用逐場倍率調整平靜密度，再加入地磁活動的影響。

$$
\rho_{\mathrm{fit},k}(t)
= \rho_{\mathrm{quiet},k}(t)\, R_{\mathrm{min},k}
  \exp\!\bigl(G_{\mathrm{min}} H_{\tau_{\mathrm{min}}}(t)\bigr).
$$

| 符號 | 意思與欄名 |
| --- | --- |
| $R_{\mathrm{min},k}$ | 每場的密度倍率，無單位，$0<R_{\mathrm{min},k}<2$。保存為 `phase4_event_fit.density_multiplier`。 |
| $\tau_{\mathrm{min}}$ | 25 場共用的地磁響應時間，固定為 4.75 小時。保存為 `phase4_metadata` 的 `tau_hours`。 |
| $G_{\mathrm{min}}$ | 25 場共用的地磁增益，單位為 1/nT。保存為 `phase4_metadata` 的 `gain_per_nt`。 |
| $H_{\tau_{\mathrm{min}}}(t)$ | 取 Phase 1 的 SME，帶入前幾小時的地磁影響後扣除 65 nT。保存為 `sme_response_nt`。 |
| $\rho_{\mathrm{quiet},k}(t)$、$\rho_{\mathrm{fit},k}(t)$ | 平靜密度取自 Phase 3 的 `rho_msis_quiet_kg_m3`。擬合密度保存為 Phase 4 的 `rho_phase4_kg_m3`。 |

SME 每段連續有效資料預留 3 天暖機，缺口後重新開始。響應時間不擬合，固定用 4.75 小時（來自 [Phase 4 V2](../phase4-v2/README.md) 的細掃）。SME 響應只在 Phase 4 計算。擬合以每場同等權重的對數密度誤差，選出共同增益與逐場倍率。跨研究的記法見 [VARIABLES.md](../../VARIABLES.md#主線報告的局部符號對照)。

## 結果與驗證

- 以 217,613 個有觀測的分鐘擬合，響應時間固定為 **4.75 小時**，擬合出共同增益 **0.000736704 /nT**。逐場倍率為 0.614 至 1.437。所有 217,912 個分鐘都有擬合密度，299 個無觀測的分鐘留下空白誤差。
- 逐列核對公式、時間鍵與缺值，重算各場誤差。25 場等權對數密度 RMSE 為 0.181895。這是同批資料的回溯擬合誤差。

## 重跑

從專案根目錄執行。新檔驗證通過後，直接取代同名的舊檔；輸出不可指到 Phase 1 或 Phase 3 的輸入檔。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase4.code.prep_minute_density
```

## 保存研究

既有 Phase 5／6 沿用各自的研究來源。原有的逐場自由響應時間與 4.75 小時共同響應研究，可由[保存報告索引](../../docs/reports.md#phase-4-保存研究)進入。
