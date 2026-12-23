# Phase 1 驗收環境證據

日期：2026-12-20。狀態：[done] 本次驗收實測基線。未改動環境、依賴或封存 Phase 0。以下版本與指紋不證明歷史 cache 曾使用相同檔案。

唯一 Python 入口：`D:\coding_project\science_project\.orekitvenv\Scripts\python.exe -B`。Python 3.10.2，64-bit。`pyvenv.cfg` 的 `include-system-site-packages=false`。

本次 fresh 重算初始化後，以 `java.lang.System.getProperty()` 取得實際 runtime：

```text
java.version = 25.0.2
java.home = D:\coding_project\science_project\.orekitvenv\Lib\site-packages\jdk4py\java-runtime
```

## 版本

| 套件 | 版本 |
| --- | --- |
| `astropy` | `6.1.7` |
| `astropy-iers-data` | `0.2026.9.21.0.56.25` |
| `numpy` | `2.2.6` |
| `pyerfa` | `2.0.1.5` |
| `orekit-jpype` | `13.1.8.0` |
| `JPype1` | `1.7.1` |
| `jdk4py` | `25.0.2.1` |

## 檔案指紋

SHA256 直接讀取下列實際檔案；路徑相對 repository 根目錄。`METADATA` 與 `RECORD` 的指紋只固定安裝描述與清單，不代表已逐一核對該套件所有安裝檔案。

| 檔案 | SHA256 |
| --- | --- |
| `.orekitvenv/pyvenv.cfg` | `b0555ff2f5d058c9020cda5c27d8f3008b9df2e333038262636652837a2cea3f` |
| `.orekitvenv/Scripts/python.exe` | `ccb0430d7d4dc0d0da41cbce529f3ca207e8a1f2508f81a99239527eaaba05e9` |
| `.orekitvenv/Lib/site-packages/jdk4py/java-runtime/release` | `42673bdc764f8c6a5b072a3e4d615a4b6da888ebcda3636676f127bcdfdbf4bd` |
| `.orekitvenv/Lib/site-packages/jdk4py/java-runtime/bin/server/jvm.dll` | `e8376ef1b5d906956a0f23e664822e3a9d0caa122a9bd1c9d63a7709bf27f6c6` |
| `.orekitvenv/orekit-data/Potential/eigen-6s.gfc` | `4cfe6e2e0dba6297952d19b5fd43571c7fc152a4ec4625981fb17b189a05d67d` |
| `.orekitvenv/orekit-data/Earth-Orientation-Parameters/IAU-1980/finals.all` | `7254d8af6fa17225a85272b2acd92677c54bc6197e717ade617882cc50b2716a` |
| `.orekitvenv/orekit-data/Earth-Orientation-Parameters/IAU-2000/finals2000A.all` | `58b5c44e4a172a353ef18790efa5d87b86aac1396a56a659ff8fb8bcc95420ef` |
| `.orekitvenv/orekit-data/tai-utc.dat` | `96017d361fda96801547dc7846c25d4a529ad48128a2aa849962966ad5b95eeb` |
| `.orekitvenv/orekit-data/itrf-versions.conf` | `3c3c31e85e1098fb116b401ce256b1617a20b2e38612aa9d2b35d4f17f03498a` |
| `.orekitvenv/Lib/site-packages/astropy_iers_data/data/eopc04.1962-now` | `6c1e052b7822ba84e793e28aa14080552f53d5c66b739cd0e67cb4b46d0e7815` |
| `.orekitvenv/Lib/site-packages/astropy_iers_data/data/finals2000A.all` | `d7adc96fca77e27746586e8b7dd75376eebbc82ba5f65ced13379cf0ebd62327` |
| `.orekitvenv/Lib/site-packages/astropy_iers_data/data/Leap_Second.dat` | `6cb6f5d4b819f2e568e25db4b0b26d89dedf031fdffb18bc94d40f4e94e268d7` |
| `.orekitvenv/Lib/site-packages/orekit_jpype/jars/hipparchus-core-4.0.3.jar` | `4534cd97d6162277e3c18dac5651b89fc5b9819f18140b6456a034689616590a` |
| `.orekitvenv/Lib/site-packages/orekit_jpype/jars/hipparchus-filtering-4.0.3.jar` | `5947d32626a5d4b06143a4c071eb3b9b1b2c4ea220763061d2a7bf5d27f81a8c` |
| `.orekitvenv/Lib/site-packages/orekit_jpype/jars/hipparchus-fitting-4.0.3.jar` | `d04b1a6ccebdb0233c591c2009af521986f3edb73f1d6be7ac2a68dd88b281b5` |
| `.orekitvenv/Lib/site-packages/orekit_jpype/jars/hipparchus-geometry-4.0.3.jar` | `4b55c45b2900869625e9c99f6e439f6f521145d9cb0bf44865a538904941f66d` |
| `.orekitvenv/Lib/site-packages/orekit_jpype/jars/hipparchus-ode-4.0.3.jar` | `d9a3024e8897bc51a0123c7493b22ba7e34a7489db56450dace22d0a39b06d3e` |
| `.orekitvenv/Lib/site-packages/orekit_jpype/jars/hipparchus-optim-4.0.3.jar` | `9eb886b4ba4e1d9fbfb882394d4a45fbe975e2d525bdecda2f895b5eaa5fe797` |
| `.orekitvenv/Lib/site-packages/orekit_jpype/jars/hipparchus-stat-4.0.3.jar` | `1b6322c010efa63d4e43a95ae50d75f36e020db2e60a10805a0eb38283c5816c` |
| `.orekitvenv/Lib/site-packages/orekit_jpype/jars/orekit-13.1.8.jar` | `3c16fffbe7e72cc5ab139a6727eefadb99c1f60c0f3013a45c8ad7f95672bc03` |
| `.orekitvenv/Lib/site-packages/orekit_jpype/jars/rugged-4.0.1.jar` | `fb3fa7a7b61a8f566b2a640d8859a3b3ec0b8ecf401cfdb132a2a910002a1c7d` |
| `.orekitvenv/lib/site-packages/astropy-6.1.7.dist-info/METADATA` | `16d8c3504c36dba0e5000c510a804f8d94cdf2690f01b9713159e7ada1b68da9` |
| `.orekitvenv/lib/site-packages/astropy-6.1.7.dist-info/RECORD` | `864566699253cffedaf74782005d1ce11052f3e9f1f95b5cd429c0bcc1b22783` |
| `.orekitvenv/lib/site-packages/astropy_iers_data-0.2026.9.21.0.56.25.dist-info/METADATA` | `0114aed72bba5d2c0d640b29f37668162394d169a65c4ab12fdbbf2bba908074` |
| `.orekitvenv/lib/site-packages/astropy_iers_data-0.2026.9.21.0.56.25.dist-info/RECORD` | `9f2c3d4da013c853596f89af91952d2aa99e13dc04506efabc224f28760383b3` |
| `.orekitvenv/lib/site-packages/numpy-2.2.6.dist-info/METADATA` | `229f3544b02805e0f6a12030e155d8a45fd3a4100b3291574175e6a76f20e1e1` |
| `.orekitvenv/lib/site-packages/numpy-2.2.6.dist-info/RECORD` | `bcae9510034f246f3b87a44d69ef910fc4db1fadb50501930b3899fdc843abb8` |
| `.orekitvenv/lib/site-packages/pyerfa-2.0.1.5.dist-info/METADATA` | `e39ba16b62f3ffba24e7eee3ddbb34e3a40626ca572748f419f0616ac8506306` |
| `.orekitvenv/lib/site-packages/pyerfa-2.0.1.5.dist-info/RECORD` | `dfd5b274b6c66f474f75520652b50210983abc383011b4ac3b9946b96df05550` |
| `.orekitvenv/lib/site-packages/orekit_jpype-13.1.8.0.dist-info/METADATA` | `d7ddcb4110ca537bdd78b7ea06e70e70527846d2a3a23d7918fba6d90beaf82a` |
| `.orekitvenv/lib/site-packages/orekit_jpype-13.1.8.0.dist-info/RECORD` | `7f40b08c65fd2fc00f090a2fdd9d8588a2e0f35764e42ece805335ac1cf41dab` |
| `.orekitvenv/lib/site-packages/jpype1-1.7.1.dist-info/METADATA` | `48e8ce99fddae701e84735829069942c83f39d675dba90b4edcca8155784be63` |
| `.orekitvenv/lib/site-packages/jpype1-1.7.1.dist-info/RECORD` | `a565c98894bc7f589f3570349b8d546675d1b54c0d337c9d02748d72da6fb957` |
| `.orekitvenv/lib/site-packages/jdk4py-25.0.2.1.dist-info/METADATA` | `97b599e7fd40d6042635cf1950c39b65663bac1f589aed5b87010f1b80577ff8` |
| `.orekitvenv/lib/site-packages/jdk4py-25.0.2.1.dist-info/RECORD` | `fce7f0fb3c315de7b6deee9afd70a9a58d2619140ad35e671fdfbcef70d0e46e` |

## 分層無快取重算

以唯一 Python 入口從 Phase 0 十二年 raw SQLite 的 `swarm_a_states` 讀取原始七欄，呼叫 `calculate_batch()`；所有 SQLite 來源使用 `mode=ro`。不帶 cache，不發布或改寫資料，結果僅在記憶體比較。

30 窗共 1,798 筆，與已發布十二年 mean 的全部 34 欄零差異；其中三年重疊區 8 窗共 478 筆，與三年 mean 全部 34 欄零差異。23 個 mean 數值欄與 `u_rad` 的最大絕對差各為 `0.0`；`pod_frame` 另核對全部為 `ITRF`。每窗均零差異。末端窗 58 筆，其餘各 60 筆。

每年取第一段連續 10 分鐘、逐分鐘 `abs(sym_h_nt)<=20` 且 `ae_nt<=200`、有 60 筆 POD 的窗口；事件取該年 P2R2 `storm_event_v2` 最低 `symh_min_nt` 的 `t0` 前後各 5 分鐘。另取閏秒轉折、2020 POD 缺口兩側及期間邊界，重複窗口去重。2014、2019、2020 無 P2R2 事件候選。這是工程覆蓋，不是平靜物理分類或統計保證。

以下為 UTC `[start_us, stop_us)`；每窗 600 秒。`quiet_2017_leap_after` 同時覆蓋 2017 閏秒轉折後窗口。2020 gap 相鄰 POD 鍵為 `1603065572000000` 與 `1603929582000000`。

| 窗口 | start_us | stop_us |
| --- | ---: | ---: |
| `quiet_2014_range_start` | 1404172800000000 | 1404173400000000 |
| `quiet_2015` | 1420070400000000 | 1420071000000000 |
| `event_S20150317T2247` | 1426632120000000 | 1426632720000000 |
| `leap_before_2015` | 1435708200000000 | 1435708800000000 |
| `leap_after_2015` | 1435708800000000 | 1435709400000000 |
| `event_S20160101T0107` | 1451610120000000 | 1451610720000000 |
| `quiet_2016` | 1451699160000000 | 1451699760000000 |
| `leap_before_2017` | 1483228200000000 | 1483228800000000 |
| `quiet_2017_leap_after` | 1483228800000000 | 1483229400000000 |
| `event_S20170908T0108` | 1504832580000000 | 1504833180000000 |
| `quiet_2018` | 1514781120000000 | 1514781720000000 |
| `event_S20180826T0711` | 1535267160000000 | 1535267760000000 |
| `quiet_2019` | 1546300800000000 | 1546301400000000 |
| `quiet_2020` | 1577836800000000 | 1577837400000000 |
| `gap_before_2020` | 1603064982000000 | 1603065582000000 |
| `gap_after_2020` | 1603929582000000 | 1603930182000000 |
| `quiet_2021` | 1609459200000000 | 1609459800000000 |
| `event_S20211104T1244` | 1636029540000000 | 1636030140000000 |
| `quiet_2022` | 1640995200000000 | 1640995800000000 |
| `event_S20221107T1720` | 1667841300000000 | 1667841900000000 |
| `quiet_2023` | 1672533060000000 | 1672533660000000 |
| `event_S20230424T0403` | 1682308680000000 | 1682309280000000 |
| `overlap_start` | 1688169600000000 | 1688170200000000 |
| `quiet_2024` | 1704067200000000 | 1704067800000000 |
| `event_S20240511T0214` | 1715393340000000 | 1715393940000000 |
| `quiet_2025` | 1735950600000000 | 1735951200000000 |
| `event_S20251112T0359` | 1762919640000000 | 1762920240000000 |
| `quiet_2026` | 1767225600000000 | 1767226200000000 |
| `event_S20260120T1152` | 1768909620000000 | 1768910220000000 |
| `range_end` | 1782863400000000 | 1782864000000000 |

此結果驗證固定環境下的分層數值重現，不是兩份 mean 全量無快取重算，也不證明平均化模型、frame 對映或真實 drag 的物理精度。
