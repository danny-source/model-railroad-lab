# 鐵道模型第 4 課範例：模組標準

- `module_plan.py`：
  - 把 NTRAK、T-TRAK、Free-mo、FREMO H0、NMRA MS-1.0 的軌頂高度換成公釐；
  - 把各標準的最小半徑乘上比例，換算成實物半徑；
  - 依 Free-mo S2.6（高度差 3/4 吋的倍數）和 S3.14（坡度上限 2%）算坡道模組的最短長度；
  - 把 T-TRAK 模組當成向量依序累加，檢查環形佈局是否閉合，算佔地和外圈、內圈的軌道長度。
- `module_plan-output.txt`：實際執行的輸出。

```bash
python3 module_plan.py
```

只用標準庫，Python 3.8 以上。數字來源見程式開頭的註解，讀取日期 2026-12-08。
