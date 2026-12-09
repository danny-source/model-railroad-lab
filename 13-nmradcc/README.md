# 鐵道模型第 13 課範例：NmraDcc 附件解碼器與監聽

- `address_map.py`：照 NMRA S-9.2.1 2.4.1 編碼附件地址（Linear／Non-Linear），和標準表 2.2 逐列比對；用 NmraDcc 原始碼的公式算出函式庫回報的板地址、輸出地址。
- `host/`：在電腦上編譯 NmraDcc 本身的測試外框。
  - `stub/`：最小的 Arduino.h、EEPROM.h 替身（只為測試）；
  - `host_main.cpp`：依波形改變腳位電位、呼叫函式庫的中斷函式，印出回呼；
  - `gen_packets.py`：照 S-9.2.1／S-9.2 產生測試封包；
  - `run.sh`：下載 NmraDcc 2.0.17（commit 15e8eb5），用 g++ 編譯並執行；`run-output.txt` 是實際輸出。
- `turnout_sniffer/`：兩路道岔解碼器兼監聽器的 sketch，`compile-output.txt` 是 arduino-cli 1.6.0 + esp32 核心 4.0.0 的編譯結果。

```bash
python3 address_map.py
sh host/run.sh
arduino-cli compile -b esp32:esp32:esp32 turnout_sniffer   # 需要先安裝 NmraDcc 函式庫
```

sketch 只編譯過，沒有燒錄、沒有接軌道測試。
