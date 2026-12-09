# model-railroad-lab

DA2 Dev「鐵道模型」系列教學的實驗程式。每個資料夾對應一課，裡面有程式、實際執行的輸出（`*-output.txt`）和說明（`README.md`）。

所有實驗都在電腦或虛擬機上做，沒有接實體軌道或解碼器。給硬體用的程式只做到編譯，或搬到電腦上模擬執行，各課 README 寫明環境。

## 各課

| 課 | 資料夾 | 文章標題 |
|---|---|---|
| 1 | [`01-scale-gauge/`](01-scale-gauge/) | 鐵道模型比例與軌距：日規 N 為什麼是 1:150，歐美 N 是 1:160 |
| 2 | [`02-other-scales/`](02-other-scales/) | OO、TT、S、O、G、T 與窄軌代號：鐵道模型的其他比例怎麼讀 |
| 3 | [`03-turnouts/`](03-turnouts/) | 道岔號數、岔心與軌條 Code：用 XTrackCAD 看懂模型道岔 |
| 4 | [`04-modules/`](04-modules/) | 模組化佈局：NTRAK、T-TRAK、Free-mo、FREMO 的高度、軌道位置與坡度 |
| 5 | [`05-japan-n/`](05-japan-n/) | 日規 N 的兩套軌道：KATO Unitrack 和 TOMIX Fine Track 的規格、控制器與室內燈 |
| 6 | [`06-european/`](06-european/) | 歐規 NEM、Märklin 交流三軌與英國 OO：供電系統、換向脈衝與聯結器高度 |
| 7 | [`07-american/`](07-american/) | 美規 NMRA、Kadee 聯結器與 Lionel 三軌：直流方向、聯結器高度和指令控制 |
| 8 | [`08-dc-control/`](08-dc-control/) | 類比直流、PWM 與區間控制：電壓、極性和兩台控制器怎麼分工 |
| 9 | [`09-power-districts/`](09-power-districts/) | DCC 電源分區、斷路器與自動折返：短路只斷一段，折返線不用手動切換 |
| 10 | [`10-dcc-packets/`](10-dcc-packets/) | DCC 波形與封包：從 58 微秒的半位元到 XOR 檢查位元組 |
| 11 | [`11-decoder-cv/`](11-decoder-cv/) | 解碼器介面與 CV：從 8 針插頭到程式設定軌 |
| 12 | [`12-dcc-ex/`](12-dcc-ex/) | DCC-EX 自建主機：讀原始碼看標準怎麼變成程式 |
| 13 | [`13-nmradcc/`](13-nmradcc/) | 用 NmraDcc 自製附件解碼器與監聽器：把函式庫搬到電腦上測 |
| 14 | [`14-protocols/`](14-protocols/) | DCC 以外的數位協定：Selectrix、Märklin、Z21 怎麼說話 |
| 15 | [`15-railcom/`](15-railcom/) | RailCom、DCC-A 與 Transponding：讓解碼器回話 |
| 16 | [`16-buses/`](16-buses/) | 佈局匯流排：LocoNet、XpressNet、s88、BiDiB、LCC |
| 17 | [`17-detection-turnouts/`](17-detection-turnouts/) | 佔用偵測與道岔驅動：電阻輪組、比流器、電磁、慢速馬達與伺服 |
| 18 | [`18-signals-interlocking/`](18-signals-interlocking/) | 號誌與聯鎖：自動閉塞、進路鎖定、DCC 號誌封包 |
| 19 | [`19-control-software/`](19-control-software/) | 電腦控制軟體：JMRI、Rocrail、iTrain、TrainController |
| 20 | [`20-automation/`](20-automation/) | 自動化與手機手控器：EXRAIL、WiThrottle、Engine Driver、ESP32 手控器 |
| 21 | [`21-maintenance/`](21-maintenance/) | 維護與故障排除：車會頓、不會動、讀不到 CV 時從哪裡查 |
| 22 | [`22-taiwan/`](22-taiwan/) | 台灣的鐵道模型：台鐵、高鐵、阿里山三種軌距怎麼縮小 |

## 授權

除下列檔案外，本 repo 採用 MIT 授權（見 `LICENSE`）。

| 檔案 | 授權 | 原因 |
|---|---|---|
| `20-automation/myAutomation.h` | GPL-3.0-only | 內容照抄 DCC-EX 文件範例（DCC-EX/dcc-ex.github.io，GPL-3.0） |
| `20-automation/exrail_sim.py` | GPL-3.0-only | 內含上面那份範例腳本的改寫 |

GPL-3.0 全文見 `LICENSES/GPL-3.0.txt`。

程式裡引用的標準與規格（NMRA、NEM、各廠商協定文件）只摘錄計算用的數值與公式，出處寫在各檔案的註解裡。
