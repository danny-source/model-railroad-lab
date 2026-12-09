# mrr-scale-gauge

〈鐵道模型比例與軌距〉（鐵道模型 1）的範例程式。

- `scale_table.py`：把實物軌距（1435mm、1067mm）按各種比例縮小，和實際使用的模型軌距比較；再用輪緣內側距 B 和輪緣厚 T 算出檢查距 K，對照 NMRA S-4.2 與 NEM 310 的範圍。
- `scale_table-output.txt`：實際執行的輸出。

```bash
python3 scale_table.py
```

輪對的量測值是示範用的假設數字，不是實際量到的。標準數值：NEM 010（2011）、NEM 310（2009）、NMRA S-4.2（2026-06-26）。

## 道岔模擬

- `turnout_sim.py`：依 NMRA S-1 的輪軌關係（K ≤ C、B > S、F < 車輪寬 ÷ 2、K + 車輪寬 > G），把 NMRA S-4.2／NEM 310 的輪對範圍和 NMRA S-3.2／NEM 110 的軌道範圍兩兩配對，做最壞情況檢查和 20 萬組均勻抽樣（亂數種子 1）。
- `turnout_sim-output.txt`：實際執行的輸出。

```bash
python3 turnout_sim.py
```

抽樣比例假設尺寸均勻分布，只表示兩份範圍互相衝突的部分有多大，不是實際出軌機率。
