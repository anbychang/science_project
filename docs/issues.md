# 未解問題

只記錄已確認、暫不處理的問題。

正式工作安排見所屬 Phase 的執行規格。問題解決後，結論寫回規格或[工作紀錄](../reports/work_log.md)，再移除該待辦。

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
| [later] | 京都 WDC 的 `ae_version` 有 1,571,040 分鐘為 0（即時速報，real-time），7,200 分鐘為 10（暫定值，provisional）。`sym_h_version` 全為 10。三年沒有最終值（final）。 | Phase 2 窗口只用 SYM-H；Phase 5 V2 選定的三個因素不含 AE。 | 正式使用 AE 前，等京都發布暫定值或最終值後重抓（下載程式每次重抓），再重建。 |
| [hold] | SuperMAG SME 在 2026-04-30 以後測站逐漸變少：9,959 分鐘用不到 50 個測站，其中 214 分鐘只有 1 個測站，所以 `sme_nt` 是 0；2026-05-07 02:35 至三年結束（79,045 分鐘）沒有資料。Phase 0 驅動庫已保存測站數，正式分鐘表沒有。 | 日檔下載於 2026-10-21，當時 SuperMAG 可能尚未收齊；在最後一場磁暴窗口之後，不影響 Phase 3–5。 | Anby 於 2026-12-25 決定不重新下載：這段時間不在任何磁暴窗口內。重建後分鐘表有 `sme_station_count`，可以直接看出測站不足的分鐘。 [報告](../phases/phase1/report.md#sme-最後約-55-天沒有資料) |
| [open] | Anby 想把 Phase 0–6 的資料延到 2026-10-25 並整條重建。本機原始檔只到 2026-06-30。2026-12-27 查 ESA 時，POD 只公開到 10-07，DNSAPOD 到 09-30；SME 在 2026-05-07 以後沒有資料，H 與 Ridge 的 SME 特徵都算不出來。 | 結束日要依各來源實際可下載的日期決定。範圍常數寫在 Phase 0、1、2、3、4、6 的程式裡，Phase 2–4、6 另寫死 25 場。 | 確認各來源的結束日與 SME 的取得方式，再改範圍、下載與重建。 |
| [later] | Phase 1 的 L2／MSIS 比值在 2024-07-30 20:38 至 20:42 UTC 降到 0.12–0.22，每分鐘有 2 筆配對。三年只有這段低於 0.2。 | 這段時間不在任何磁暴窗口內（前一場 07-02 結束，下一場 08-02 開始）。Phase 0–1 保留原值；剔除規則屬於研究決定。 | 研究用到這段時間時，先定義異常值規則，再套用到全部資料。 |
| [later] | DNSAPOD 有 34 個超過 30 秒的缺口，最長 780 分鐘（2023-08-22 17:59 至 2023-08-23 07:00）。`rho_l2_orbitmean_kg_m3` 另有 6,304 筆 NULL。 | 缺口照規定留 NULL，不補值。 | 研究需要連續密度時，先列出受影響的窗口。 |

## 工程與維護

| 狀態 | 問題 | 暫緩原因 | 解除條件 |
| --- | --- | --- | --- |
| [hold] | 正式分鐘表由舊程式建立：多 6 個沒有使用的 ap 欄、開頭 3,600 分鐘沒有配對密度、沒有測站數欄。 | Anby 於 2026-12-25 決定不重建；不影響 25 場磁暴。 | Anby 要求重建。之後依序重建 Phase 2–4。`ap_now` 的意義不變，Phase 3 不用改程式。 [審查](../reports/phase0_1_audit.md#6-待處理) |
| [open] | 部分 Phase 3 Trial、Phase 5、Phase 5 Trial、Phase 5 V2、Phase 6 程式讀取或匯入已不存在的檔案、表或欄位。例如 Phase 5 V2 仍讀 Phase 4 B 的舊表名 `phase4_v2_events`。 | 這些是保存研究，不影響 Phase 0–4 正式鏈。Phase 4 A、4 B 已於 2026-12-26 修好，可以重跑。 | 需要重跑時，依[Phase 0–1 審查清單](../reports/phase0_1_audit.md#6-待處理)與 [Phase 4 下游清單](../phases/phase4/report.md#下游與保存研究)改路徑、表名與欄名。 |
| [later] | POD 與 Kyoto 地磁的下載程式不產生清單；POD 下載只檢查檔案大小。現有清單是 2026-12-24 依本機檔案補做的。 | 目前不重新下載。 | 下次下載前，讓下載程式寫出清單與指紋。 |
| [later] | 地磁檔有重疊區間。重疊處版本不同時建庫失敗，不能用新版取代舊版。 | 現有檔案沒有衝突。 | 需要更新版本（例如重抓 AE）時，先定義版本優先規則。 |
| [later] | schema 允許 `f107a_last81_sfu` 為 NULL，但 loader 遇到空值會失敗，實際存不出 NULL。 | 三年資料沒有空值。 | 下次修改 Phase 0 schema 時統一兩邊的規則。 |
| [later] | `MAX_SAMPLES_PER_MINUTE = 2` 假設密度每 30 秒一筆。 | DNSAPOD 取樣間隔是 30 秒，目前成立。 | 改用其他密度來源前，改成依取樣間隔設定。 |
| [later] | `load_dnsapod` 用 cdflib 的私有屬性 `_f.close()` 關檔。 | 目前的 cdflib 版本可用。 | 升級 cdflib 前改用公開介面。 |
| [later] | 本機沒有 `ruff` executable。 | unittest 與 `compileall` 可驗證目前行為；不為 lint 新增臨時依賴。 | 開發環境明確安裝並固定 Ruff 版本。 |
| [later] | `quality_flags` 目前只適合 P1.6 feature-missing token。 | 若 Q3/Q4 要同時保存多個 POD flag，逗號字串不是資料模型。 | 出現多重 POD flag 需求時，新建 keyed-by-`time_us` flag table。 |
