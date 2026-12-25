# Phase 4 三年磁暴密度擬合

Phase 4 用衛星觀測調整大氣密度模型，交付 25 場磁暴的逐場倍率與共用參數。輸入取自 [Phase 1 的一分鐘地磁資料](../phase1/docs/sqlite_handoff.md)和 [Phase 3 的觀測與平靜密度](../phase3/README.md#現行交付)。

[執行規格](docs/plans/phase_4_execution_plan.md) · [Lineage](docs/lineage/storm_fit.md) · [Graphify](graphify-out/graph.html) · [圖報告](graphify-out/GRAPH_REPORT.md)

疑點審查見 [Phase 4 審查](reports/phase4_audit.md)。

## 正式交付

唯一正式檔為 [swarm_a_phase4_storm_fit_2023_2026.sqlite](data/sqlite/swarm_a_phase4_storm_fit_2023_2026.sqlite)。格式與 Phase 2 相同：一張逐場表，加一張 metadata。

| 表 | 用途 | 列數 |
| --- | --- | ---: |
| `storm_fit` | 每場的密度倍率、擬合分鐘數及對數密度 RMSE，以 `storm_id` 識別 | 25 |
| `analysis_metadata` | 方法、共用參數、總誤差、來源指紋 | 9 |

Phase 4 不存分鐘表。需要擬合密度時，用下式從 Phase 3 的平靜密度 `quiet_density`、Phase 1 的 SME 與本檔的參數重算。SME 響應可用 [prep_storm_fit.py](code/prep_storm_fit.py) 的 `response_at_tau` 計算。

## 模型與變數

下標 $k$ 表示磁暴場次，$t$ 表示分鐘。模型先用逐場倍率調整平靜密度，再加入地磁活動的影響。

$$
\rho_{\mathrm{fit},k}(t)
= \rho_{\mathrm{quiet},k}(t)\, R_{\mathrm{min},k}
  \exp\!\bigl(G_{\mathrm{min}} H_{\tau_{\mathrm{min}}}(t)\bigr).
$$

| 符號 | 意思與欄名 |
| --- | --- |
| $R_{\mathrm{min},k}$ | 每場的密度倍率，無單位，$0<R_{\mathrm{min},k}<2$。保存為 `storm_fit.density_multiplier`。 |
| $\tau_{\mathrm{min}}$ | 25 場共用的地磁響應時間，固定為 4.75 小時。保存為 `analysis_metadata` 的 `tau_hours`。 |
| $G_{\mathrm{min}}$ | 25 場共用的地磁增益，單位為 1/nT。保存為 `analysis_metadata` 的 `gain_per_nt`。 |
| $H_{\tau_{\mathrm{min}}}(t)$ | 取 Phase 1 的 SME，帶入前幾小時的地磁影響後扣除 65 nT，單位為 nT。不保存，由參數重算。 |
| $\rho_{\mathrm{quiet},k}(t)$、$\rho_{\mathrm{fit},k}(t)$ | 平靜密度取自 Phase 3 `quiet_density.rho_msis_quiet_kg_m3`，觀測密度取自 Phase 1 `rho_l2_kg_m3`。擬合密度不保存，由上式重算。 |

SME 每段連續有效資料預留 3 天暖機，缺口後重新開始。響應時間不擬合，固定用 4.75 小時（來自 [Phase 4 B](../phase4-b/README.md) 的細掃）。SME 響應只在 Phase 4 計算。擬合以每場同等權重的對數密度誤差，選出共同增益與逐場倍率。每場各自擬合 τ 的比較只寫在[審查](reports/phase4_audit.md#7-固定-τ-的驗證)，不存入 SQLite。跨研究的記法見 [VARIABLES.md](../../VARIABLES.md#主線報告的局部符號對照)。

## 結果與驗證

- 以 217,613 個有觀測的分鐘擬合，響應時間固定為 **4.75 小時**，擬合出共同增益 **0.000736704 /nT**。逐場倍率為 0.614 至 1.437。217,912 個分鐘都能算出擬合密度；299 個無觀測的分鐘不參與擬合。
- 建置時以每分鐘殘差重算各場誤差，並確認擬合密度都是正值、場次與 Phase 3 相同。25 場等權對數密度 RMSE 為 0.181895。這是同批資料的回溯擬合誤差。

## 重跑

從專案根目錄執行。新檔驗證通過後，直接取代同名的舊檔；輸出不可指到 Phase 1 或 Phase 3 的輸入檔。

```powershell
.\.orekitvenv\Scripts\python.exe -B -m phases.phase4.code.prep_storm_fit
```

## 保存研究

既有 Phase 5／6 沿用各自的研究來源。兩個保存研究各有自己的資料夾，不由本 Phase 重建：

- [Phase 4 A](../phase4-a/README.md)：每場各自擬合倍率與響應時間（舊稱 V1）。
- [Phase 4 B](../phase4-b/README.md)：25 場共用 4.75 小時響應時間（舊稱 V2）。

報告索引見[保存報告索引](../../docs/reports.md#phase-4-保存研究)。
