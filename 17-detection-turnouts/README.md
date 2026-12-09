# 鐵道模型第 17 課範例：佔用偵測與道岔驅動

`detection_turnouts.py` 用各家說明書和原始碼裡的數字做計算：

- 電阻輪組：不同電阻在 14V／17V 下的電流和發熱（電壓取 NMRA TN-9 表 2.3，電阻規格取 NCE 的 0805、1/10W）；
- NCE BD-20：比流器圈數對應的偵測門檻（說明書表 2）、各加力器允許的圈數（表 1）、要幾組 10kΩ 輪軸才偵測得到；
- 漏電誤判：同一個門檻下，兩軌之間的漏電電阻低到多少會被當成有車；
- Circuitron Tortoise：停轉電流 16mA 時一個電源能推幾台、串 LED 後馬達剩多少電壓；
- 伺服：Arduino Servo 1.3.0 的角度對脈波寬度換算（整數 `map()`），DCC-EX 5.6.6 PCA9685 計數值和慢動作步數。

```bash
python3 detection_turnouts.py
```

只用標準庫，Python 3.8 以上。沒有接任何實際的偵測器或轉轍機；`detection_turnouts-output.txt` 是本站執行的輸出。慢動作那段的起訖計數值（205、410）是本站示範值。
