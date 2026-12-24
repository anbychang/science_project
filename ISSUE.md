# ISSUE

只記錄已確認、暫不處理的問題。

不重複 `PLAN.md` 的正式工作包；完成後刪除該項，必要結論寫回規格或 `TIMELOG.md`。

```text
[open]  有明確問題，尚未排程
[hold]  缺資料、方法或前置條件
[later] 現階段不需要，需求出現才處理
```

## 研究與資料

| 狀態 | 問題 | 暫緩原因 | 解除條件 |
| --- | --- | --- | --- |
| [hold] | ESA POD 沒有可用的 Q3 per-epoch quality/accuracy field。 | P1.4-C 已完成 header 與文件 audit；本機 SP3xCOM ZIP 沒有可用欄位，不可杜撰 quality filter。 | 取得 `SP3xVAL_2_` 或其他可追溯的官方逐筆品質來源。 |
| [hold] | Q4 maneuver 沒有可辯護的 rejection threshold。 | P1.4-D residual audit 已完成，但任意 `delta_v` threshold 可能刪除真實 storm-time response。 | 取得 external maneuver labels，或留存足以校準的人工審查與分布證據。 |
| [open] | 歷史 Phase 1 候選的 SYM-H short-gap interpolation 使用晚於 target 的 right endpoint。現行 minute feature 採同分鐘精確連接，不內插。 | 歷史鏈仍不能當成嚴格 forecast-safe feature；現行 centered F10.7A 也含未來資料。 | 未來預報工作前，依實際來源版本建立 availability policy。 |
| [later] | F10.7、Ap、SYM-H 只記 source time，未記實際發布時間。 | 現在是離線分析，不是即時預報。 | 開始 forecast / hindcast 時建立 availability policy。 |
| [later] | 三年歷史 P2.2 將同一場磁暴內低於 −100 nT 的局部最低點算成個別候選。25 場中有 24 場被標成 `compound`。 | 72 h 合併遵循當時規格。多個最低點不足以判定有不同能量脈衝。 | 若另立脈衝研究，先定義獨立事件分段規則，再用於訓練或解讀延遲。 |
| [later] | 三年歷史 P2.6 在 `t0 − 12 h` 至 `t0 + 24 h` 各取 SME 和密度的平滑最高值。兩個最高值可能來自不同脈衝。 | 一圈平均會降低密度的軌道內震盪。 | 若另立延遲研究，先定義脈衝分段、配對門檻與敏感度檢查。 |
| [later] | 京都 WDC 的 `ae_version` 有 1,571,040 分鐘為 0（即時速報，real-time），7,200 分鐘為 10（暫定值，provisional）。`sym_h_version` 全為 10。三年沒有最終值（final）。 | Phase 2 窗口只用 SYM-H；Phase 5 V2 選定的三個因素不含 AE。 | 正式使用 AE 前，重抓暫定值或最終值，並另立 Phase 0 版本。 |
| [later] | `supermag_sme` 在 2026-05-06 23:01 至 2026-05-07 02:34 UTC 有 214 個連續分鐘的 `sme_nt` 正好為 0，且測站數不為 0。SuperMAG 只把 NaN 和 999999 定義為缺值，沒有說明 0 的意義。 | 這段時間在最後一場磁暴窗口（2026-04-22 08:00 結束）之後，不影響 Phase 3–5。多站同值在物理上幾乎不可能，疑似處理異常；此判斷是推論，不是官方定義。 | 分析用到這段時間時，先把這 214 分鐘當成缺值，或向 SuperMAG 確認。 |
| [later] | Phase 1 的 L2／MSIS 比值在 2024-07-30 20:38 至 20:42 UTC 降到 0.12–0.22，每分鐘有 2 筆配對。三年只有這段低於 0.2。 | 這段時間不在任何磁暴窗口內（前一場 07-02 結束，下一場 08-02 開始）。Phase 0–1 保留原值；剔除規則屬於研究決定。 | 研究用到這段時間時，先定義異常值規則，再套用到全部資料。 |
| [later] | DNSAPOD 有 35 個超過 30 秒的缺口，最長 780 分鐘（2023-08-23 07:00 起）。`rho_l2_orbitmean_kg_m3` 另有 6,304 筆 NULL。 | 缺口照規定留 NULL，不補值。 | 研究需要連續密度時，先列出受影響的窗口。 |

## 工程與維護

| 狀態 | 問題 | 暫緩原因 | 解除條件 |
| --- | --- | --- | --- |
| [open] | 建庫依資料夾內容選檔（`rglob("*.ZIP")` 等），不依 manifest。 | 正式庫已建好且不重建。 | 下次重建前，改成只讀 manifest 列出的檔案並核對指紋。 |
| [later] | POD 與 Kyoto 地磁沒有 manifest；POD 下載只檢查檔案大小。 | 現有檔案已逐一核對過。 | 下次下載或重建前補 manifest 與指紋。 |
| [later] | `down_geomagnetic` 會覆寫既有的原始 CSV。 | 目前不重新下載。 | 下次下載前改成寫到新檔。 |
| [later] | 地磁檔有重疊區間。重疊處版本不同時建庫失敗，不能用新版取代舊版。 | 現有檔案沒有衝突。 | 需要更新版本（例如重抓 AE）時，先定義版本優先規則。 |
| [later] | schema 允許 `f107a_last81_sfu` 為 NULL，但 loader 遇到空值會失敗，實際存不出 NULL。 | 三年資料沒有空值。 | 另立 Phase 0 版本時統一兩邊的規則。 |
| [later] | `verify_environment` 寫死每分鐘最多 2 筆密度。 | DNSAPOD 取樣間隔是 30 秒，目前成立。 | 改用其他密度來源前，改成依取樣間隔檢查。 |
| [later] | `calculate_batch` 在 Orekit 轉換失敗時把該筆標成 `usable=0`，不計數。 | 三年 9,469,438 筆全部 `usable=1`。 | 重建 mean 時，改成回報失敗筆數。 |
| [later] | `load_dnsapod` 用 cdflib 的私有屬性 `_f.close()` 關檔。 | 目前的 cdflib 版本可用。 | 升級 cdflib 前改用公開介面。 |
| [later] | base 分鐘表計算 `density_choice` 和全表比對，結果最後全部丟掉；`build_mean_features` 的 `cache_path` 分支只有測試使用。 | 不影響輸出。 | 下次修改 Phase 1 建庫程式時一起移除。 |
| [later] | 本機沒有 `ruff` executable。 | unittest 與 `compileall` 可驗證目前行為；不為 lint 新增臨時依賴。 | 開發環境明確安裝並固定 Ruff 版本。 |
| [later] | `quality_flags` 目前只適合 P1.6 feature-missing token。 | 若 Q3/Q4 要同時保存多個 POD flag，逗號字串不是資料模型。 | 出現多重 POD flag 需求時，新建 keyed-by-`time_us` flag table。 |
