# Phase 2：SME 與 L2 密度反應峰值比較

## 結論

P2.6 可比較的是 SME 峰與平滑密度殘差峰
`ln(rho_l2 / rho_msis)` 的時間，不是 SME 與原始 L2 絕對密度的峰值振幅。
兩者量綱不同，不能直接比較數值大小。

- 25 場事件中，16 場 SME 峰先於密度殘差峰；9 場相反。
- lag 定義為 `density_peak_time_us - sme_peak_time_us`；正值表示 SME 先到。
- lag 中位數為 `+1.00 h`，範圍為 `-21.07 h` 到 `+9.75 h`；平均為 `-0.95 h`，受少數大幅負 lag 影響。
- 平滑 SME 峰介於 955.4--4117.5 nT（平均 2135.5 nT）。
- 密度殘差峰對應 `rho_l2 / rho_msis` 為 0.95--2.34（平均 1.38）。

9 個密度峰較早的事件為：`S20231021T0728`、`S20240804T1704`、
`S20241109T1237`、`S20250101T1640`、`S20250930T0759`、
`S20260120T1152`、`S20260321T0139`、`S20260402T0841`、
`S20260418T0754`。這些事件不支持將 P2.6 全域峰距直接解釋為單一因果延遲。

## 固定定義

| 項目 | P2.6 定義 |
| --- | --- |
| 候選時間窗 | `t0 - 12 h` 至 `t0 + 24 h`，含端點 |
| SME 峰 | 15-minute centered mean 的最大值 |
| 密度峰 | `ln(rho_l2 / rho_msis)` 的 `u_rel_rad +/- pi` centered one-orbit mean 最大值 |
| 同值處理 | 選較早分鐘 |
| L2 含義 | 密度殘差中的觀測 L2 密度，不是 raw `rho_l2_kg_m3` 的全域最大值 |

P2.6 的 `storm_minute_peak_qc_v4` 並沒有保存 raw L2 絕對密度 peak。
若研究問題改為比較 raw `rho_l2_kg_m3` peak，必須建立新 phase 的衍生 SQLite
table；不能補寫這個已凍結的 P2.6 checkpoint。

## 可重現查詢

資料來源：
`phases/phase2/data/sqlite/swarm_a_phase2_sme_p2_6_final.sqlite` 的
`storm_minute_peak_qc_v4`。欄位 `density_peak_*` 是殘差峰，來源可由
`storm_minute_smooth_v4.log_ratio_smooth` 確認。

```sql
SELECT
    storm_id,
    sme_peak_time_us,
    sme_peak_nt,
    density_peak_time_us,
    density_peak_log_ratio,
    sme_to_density_lag_h,
    sme_precedes_density
FROM storm_minute_peak_qc_v4
ORDER BY storm_id;
```

此比較是 P2.6 的描述性 peak QC，不是 SME 對 L2 的因果延遲估計，也不是
Swarm-A 軌道衰減標籤。P2.6 的完整方法與資料完整性證據見
`phases/phase2/reports/phase_2_final_report.md`。
