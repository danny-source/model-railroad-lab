# 鐵道模型第 7 課範例：美規 NMRA、Kadee、Lionel

- `american.py`：
  - 把 NMRA S-2 聯結器高度表乘回比例，驗證公差是 1.5 吋 ÷ 比例，並用範圍檢查 HO 量測值（示範數字）；
  - 依 S-9 5.2「右手邊鋼軌為正就前進」，模擬兩台車頭相反的機車在直流下的方向，和 DCC（S-9.2 方向位元）比較；
  - Kadee 延遲解聯的狀態變化（依 Kadee 官網文字整理）；
  - Lionel Legacy：固定 18V 交流、列車編號 1–99、CAB-1 只能控制 1–9 號列車；
  - S-9 表 4.2 依軌距的峰值電壓，和 RP-9 的電源輸出範圍。
- `american-output.txt`：實際執行的輸出。

```bash
python3 american.py
```

只用標準庫，Python 3.8 以上。來源讀取日期 2026-12-08。
