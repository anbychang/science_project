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

## 工程與維護

| 狀態 | 問題 | 暫緩原因 | 解除條件 |
| --- | --- | --- | --- |
| [later] | 本機沒有 `ruff` executable。 | unittest 與 `compileall` 可驗證目前行為；不為 lint 新增臨時依賴。 | 開發環境明確安裝並固定 Ruff 版本。 |
| [later] | `quality_flags` 目前只適合 P1.6 feature-missing token。 | 若 Q3/Q4 要同時保存多個 POD flag，逗號字串不是資料模型。 | 出現多重 POD flag 需求時，新建 keyed-by-`time_us` flag table。 |
