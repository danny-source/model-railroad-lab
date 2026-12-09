# 鐵道模型第 19 課：電腦控制軟體的實驗

三個實驗都在 Debian 13 虛擬機上跑，不接任何硬體。

| 檔案 | 做什麼 | 環境 |
|---|---|---|
| `jmri_ssl.py` | 用 JMRI 的 Simple Signal Logic 驅動五個虛擬號誌頭，重跑第 18 課 `signals.py` 的自動閉塞情境 | JMRI 5.16、OpenJDK 21、JMRI 內建 Jython |
| `jmri_loconet.py` | 讓 JMRI 扳 LocoNet 道岔 LT292，記下它送出的位元組和時間；把第 16 課那筆 `B2 23 72 1C` 餵給 JMRI 的感測器物件 | 同上 |
| `rocrail_client.py` | 照 Rocrail 客戶端協定（RCP）連上伺服器：要道岔清單、通電、扳道岔、模擬感測器，印出伺服器廣播 | Rocrail 26.12.8（revision 7621，debian12 i64）、Python 3 |

## 執行

JMRI（在 JMRI 安裝目錄下）：

```
java -Djava.awt.headless=true -Dpython.cachedir.skip=false -Dpython.cachedir=/tmp/jycache \
     -cp "jmri.jar:lib/*" org.python.util.jython jmri_ssl.py
```

`jmri_loconet.py` 用同一行指令。腳本最後有 `System.exit(0)`，不然 JMRI 的背景執行緒會讓程式停不下來。

Rocrail：在一個空資料夾放 Rocrail 附的 `demo/plan.xml`，啟動伺服器（`bin/rocrail -l <bin 路徑>`），預設會用虛擬主機（Virtual CS）、在 8051 埠等客戶端，再執行：

```
python3 rocrail_client.py 127.0.0.1 8051
```

## 輸出

- `jmri_ssl-output.txt`
- `jmri_loconet-output.txt`
- `rocrail_client-output.txt`

## 注意

- Rocrail wiki 的 RCP Scripting 頁寫明要有效的 SupportKey 才能用；本實驗在沒有金鑰的 26.12.8 上能用，不代表以後的版本也能。
- Rocrail 伺服器回傳的標頭前面有 `<?xml ...?>` 宣告和換行，`<xml>` 也沒帶 `name`，和 wiki 範例不同，`rocrail_client.py` 的解析已處理。
- 協定定義裡沒有感測器清單指令，`<model cmd="plan"/>` 在這次測試只回了 `<auto cmd="off"/>`，所以感測器 ID（`sb2e`）直接取自示範配置檔。
