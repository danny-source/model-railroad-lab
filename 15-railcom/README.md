# 鐵道模型第 15 課範例：RailCom 與 DCC-A

`railcom.py` 照 RCN-217、RCN-218 與 NMRA S-9.3.2 草案寫：

- 4 aus 8 編碼表（和兩份文件比對過完全相同）、單一與兩個位元錯誤的偵測率、碰撞模型（本站推論：偵測器看到 AND）；
- cutout 時序與每個頻道的位元組預算；
- 頻道 1 地址資料報（ID 1、ID 2）與頻道 2 的 DYN 速度；
- DCC-A：CRC（x^8+x^5+x^4+1）重建附錄 C.2 表格、附錄 C.5 範例得 0x4C；LOGON_ENABLE、LOGON_ASSIGN 封包；
- 退避模擬（簡化模型，所有車同時上軌）。

```bash
python3 railcom.py
```

只用標準庫，Python 3.8 以上。沒有連接真的偵測器或解碼器。
