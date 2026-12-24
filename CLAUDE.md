@AGENTS.md

# Claude Code 補充

本檔只放 Claude Code 專用的操作提示。工作規則以 `AGENTS.md` 為準，專案現況以 `README.md` 與 `docs/work_state.md` 為準。

## 執行環境

- 從專案根目錄執行，模組用 `python -m phases.<phase>.code.<module>`。
- 測試使用系統 `python -m pytest <phase>/tests -q`。`.orekitvenv` 沒有 pytest。
- 正式建庫（例如 Phase 1 的 Orekit 計算）使用 `.\.orekitvenv\Scripts\python.exe -B`。
- 測試中若出現 `Windows fatal exception: access violation`，這是 JPype 啟動 JVM 時的訊息，不是測試失敗。結果以 pytest 的結尾摘要為準。

## 操作限制

- 建庫、全表掃描和大型 SQLite 雜湊會讓電腦變慢。執行前先告知 Anby。
- 讀 SQLite 用 `?mode=ro` 的 URI；不在正式庫上寫入。
- 審查或除錯時只回報問題和修正方向。Anby 要求後才改程式。
- `graphify-out/` 的暫存檔不提交。
