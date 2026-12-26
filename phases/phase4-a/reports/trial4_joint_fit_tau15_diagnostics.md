# Phase 4 A 擬合規格備忘

日期：2026-12-26（改讀正式 Phase 4 的一圈平均、tau 格點每 0.25 h 後更新）。狀態：[done]。

變數定義見[報告的變數表](trial4_joint_fit_tau15_report.md#變數)。本文件的 `R_4A[k]`、`tau_4A[k]`、`G_4A` 都屬於模型 D；固定輸入 `R_quiet[k]` 是 Phase 3 的平靜期 R。

## 用途

這份備忘保存這次擬合的資料邊界與規格。數值結論只以 [Phase 4 A 報告](trial4_joint_fit_tau15_report.md)和其 SQLite 為準。

## 資料邊界

Phase 4 A 只唯讀開啟 Phase 1 的分鐘表、Phase 3 的平靜期 R，以及正式 Phase 4 的一圈平均表 `storm_orbit_minute`。一圈平均的窗口只在 Phase 4 定義：這一分鐘以前的一整圈，標在結束分鐘。其他 tau 的 `H` 用同一窗口重算。有效分鐘和正式 Phase 4 相同。它不重新校準 `R_quiet[k]`，也不回寫 Phase 1／3／4 SQLite。參數用同場 L2 擬合，因此本階段是 retrospective descriptive fit。

## 擬合規格

擬合目標與模型如下：

```text
y = ln(rho_l2_orbit / rho_quiet_orbit)
y ≈ ln(R_4A[k]) + G_4A * H_4A
```

損失先在每場取 MSE，再對 25 場取平均。起始值為 `R_quiet[k]`、全部 `tau_4A[k] = 2.5` h 與模型 A 的共同增益 `G_mA`。

- `0 < R_4A[k] < 2`。不要求它靠近 `R_quiet[k]`，也沒有這種代價。
- `tau_4A[k]` 的範圍是 0.0–15.0 h，間隔 0.25 h；平手保留前一輪格點。
- 一個共同 `G_4A > 0`；若估到非正值即失敗。
- 固定 `tau_4A[k]` 後更新 `R_4A[k]` 與 `G_4A`；再固定這兩者，同輪掃完 25 個 `tau_4A[k]`；最多 20 輪。

完整模型 D 在第 5 輪停止，所有事件均未到 15 h 上界。這只表示搜尋範圍足夠，不讓 `tau_4A[k]` 自動取得物理時間常數的解讀。

## 擬合前的殘差與時間初篩

結果見[報告第 7 節](trial4_joint_fit_tau15_report.md#7-模型-a-還有哪些問題)。重建前做過的時間位移初篩已刪除，它從沒用來指定 tau；`tau_4A[k]` 直接以模型誤差選出，不是峰值延遲或因果量測。
