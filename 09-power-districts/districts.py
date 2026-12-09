#!/usr/bin/env python3
"""鐵道模型第 9 課：DCC 電源分區、斷路器、booster 與自動折返。

1. NMRA S-9.1 表 2.3：依軌距，加力器（power station）輸出和解碼器要承受的峰值電壓範圍。
2. NMRA TN-9：匯流排線電阻（表 2.1）造成的電壓降，以及「8A 加力器、迴路電阻要小於 1.5Ω
   才偵測得到短路」換算成匯流排能拉多遠。
3. 斷路器配合：子分區的斷路器要比加力器先跳，短路才只影響一個子分區。跳脫時間是假設值。
4. 自動折返：火車通過折返線時，折返器在第一個極性不合的接縫翻轉極性；
   火車的金屬車輪同時跨兩個接縫時翻轉也救不了。
5. TN-9 2.4：共用軌配線時，相鄰兩個分區的匯流排接反，接縫上會出現兩倍電壓。

數字來源（2026-12-08 讀取）：NMRA S-9.1（官網版本標 DRAFT，2026-06-16）、TN-9（2024-08-19）、
Digitrax AR1 說明書（2010）、PM74 說明書（2022）。只用標準庫，Python 3.8 以上。
"""

FT = 0.3048


def section(t):
    print(f"\n== {t}")


# ---------- 1. 電壓範圍 ----------
S91 = [  # 名稱, 加力器 min/nom/max, 解碼器 min/nom/max
    ("軌距 < 16.5mm（N 和更小）", (8.5, 12, 22), (7, 12, 24)),
    ("16.5–32mm（HO、S、O）", (8.5, 15, 22), (7, 15, 27)),
    ("> 32mm（大比例）", (8.5, 18, 24), (7, 18, 27)),
]


def voltages():
    section("NMRA S-9.1 表 2.3：軌道上的 DCC 峰值電壓")
    for name, ps, dec in S91:
        print(f"  {name}：加力器輸出 {ps[0]}–{ps[2]}V（標稱 {ps[1]}V）；解碼器要能在 {dec[0]}–{dec[2]}V 運作並承受")
    section("檢查加力器設定（示範數字）")
    for name, v in (("N 佈局設 14V", 14), ("HO 佈局設 23V", 23), ("HO 佈局設 8V", 8)):
        row = S91[0] if name.startswith("N") else S91[1]
        lo, hi = row[1][0], row[1][2]
        print(f"  {name}：{'在範圍內' if lo <= v <= hi else f'超出 {lo}–{hi}V'}")


# ---------- 2. 匯流排 ----------
AWG = {10: 0.9989, 12: 1.5880, 14: 2.5250, 16: 4.0160, 18: 6.3850, 20: 10.15, 22: 16.14}  # Ω/1000ft


def bus():
    section("TN-9：匯流排電壓降（來回兩條線都算），以 HO 標稱 15V 的 5% = 0.75V 為上限")
    print("  線徑     3A 時最長    5A 時最長    10A 時最長")
    for g in (10, 12, 14, 16, 18):
        cols = []
        for i in (3, 5, 10):
            L = 0.75 / (i * 2 * AWG[g] / 1000)
            cols.append(f"{L:5.0f}ft（{L * FT:4.1f}m）")
        print(f"  #{g} AWG  " + "  ".join(cols))
    section("TN-9 的例子：8A 加力器、12V（峰對峰），迴路電阻要小於 1.5Ω 才測得到短路")
    rmax = 12 / 8
    print(f"  12V ÷ 8A = {rmax:.1f}Ω")
    for g in (12, 14, 16, 18):
        L = rmax / (2 * AWG[g] / 1000)
        print(f"  只算 #{g} 匯流排：最遠 {L:5.0f}ft（{L * FT:5.1f}m）；實際還要加饋電線、鋼軌和接點電阻")
    print("  TN-9 的「硬幣測試」：在離加力器不同距離的地方，把硬幣放在兩根鋼軌上，確認斷路器會跳")


# ---------- 3. 斷路器配合 ----------
def breakers():
    section("斷路器配合：子分區 2 短路（跳脫時間是假設值）")
    booster_t = 0.10
    for sub_t in (0.01, 0.30):
        if sub_t < booster_t:
            res = "子分區 2 斷電，其他子分區照常運轉"
        else:
            res = "加力器先跳，整個分區斷電"
        print(f"  子分區斷路器 {sub_t * 1000:4.0f}ms、加力器 {booster_t * 1000:4.0f}ms → {res}")
    print("  PM74 說明書：每個子分區約 4A 跳脫，設計成比相容的加力器先動作")


# ---------- 4. 自動折返 ----------
def reverser(train_len, loop_len=100, start_match="G1"):
    """折返線兩端的接縫 G1、G2。主線從 G1 進、G2 出（對主線而言極性剛好相反），
    所以折返段的極性只能和其中一個接縫對上。火車沿著折返段前進，記錄每次觸發。
    回傳事件列表。"""
    match = start_match
    events = []
    pos_head = 0
    step = 5
    while pos_head - train_len <= loop_len + step:
        bridge_g1 = pos_head >= 0 > pos_head - train_len
        bridge_g2 = pos_head >= loop_len > pos_head - train_len
        if bridge_g1 and bridge_g2:
            events.append((pos_head, "同時跨 G1、G2：翻轉也有一個接縫不合 → 短路，加力器跳脫"))
            break
        for gap, bridged in (("G1", bridge_g1), ("G2", bridge_g2)):
            if bridged and match != gap:
                match = gap
                events.append((pos_head, f"跨 {gap} 時極性不合 → 折返器翻轉，現在和 {gap} 對上"))
        pos_head += step
    return events


def reverse_demo():
    section("自動折返：火車通過長 100 的折返段（長度單位任意）")
    for start in ("G1", "G2"):
        ev = reverser(40, start_match=start)
        print(f"  折返段一開始對上 {start}、車長 40：觸發 {len(ev)} 次")
        for p, e in ev:
            print(f"    車頭位置 {p:3d}：{e}")
    ev = reverser(120)
    print("  車長 120（比折返段長）：")
    for p, e in ev:
        print(f"    車頭位置 {p:3d}：{e}")
    print("  每個接縫最多翻一次；同一個接縫一直跳，AR1 說明書說是跳脫電流設太低")


# ---------- 5. 共用軌接反 ----------
def common_rail():
    section("TN-9 2.4：共用軌配線，相鄰兩個分區的匯流排接反")
    v = 15
    gap_v = 2 * v
    print(f"  兩邊都是 ±{v}V：正常時接縫兩邊同相，電壓差 0V；接反時差 {gap_v}V")
    print(f"  HO 解碼器上限（S-9.1）是 27V → 跨在接縫上的車會碰到 {gap_v}V")
    print("  TN-9：用共用軌時，加力器之間要接一條共同線（system common）")


if __name__ == "__main__":
    voltages()
    bus()
    breakers()
    reverse_demo()
    common_rail()
