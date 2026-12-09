# 鐵道模型第 21 課：維護與故障排除的實驗

`jmri_prog_errors.py` 在 Debian 13 虛擬機的 JMRI 上跑，其餘在一般電腦上跑，都不接任何硬體。

| 檔案 | 做什麼 | 環境 |
|---|---|---|
| `pickup_sim.py` | 簡化模型：兩根鋼軌隨機散布髒點，比較集電輪數、車輪髒污對斷電次數與長度的影響 | Python 3 |
| `dccex_read_sim.py` | 照 DCC-EX v5.6.6-Prod 的 `READ_CV_PROG` 與自動重試，模擬程式設定軌讀 CV；重現 DCC-EX 文件 `<D ACK ON>` 範例，再看 ACK 遺失、假 ACK 的影響 | Python 3 |
| `jmri_prog_errors.py` | 印出 JMRI 程式設定器的 12 種錯誤碼文字；用假通訊物件餵 DCC-EX 的回覆，看 OK、-1、沒有回應時 JMRI 怎麼報 | JMRI 5.16、OpenJDK 21、JMRI 內建 Jython |
| `address_doctor.py` | 照 NMRA S-9.2.1、S-9.2.2 與 RCN-225 的規則，從 CV 判斷車輛聽哪個地址、重聯、解碼器鎖 | Python 3 |

## 執行

```
python3 pickup_sim.py          # 約 30 秒
python3 dccex_read_sim.py
python3 address_doctor.py
```

JMRI（在 JMRI 安裝目錄下）：

```
java -Djava.awt.headless=true -Dpython.cachedir.skip=false -Dpython.cachedir=/tmp/jycache \
     -cp "jmri.jar:lib/*" org.python.util.jython jmri_prog_errors.py
```

第 4 個情境要等 JMRI 的 90 秒逾時，整支程式約 90 秒跑完。

## 輸出

- `pickup_sim-output.txt`
- `dccex_read_sim-output.txt`
- `jmri_prog_errors-output.txt`
- `address_doctor-output.txt`

## 注意

- `pickup_sim.py` 的車輪間距、髒點大小與密度、車速都是假設值，只能看趨勢，不是實測。
- `dccex_read_sim.py` 的 ACK 時間（34 ms、144 ms）取自 DCC-EX 文件的單一範例紀錄，不是規格；ACK 遺失與假 ACK 的機率是參數。
- `address_doctor.py` 只處理規格寫明的規則，各廠商自訂的 CV 不在範圍內。
