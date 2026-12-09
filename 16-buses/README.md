# 鐵道模型第 16 課範例：佈局匯流排

`buses.py` 照各自的原始文件產生封包，並和文件裡的範例比對：

- LocoNet：校驗碼、opcode 長度位元、OPC_LOCO_ADR／OPC_SW_REQ／OPC_INPUT_REP，與存取時間（PE 1.0）；
- XpressNet：呼叫位元組同位、廣播「Alles An／Aus」範例（4.0 第 2.4 節）；
- s88-N：移位暫存器模型與掃描時間；
- BiDiB：CRC 與序列封包跳脫，比對 bidib.org 範例頁的兩個封包；
- LCC：拆解 S-9.7.2.1 的 `[195B4sss]` 例子，組出別名保留的 CID／RID／AMD（Node ID 是示範值）。

```bash
python3 buses.py
```

只用標準庫，Python 3.8 以上。沒有接任何實際的匯流排。
