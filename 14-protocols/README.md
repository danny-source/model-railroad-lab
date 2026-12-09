# 鐵道模型第 14 課範例：DCC 以外的協定

`protocols.py` 照各自的原始文件寫編碼器，再和文件裡的範例比對：

- Selectrix：NEM 681 的地址例子（BA 0100、頻道 4 → 75）、位元轉極性與反解、封包與輪詢時間（NEM 680 標稱值）；
- Roco Z21 LAN：LAN_X_SET_TRACK_POWER_OFF 範例、LAN_X_SET_LOCO_DRIVE、道岔地址換算（規格 5.2 的程式碼）；
- Märklin CS2 CAN：規格 3.4 的三個速度範例、CAN-ID 拆解、13 bytes UDP 封包、Loc-ID 區段。

```bash
python3 protocols.py
```

只用標準庫，Python 3.8 以上。沒有連上真的 Z21、CS2 或 Selectrix 主機。
