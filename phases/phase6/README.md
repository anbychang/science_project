# Phase 6：density-to-decay prediction

狀態：[done: descriptive]，2026-12-27。方法沿用舊 Phase 6；輸入全部改讀三年主線（Phase 1、2、4、5），不再讀 Trial 或舊版封存庫。共用術語見 [GLOSSARY.md](../../GLOSSARY.md)。

## 這個階段做什麼

Phase 6 回答一個問題：**Phase 5 的密度換成衛星半長軸的下降後，是否比 MSIS 更接近 POD 量到的下降？**

```text
P6.1  Phase 1 三年 L2 密度 + POD 半長軸
        -> 擬合一個 B_eff（da/dt = -B_eff * rho * sqrt(mu * a)）
P6.2  M0：Phase 4 完整 MSIS 一圈平均 + 固定 B_eff -> 25 場預測下降
P6.3  Ridge：Phase 4 平靜 MSIS 一圈平均 * Phase 5 R_est * exp(G * H) + 固定 B_eff -> 25 場預測下降
P6.4  和 POD 比：每場用一圈平均量總下降 -> 總下降改善率 = 1 - MAE_Ridge / MAE_M0，25 場等權
```

## 正式交付

兩個 SQLite（本機，不納入 Git）：

| 檔案 | 表 | 用途 | 列數 |
| --- | --- | --- | ---: |
| `data/sqlite/swarm_a_phase6_beff_2023_2026.sqlite` | `beff_block` | 每個連續 block 的結尾下降 | 35 |
| `data/sqlite/swarm_a_phase6_storm_decay_2023_2026.sqlite` | `storm_decay_minute` | 25 場逐分鐘的 POD 與模型下降 | 214,912 |
| | `orbit_score` | 相鄰完整圈的變化與誤差 | 2,262 |
| | `storm_decay` | 每場總下降與誤差 | 25 |

## 結果與驗證

**總下降改善率 = 0.42**（95% 區間 0.23 到 0.57）：每場從第一圈到最後一圈的總下降，Ridge 的誤差比 MSIS 少 42%。區間不含 0，所以判定 Ridge 比 MSIS 好。這是 Phase 6 唯一的評分，定義見[報告](reports/phase_6_final_report.md#評分標準總下降改善率)。

| 模型 | 每場總下降的平均絕對誤差 |
| --- | ---: |
| M0（MSIS） | 63.7 m |
| Phase 5 Ridge | 37.2 m |

- `B_eff` = 0.0092321 m^2/kg，和舊版 0.0092292 只差 0.03%。
- 評分標準在看過資料後才定，0.42 只能當描述；以後的新磁暴照同一條標準判定。

## 使用前要知道

- **這不是預報。** `B_eff` 用同一批資料擬合；窗口從 t0 - 2 天開始，包含 `R_est` 截止點以前的時段。
- **POD `a` 是分鐘表的單一樣本**，帶約 60 m 的短週期殘差。評分用一圈平均，已消掉它。
- **不能拆出磁暴額外下降。** 窗口同時有背景下降。

## 重跑

從專案根目錄依序執行（讀 Phase 1 約 158 萬分鐘，每步約 10 秒）：

```powershell
python -B phases/phase6/code/prep_beff.py
```

```powershell
python -B phases/phase6/code/prep_storm_decay.py
```

```powershell
python -B phases/phase6/code/prep_figures.py
```

測試：

```powershell
python -m pytest phases/phase6 -q
```

## 要看細節

| 想知道什麼 | 看哪份 |
| --- | --- |
| 每個欄位與變數的定義 | [SQLite 交接規格](docs/sqlite_handoff.md) |
| 步驟、參數與理由 | [執行規格](docs/plans/phase_6_execution_plan.md) |
| 輸入與輸出的實際資料範例 | [資料血緣](docs/lineage/storm_decay.md) |
| 方法、逐場結果、圖與限制 | [最終報告](reports/phase_6_final_report.md) |

## 保存研究

`code/` 裡其他 `calc_phase6_*`、`prep_phase6_*` 是舊的探索研究（平靜期、論文基準、三年 L2 擬合等），讀的是舊版輸入，不屬於 P6.1 至 P6.4，也不再維護。

## 目錄

```text
code/     P6.1 至 P6.4 計算入口
data/     P6.1 至 P6.4 SQLite 衍生輸出
docs/     plan、lineage 與 retained research
figures/  P6.4 時間曲線與 retained figures
reports/  Phase 6 單一最終報告
tests/    P6.1 至 P6.4 可重跑檢查
```

