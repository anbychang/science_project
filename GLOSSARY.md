# 研究術語

本頁只解釋跨 Phase 的一般術語。變數與欄位不在這裡定義，請看算出它的那個 Phase：

| 變數 | 定義在哪裡 |
| --- | --- |
| 軌道、天氣、地磁與密度的原始欄位 | [Phase 0 交接規格](phases/phase0/sqlite_handoff.md) |
| 分鐘表欄位、平均軌道、軌道相位 | [Phase 1 交接規格](phases/phase1/sqlite_handoff.md) |
| 磁暴場次、窗口起訖、`t0` | [Phase 2 交接規格](phases/phase2/sqlite_handoff.md) |
| 平靜密度、平靜期倍率 `R_quiet` | [Phase 3 交接規格](phases/phase3/sqlite_handoff.md) |
| 擬合倍率 `R_fit`、增益 `G_fit`、響應時間 `tau_shared`、SME 響應 `H_shared` 與它的一圈平均 `H_orbit` | [Phase 4 交接規格](phases/phase4/sqlite_handoff.md) |
| `R_4A`、`tau_4A` 等 | [Phase 4 A 報告](phases/phase4-a/reports/trial4_joint_fit_tau15_report.md) |
| `R_4B`、`tau_4B` 等 | [Phase 4 B 報告](phases/phase4-b/reports/shared_tau_grid_report.md) |

命名方法見[寫作規則](docs/writing_style.md#變數怎麼命名怎麼定義)。

## 舊報告的符號

Phase 5、Phase 6 與歷史報告仍用舊符號。讀那些報告時，用下表換成現在的名稱：

| 舊符號 | 現在的名稱 | 意思 |
| --- | --- | --- |
| `R_P3,k`、`R_k,RQ`、`R_quiet_old[k]` | `R_quiet[k]` | Phase 3 的平靜期 R。方法沒變；舊報告的值是重算平靜密度前的版本，相差在 1.5% 以內 |
| `R_P41,k`、`R_fit,k^P4A` | `R_4A[k]` | Phase 4 A 的擬合倍率 |
| `R_P4,k`、`R_fit,k^P4B` | `R_4B[k]` | Phase 4 B 的擬合倍率。2026-12-26 重建後與正式 Phase 4 的 `R_fit` 相同；舊報告的值來自重建前 |
| `rho_MSIS,q` | `rho_quiet` | 平靜密度；舊報告多為軌道相位平均 |
| M0 | 沒有新名稱 | 用實際 ap 算出的完整 MSIS |
| M1 | Phase 4 A 報告的「模型 A」 | 固定 `R_quiet`、25 場共用一個響應時間的模型。舊報告用 4.65 小時與舊 Phase 3 的增益；2026-12-26 起在 0.25 小時格點上自己選，結果是 4.75 小時。它和 M0 的校準機會不同，兩者的誤差不能用來判定勝負 |
| D-model、Trial4 D-model | Phase 4 A 報告的「模型 D」 | 逐場擬合 `R_4A[k]` 與 `tau_4A[k]` 的模型。Phase 5 Trial4 是另一個 GPR 試驗 |
| Phase 4 V1、v1 | Phase 4 A | 逐場自由響應時間的保存研究 |
| Phase 4 V2、v2、v2 D-model | Phase 4 B | 25 場共用 4.75 小時響應時間的保存研究，結果與 Phase 4 相同 |
| 原 Phase 5 | Trial 28 | 舊的 Phase 5 研究，已凍結。現行 Phase 5 見 [Phase 5](phases/phase5/README.md) |
| Phase 5 V2 | Trial 29 | Ridge 倍率研究，已凍結 |
| `R_near2` | `R_near` | 截止點前第一段安靜 3 圈的倍率。舊的 1 天版 `R_near` 已刪除（2026-12-27） |
| `log_r_ridge`、`rmse_ridge` | `log_r_est`、`rmse_est` | Phase 5 Ridge 估計 `R_est` 的欄位（2026-12-28 改名） |

## 軌道術語

**半長軸**：軌道橢圓最長直徑的一半，代表軌道的大小，從地球中心算起，不是離地高度。大氣阻力會讓它慢慢變小。

**攝動**：除了「正圓地球的引力」以外，所有讓軌道偏離橢圓的影響，例如地球扁率、大氣阻力、日月引力。

**短週期攝動**：在一圈內來回變化、不會越積越多的攝動。Swarm-A 最大的一項來自地球赤道較鼓。

**瞬時半長軸**（osculating semi-major axis）：直接用某一刻的位置和速度算出的半長軸。Swarm-A 在一圈內變化約 19 km。

**修正半長軸**：扣除短週期攝動後的半長軸，欄位是 `mean_semi_major_axis_m`。正式名稱是平均半長軸（mean semi-major axis）。它從單一時刻換算，不是對時間取平均；大氣阻力造成的下降仍保留。Phase 6 與歷史紀錄仍用正式名稱，指的是同一種量。

**修正半長軸的一圈平均**：把一整圈的修正半長軸再取平均，用來看軌道衰減。

**軌道相位 `u`**：衛星在一圈中的角度，欄位是 `u_rad`。往北通過赤道時是 0°，最北約 90°，往南通過赤道時是 180°，最南約 270°。衛星越往前飛，`u` 越大；走完一圈就歸零。

**Orekit**：開源的軌道計算函式庫。本專案用它的 Brouwer-Lyddane 方法扣除短週期攝動。

## 原始資料與 Phase 1

**Raw record**：從來源檔寫入的原始觀測；後續計算不得修改。

**State**：一個時刻的軌道狀態，形狀為 `{time, frame, position_m, velocity_m_s}`。

**Chunk**：同一產品流、SP3 frame 與 cadence 下，時間連續的可用 state 序列。`chunk_id` 不是 maneuver 分類。

**Mean element**：從慣性座標的 osculating state 轉換所得的 Brouwer-Lyddane 平均軌道根數；不代表所有週期擾動都已消除。

**Phase orbit**：軌道相位每增加 `2*pi` 就是一圈，不是固定分鐘數。

## 已移除的舊流程

現行 Phase 1 不再計算以下項目。只有歷史報告會用到。

**Local decay candidate**：在每個可用 10 秒時刻，回看完整 3 或 5 圈，對修正半長軸求得的局部斜率。它是描述性估計，沒有校準成磁暴造成的阻力衰減。

**10-minute orbit bin**：同一 chunk 內，UTC `[end - 600 s, end)` 的平均列。

**Backward rate**：在 10 分鐘列上計算的 3、6、12 小時差分率。它不等於上述的 3／5 圈斜率。

**Causal feature**：對同一 `time_us` 對齊的 SYM-H、Ap、F10.7 與 F10.7A；來源時間須遵守各自的因果邊界。

**Working audit**：檢查兩張局部斜率表與一張 feature 表的 key、有效性、來源時間及 SQLite 完整性。`pass` 不代表物理結果已校準。

**Peak QC**：舊 Phase 2／2R 在事件窗口內，比較平滑後的 SME 與密度殘差的峰值時間。兩個峰可能來自不同 pulse，不等於因果延遲。

## Phase5 Trial1--Trial5

**Phase5 Trial1**：在 Trial4 固定基線上學習對數密度殘差的五特徵資料內模型。

**Phase5 Trial2**：以 20/5 storm-group 切分驗證 Trial1 的 GPR；held-out RMSE 未改善 Trial4。高度是 paired DNSAPOD 的中心相位平均，不能解讀為因果效果。

**Phase5 Trial3**：移除高度，只保留四個 geomagnetic 特徵的 nested 20/5 GPR；held-out RMSE 劣於 Trial4。

**Phase5 Trial4**：以相對事件時間、固定 Trial4 `tau_hours` 與季節座標擬合殘差；`tau_hours` 來自同一事件的密度擬合，只可回溯描述。

**Phase5 Trial5**：以 `dSYM-H/dt`、`ap_step`、`F10.7` 擬合殘差的 nested 20/5 GPR；held-out RMSE 明顯劣於 Trial4。
