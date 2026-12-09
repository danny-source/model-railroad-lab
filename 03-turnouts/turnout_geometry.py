#!/usr/bin/env python3
"""道岔號數、岔心角度與導曲線半徑。

1. 用 NMRA TN-12（2015-03-05）的定義算岔心角度：angle = 2 * atan(1 / (2n))，
   和 NMRA RP-12.31（HO 直尖軌道岔，2015-02）表格的 Frog Angle 比對。
2. 「整段都是一個圓弧」的簡化模型 R = G / (1 - cos angle)，和 RP-12.31 的導曲線半徑比較。
3. 讀 XTrackCAD 的零件庫（.xtp），從每個道岔兩個出口端點的方向差，反推它相當於幾號岔心。

用法：
    python3 turnout_geometry.py                       # 只跑 1、2
    python3 turnout_geometry.py /usr/share/xtrkcad/params/HO-Peco-Code83.xtp ...
零件庫來自 XTrackCAD 5.3.0GA（Debian 套件 xtrkcad 1:5.3.0GA-1.1），單位是吋。
只用標準庫，Python 3.8 以上。
"""

import math
import re
import sys

IN = 25.4

# NMRA RP-12.31 HO Scale Straight Switch Turnout：(18) Frog Angle、(11) Curved Rail Radius（吋）
RP1231 = {
    4: (14.250, 13.925), 5: (11.421, 23.198), 6: (9.527, 35.379), 7: (8.171, 45.132),
    8: (7.153, 60.469), 9: (6.360, 76.373), 10: (5.725, 97.475), 11: (5.205, 114.833),
    12: (4.772, 138.214), 13: (4.405, 165.598), 14: (4.091, 195.945),
    15: (3.818, 213.155), 16: (3.580, 248.493), 17: (3.369, 282.571),
    18: (3.182, 319.342), 19: (3.015, 363.285), 20: (2.864, 410.513),
}
HO_GAUGE_IN = 0.649  # NMRA S-3.2 HO 軌距最小值（吋）


def frog_angle(n: float) -> float:
    return math.degrees(2 * math.atan(1 / (2 * n)))


def frog_number(angle_deg: float) -> float:
    return 1 / (2 * math.tan(math.radians(angle_deg) / 2))


def check_rp12() -> None:
    print("== 岔心角度公式 vs NMRA RP-12.31（HO）")
    worst = 0.0
    for n, (rp_angle, _) in RP1231.items():
        worst = max(worst, abs(frog_angle(n) - rp_angle))
    print(f"4 到 20 號共 {len(RP1231)} 個，公式和表格最大差 {worst:.4f} 度")
    print()
    print("== 導曲線半徑：簡化成一整段圓弧 vs RP-12.31（HO，mm）")
    print(f"{'號數':>4}{'岔心角':>9}{'簡化模型':>10}{'RP-12.31':>10}{'比例':>7}")
    for n in (4, 5, 6, 8, 10, 12):
        a, rp_r = RP1231[n]
        simple = HO_GAUGE_IN / (1 - math.cos(math.radians(a)))
        print(f"{'#' + str(n):>4}{a:>8.2f}°{simple * IN:>9.0f}{rp_r * IN:>10.0f}{rp_r / simple:>7.2f}")
    print()


# NMRA RP-15.1 表 2：實物鋼軌（磅/碼、高度吋）縮到 HO（1:87.1）和 N（1:160）後的高度（吋）
RP151_T2 = [  # 標準, 磅/碼, HO, N
    ("PRR", 155, .092, .050), ("AREA", 140, .084, .046), ("AREA", 132, .082, .045),
    ("AREA", 115, .076, .041), ("AREA", 100, .069, .038), ("AREA", 90, .065, .035),
    ("ASCE", 85, .060, .032), ("ASCE", 80, .057, .031), ("ASCE", 75, .055, .030),
    ("ASCE", 70, .053, .029), ("ASCE", 65, .051, .028), ("ASCE", 60, .049, .027),
    ("ASCE", 55, .047, .025), ("ASCE", 50, .044, .024), ("ASCE", 45, .042, .023),
    ("ASCE", 40, .040, .022), ("ASCE", 35, .038, .021), ("ASCE", 30, .036, .020),
    ("ASCE", 25, .032, .017),
]


def rail_codes() -> None:
    print("== 軌條 Code：高度 = Code / 1000 吋（NMRA RP-15.1 表 1），最接近的實物鋼軌（表 2）")
    for scale, col, codes in (("HO", 2, (100, 83, 70, 55)), ("N", 3, (80, 55, 40))):
        for code in codes:
            h = code / 1000
            best = min(RP151_T2, key=lambda r: abs(r[col] - h))
            top = RP151_T2[0][col]
            note = f"比表中最重的 PRR 155 磅（{top:.3f} 吋）還高" if h > top + 0.003 else f"約等於 {best[0]} {best[1]} 磅（{best[col]:.3f} 吋）"
            print(f"  {scale:<3}Code {code:<4}{h:.3f} 吋 = {h * IN:.2f}mm  {note}")
    print()


def parse_xtp(path: str):
    """回傳 [(名稱, [端點角度...], [圓弧半徑...], 有無 Reverse 路徑)]。"""
    parts, cur = [], None
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if s.startswith("TURNOUT "):
                m = re.search(r'"(.*)"', s)
                cur = {"name": m.group(1) if m else s, "ends": [], "radii": [], "rev": False}
            elif cur is None:
                continue
            elif s.startswith("E "):
                cur["ends"].append(float(s.split()[3]))
            elif s.startswith("C "):
                r = abs(float(s.split()[3]))  # C 顏色 線寬 半徑 圓心x 圓心y 起角 掃角
                if r > 0:
                    cur["radii"].append(r)
            elif s.startswith('P "Reverse"'):
                cur["rev"] = True
            elif s.startswith("END"):  # 有的檔案寫成 END$SEGS
                parts.append(cur)
                cur = None
    return parts


def survey(path: str) -> None:
    print(f"== {path.rsplit('/', 1)[-1]}")
    for p in parse_xtp(path):
        name = p["name"].replace("\t", " ")
        if len(p["ends"]) != 3 or not p["rev"]:
            continue
        if re.search(r"curve", name, re.I):
            continue  # 曲線道岔另計
        if re.search(r"left|-L\d*\b|L\d+", name) is None and not re.search(r"left", name, re.I):
            continue  # 左右開對稱，只列左開
        d = abs(p["ends"][1] - p["ends"][2]) % 360
        d = min(d, 360 - d)
        if d < 0.5:
            continue
        r = min(p["radii"]) * IN if p["radii"] else float("nan")
        print(f"  {name[:58]:<58} {d:6.2f}°  相當 #{frog_number(d):4.1f}  最小半徑 {r:6.0f}mm")
    print()


if __name__ == "__main__":
    check_rp12()
    rail_codes()
    for path in sys.argv[1:]:
        survey(path)
