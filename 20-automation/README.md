# 鐵道模型第 20 課：自動化與手機手控器的實驗

WiThrottle 的兩個實驗在 Debian 13 虛擬機上跑，編譯和模擬在一般電腦上跑，都不接任何硬體。

| 檔案 | 做什麼 | 環境 |
|---|---|---|
| `jmri_withrottle_server.py` | 在 JMRI 裡啟動 WiThrottle 伺服器，節流器用不接硬體的 DebugThrottle | JMRI 5.16、OpenJDK 21、JMRI 內建 Jython |
| `wt_client.py` | 照 WiThrottle 協定當一支手控器：報名字、取得 3 號車、開心跳、設速度，最後停止送心跳，看 JMRI 何時緊急停車 | Python 3 |
| `compile_check.sh` | 把 DCC-EX 指令站編譯三次（不啟用 EXRAIL、只有 `DONE`、官方兩列車範例），比較記憶體用量 | arduino-cli 1.6.0、arduino:avr 1.8.8、DCC-EX v5.6.6-Prod |
| `myAutomation.h` | DCC-EX 官方文件「Multiple inter-connected trains」範例，只加中文註解 | 給 `compile_check.sh` 用 |
| `exrail_sim.py` | 照 DCC-EX v5.6.6-Prod 原始碼的行為模擬 RESERVE／FREE：兩列、三列、四列車共用單線 | Python 3 |
| `witcontroller_build.sh` | 下載並編譯 ESP32 實體手控器 WiTcontroller v1.123（只編譯，沒有燒進板子） | arduino-cli、esp32:esp32 4.0.0 |

## 執行

JMRI 伺服器（在 JMRI 安裝目錄下，參數是執行秒數）：

```
java -Djava.awt.headless=true -Dpython.cachedir.skip=false -Dpython.cachedir=/tmp/jycache \
     -cp "jmri.jar:lib/*" org.python.util.jython jmri_withrottle_server.py 60
```

伺服器起來之後，在另一個終端機執行手控器（預設連 127.0.0.1:12090）：

```
python3 wt_client.py 127.0.0.1 12090
```

編譯與模擬：

```
bash compile_check.sh <CommandStation-EX 原始碼目錄的複本>
python3 exrail_sim.py
bash witcontroller_build.sh <工作目錄>
```

## 輸出

- `jmri_withrottle_server-output.txt`、`wt_client-output.txt`（同一次執行的兩端）
- `compile_check-output.txt`
- `exrail_sim-output.txt`
- `witcontroller_build-output.txt`

## 注意

- `compile_check.sh` 會改動傳進去的原始碼目錄（建立 `config.h`、放入 `myAutomation.h`），請用複本。
- `exrail_sim.py` 是模擬，不是實機結果。三列、四列車是另外加的情境，不在官方範例裡。
- `myAutomation.h` 和 `exrail_sim.py` 裡的腳本內容來自 DCC-EX 文件，授權是 GPL-3.0，和本目錄其他檔案不同。
