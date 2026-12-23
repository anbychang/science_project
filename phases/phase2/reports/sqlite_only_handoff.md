# 三年版一分鐘 SQLite 單向交接驗證

狀態：[done]。Phase 1先完成SME、MSIS與密度配對，交出完整一分鐘表；Phase 2只讀Phase 1 SQLite。Anby已確認這個分工，原goal文字中「MSIS配對留Phase 2」已被本次決定取代。Phase 0、十二年與舊研究結果不改。

## 結果

| 檢查 | 結果 |
| --- | --- |
| Phase 1環境分鐘 | 1,578,240列、6欄，每分鐘一列；另有8筆整庫metadata |
| Phase 2事件 | 25場，從Phase 1分鐘SYM-H按原規則重選；事件全欄相同 |
| 事件分鐘 | 217,912列、13欄，全部欄位與遷移前相同，含NULL |
| 平滑與峰值 | 54,025列平滑、25場峰值，全欄相同，連時間差也相同 |
| 資料表比較 | 四張分析表雙向EXCEPT均0差異；只有來源／方法metadata按新分工更新 |
| 原始資料存取限制 | 真實建庫時禁止讀Phase 0資料及舊Phase 2資料庫，成功完成 |
| SQLite連接限制 | 真實建庫只允許連接Phase 1 SQLite，實際連入mean、minute、environment三份唯讀庫 |
| 模型呼叫限制 | 真實Phase 2建庫時將MSIS設為一呼叫就失敗，成功完成 |
| SQLite完整性 | integrity_check、外鍵、每場分鐘／平滑鍵值驗證通過 |
| 自動檢查 | Phase 1／三年Phase 2共66項通過，含跨午夜配對、缺天氣／模型、空值與拒絕覆寫 |

完整環境表無配對密度6,061分鐘、缺SME 79,045分鐘，全部保留列與NULL。25場窗口中仍有299個無配對分鐘，與遷移前相同。

Phase 1逐日計算模型，午夜前後樣本合成同一分鐘。Ap原來源沒有2023-07-01之前歷史，起始所需槽不足時模型留空；不新增下載、不造值。三年尾端不跨範圍取觀測。這些邊界不在目前25場窗口內。

## 交付與分工

- Phase 1新庫：`phases/phase1/data/sqlite/swarm_a_minute_environment_2023_2026.sqlite`；表 `minute_environment` 與 `environment_metadata`。[完整規格](../../phase1/docs/sqlite_handoff.md)。
- Phase 2新庫：`phases/phase2/data/sqlite/swarm_a_storm_analysis_2023_2026_v2.sqlite`。[完整規格](../docs/sqlite_handoff.md)。
- 原51欄分鐘表、34欄十秒mean不改。十秒mean仍供精確軌道窗口輔助；新增對外交接表都是一分鐘，不提供原生細節附表。
- Phase 2不讀舊候選庫；選事件、相位窗口、密度比值、覆蓋門檻、平滑與峰值留在Phase 2。
- 遷移前 `swarm_a_storm_analysis_2023_2026.sqlite` 及歷史checkpoint保留作證據；舊研究與Trial不自動換來源。

清理時確認四張分析表逐值與遷移前的庫一致，已刪除重複的 v2 檔。該次方法為 `phase2_phase1_minutes_3y_v2`，配對範圍為分鐘前後 30 秒，Phase 1 環境庫指紋為 `cdc920797dbc3662436c4c1d882334a700080849f1fed58523e9ed53a115379e`。

## 文件與保護

兩個Phase的README、交接規格、現行血緣、報告索引與Graphify已對應目前流程。舊報告保留當時版本；來源指紋、行號、主要呼叫與頁面JavaScript核對記在各自圖目錄的 `.graphify_validation.json`。Graphify只作導覽，需要CDN網路；本輪不以瀏覽器驗證連線。

建置前後檢查15,200個既有來源／受保護檔案的大小與修改時間：既有SQLite、Phase 0、十二年、raw來源與保存研究報告均未變；兩份目前報告索引屬本輪授權更新。方法、來源與新庫SHA-256記在機器驗證結果，沒有改原始紀錄。

這次證明交接與既有結果一致，不代表排除全部軌道控制、完成物理校準、因果證明或即時預報驗證。
