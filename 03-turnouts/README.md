# 鐵道模型第 3 課範例：道岔號數與岔心接線

- `turnout_geometry.py`：
  - 用 NMRA TN-12 的定義算岔心角度 `2 × atan(1 ÷ (2n))`，和 NMRA RP-12.31（HO 直尖軌道岔）的表格比對；
  - 把導曲線簡化成一整段圓弧，和 RP-12.31 的半徑比較；
  - 依 NMRA RP-15.1 表 1、表 2 對照軌條 Code 和實物鋼軌；
  - 讀 XTrackCAD 的零件庫（`.xtp`），從出口端點的方向差反推相當幾號。
- `frog_wiring.py`：把道岔的鋼軌當成導體，模擬三種岔心接線（全部接在一起、岔心用開關切換、絕緣岔心）在有無斷口、直線或分歧時，會不會短路、有沒有斷電段。
- `*-output.txt`：實際執行的輸出。

```bash
python3 turnout_geometry.py                        # 只跑公式、半徑、軌條 Code
python3 turnout_geometry.py /usr/share/xtrkcad/params/HO-Peco-Code83.xtp ...
python3 frog_wiring.py
```

零件庫來自 XTrackCAD 5.3.0GA（Debian 套件 xtrkcad 1:5.3.0GA-1.1），單位是吋。只用標準庫，Python 3.8 以上。

`frog_wiring.py` 是程式模擬，沒有用實體道岔和電源測試。
