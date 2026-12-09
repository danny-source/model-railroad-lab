#!/usr/bin/env python3
"""鐵道模型比例與軌距的換算，以及輪對檢查距（K）的判讀。

數值來源：
- 比例與軌距：MOROP NEM 010（2011）、NMRA S-4.2（2026-06-26）
- 輪對尺寸：NMRA S-4.2（2026-06-26）、NEM 310（2009）
只用標準庫，Python 3.8 以上。
"""

PROTOTYPE = {"標準軌": 1435.0, "日本窄軌": 1067.0}

# 實物軌距 → 縮成某比例後應有的軌距，和市售軌道實際用的軌距比較
CASES = [
    # 名稱, 實物軌距, 比例分母, 實際使用的模型軌距
    ("歐美 N、新幹線（1:160，9mm）", 1435.0, 160, 9.0),
    ("日規 N（窄軌 1:150，9mm）", 1067.0, 150, 9.0),
    ("H0（標準軌 1:87，16.5mm）", 1435.0, 87, 16.5),
    ("16 番（窄軌 1:80，16.5mm）", 1067.0, 80, 16.5),
    ("H0m 做法（窄軌 1:87，12mm）", 1067.0, 87, 12.0),
]

# 輪對尺寸（mm）：B 輪緣內側距、K 檢查距，各為 (最小, 最大)
WHEELS = {
    "N": {
        "NMRA S-4.2": {"B": (7.54, 7.70), "K": (8.05, 8.20)},
        "NEM 310": {"B": (7.4, 7.6), "K": (7.9, 8.1)},
    },
    "HO": {
        "NMRA S-4.2": {"B": (14.38, 14.61), "K": (15.14, 15.37)},
        "NEM 310": {"B": (14.4, 14.6), "K": (15.1, 15.3)},
    },
}


def gauge_table() -> None:
    print("== 縮尺後應有的軌距 vs 實際軌距")
    print(f"{'做法':<26}{'應有':>8}{'實際':>8}{'差異':>9}")
    for name, proto, scale, model in CASES:
        ideal = proto / scale
        diff = (model - ideal) / ideal * 100
        print(f"{name:<26}{ideal:>7.2f}mm{model:>6.1f}mm{diff:>+8.1f}%")
    print()
    print("== 如果要讓 1067mm 窄軌剛好落在 9mm 軌道上，比例應該是")
    print(f"1067 ÷ 9 = 1:{1067 / 9:.1f}")
    print(f"標準軌用 1:150 縮小時的軌距：1435 ÷ 150 = {1435 / 150:.2f}mm")
    print()


def check_wheelset(scale: str, b: float, t: float) -> None:
    """b：量到的輪緣內側距；t：輪緣厚度。K = B + T（兩份標準都寫 B = K − T）。"""
    k = b + t
    print(f"-- {scale} 輪對：B = {b:.2f}mm，輪緣厚 T = {t:.2f}mm → K = {k:.2f}mm")
    for std, lim in WHEELS[scale].items():
        res = []
        for key, val in (("B", b), ("K", k)):
            lo, hi = lim[key]
            ok = lo <= val <= hi
            res.append(f"{key} {'在範圍內' if ok else '超出'}（{lo}–{hi}）")
        print(f"   {std:<11}" + "；".join(res))


if __name__ == "__main__":
    gauge_table()
    print("== 輪對檢查（下面的量測值是示範用的假設數字，不是實測）")
    check_wheelset("N", 7.50, 0.55)
    check_wheelset("N", 7.65, 0.50)
    check_wheelset("HO", 14.30, 0.75)
    check_wheelset("HO", 14.50, 0.75)
