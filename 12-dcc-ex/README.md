# 鐵道模型第 12 課範例：DCC-EX 的關鍵邏輯

`dccex_sim.py` 依 DCC-EX CommandStation-EX v5.6.6-Prod 原始碼，用 Python 重寫幾段關鍵邏輯，對照 NMRA／RCN：

- `<t cab speed dir>` 的檢查與速度換算（DCCEXParser.cpp）；
- 128 階、28 階速度封包（DCC.cpp），28 階編碼和 S-9.2 表逐一比對；
- 58µs 中斷狀態機產生的位元長度與前導（DCCTimer.h、DCCWaveform.cpp）；
- ACK 判斷：基準 + 50mA、脈衝 2000–20000µs（DCCACK.cpp）；
- 讀 CV 的 READ_CV_PROG 流程（問「是不是 0」）；
- 短路處理 ON → ALERT → OVERLOAD 與重試時間（MotorDriver.cpp）。

```bash
python3 dccex_sim.py
```

只用標準庫，Python 3.8 以上。這是照原始碼寫的模型，沒有編譯到 Arduino 上執行。
