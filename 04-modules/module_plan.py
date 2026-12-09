#!/usr/bin/env python3
"""鐵道模型第 4 課：四種模組標準的數字換算，和把模組接成一圈的模擬。

1. 把 NTRAK、T-TRAK、Free-mo、FREMO H0 的關鍵數字換成公釐，並換算成實物尺寸。
2. Free-mo 坡度：端板高度以 3/4 吋為一級、坡度上限 2%，算爬一級要多長。
3. 把 T-TRAK 模組依序接起來（直線、90° 彎道），用向量累加檢查是否回到起點，
   算出外圈、內圈的軌道長度和佔地。

數字來源（2026-12-08 讀取）：
  NTRAK Standards（ntrak.org）、T-TRAK Standards（ntrak.org）、
  The Official Free-mo Standard（free-mo.org，修訂 2026-08-02）、
  FREMO H0 – Modular Standard Version 2（2010-05-02）、NMRA MS-1.0（5/17/00）。
只用標準庫，Python 3.8 以上。
"""

import math

IN = 25.4


def section(t):
    print(f"\n== {t}")


def heights():
    section("軌面高度（從地板量到軌頂）")
    rows = [
        ("NTRAK（N）", 40 * IN, 1 * IN, "腳可調 ±1 吋"),
        ("NMRA MS-1.0 的 N、HO", 40 * IN, None, "表上 Z 到 HO 都是 40 吋"),
        ("Free-mo（HO）", 50 * IN, 1 * IN, "50 吋是最低，最高 62 吋，腳可調 ±1 吋"),
        ("FREMO H0", 1300, 15, "可調 ±15mm"),
    ]
    for name, h, adj, note in rows:
        a = f"±{adj:.0f}mm" if adj else "—"
        print(f"  {name:<22}{h:7.0f}mm  調整 {a:<8}{note}")
    print("  T-TRAK（N）            放在桌上，桌面到 Unitrack 底部 70–101mm（2¾–4 吋）")


def radii():
    section("最小半徑換算成實物（模型半徑 × 比例）")
    rows = [
        ("Free-mo 幹線", 42 * IN, 87.1, "S3.12"),
        ("FREMO H0-Europa", 2000, 87, "4.2.3"),
        ("FREMO H0 側線下限", 919, 87, "4.2.4，實物 80m"),
        ("T-TRAK 小彎角 外", 315, 160, "Kato 20-110"),
        ("T-TRAK 小彎角 內", 282, 160, "Kato 20-120"),
    ]
    for name, r, scale, ref in rows:
        print(f"  {name:<18}{r:7.0f}mm  × 1:{scale:<5g} = 實物 {r * scale / 1000:6.1f}m   （{ref}）")


def freemo_grade():
    section("Free-mo：端板高度一級 3/4 吋，坡度上限 2%")
    step = 0.75 * IN
    for g in (1.0, 1.5, 2.0):
        L = step / (g / 100)
        print(f"  坡度 {g:.1f}%：爬一級 {step:.2f}mm 要 {L:6.0f}mm（{L / IN:5.1f} 吋）")
    levels = round((62 - 50) / 0.75)
    L = levels * step / 0.02
    print(f"  從 50 吋爬到 62 吋共 {levels} 級；全用 2% 坡度要 {L / 1000:.1f}m 長的模組")


def assemble(modules, start=(0.0, 0.0, 0.0)):
    """modules：[('S', 長度) 或 ('L', 半徑, 角度)]，回傳 (路徑點, 終點 x, y, 方向)。"""
    x, y, h = start
    pts = [(x, y)]
    for m in modules:
        if m[0] == "S":
            x += m[1] * math.cos(h)
            y += m[1] * math.sin(h)
        else:  # 左轉圓弧
            r, a = m[1], math.radians(m[2])
            cx, cy = x - r * math.sin(h), y + r * math.cos(h)
            h += a
            x, y = cx + r * math.sin(h), cy - r * math.cos(h)
        pts.append((x, y))
    return pts, x, y, h


def length(modules):
    return sum(m[1] if m[0] == "S" else m[1] * math.radians(m[2]) for m in modules)


def ttrak_loop(long_singles, short_singles):
    """T-TRAK 環形：四個小彎角，長邊 long_singles 個單模組，短邊 short_singles 個。"""
    pitch = 310  # 單模組的軌道長度
    side_l = [("S", pitch)] * long_singles
    side_s = [("S", pitch)] * short_singles
    res = {}
    for line, r in (("外圈", 315), ("內圈", 282)):
        corner = [("L", r, 90)]
        mods = side_l + corner + side_s + corner + side_l + corner + side_s + corner
        pts, x, y, h = assemble(mods)
        err = math.hypot(x, y)
        res[line] = (length(mods), err, (math.degrees(h) % 360))
    corner_box = 365
    w = long_singles * 308 + 2 * corner_box
    d = short_singles * 308 + 2 * corner_box
    return res, w, d


def ttrak():
    section("T-TRAK：四個小彎角 + 直線模組接成一圈")
    for ls, ss in ((0, 0), (2, 0), (4, 1), (6, 2)):
        res, w, d = ttrak_loop(ls, ss)
        o, i = res["外圈"], res["內圈"]
        print(f"  長邊 {ls} 個、短邊 {ss} 個單模組：佔地約 {w}×{d}mm；"
              f"外圈 {o[0]:6.0f}mm、內圈 {i[0]:6.0f}mm（差 {o[0] - i[0]:.0f}mm）；"
              f"回到起點的誤差 {max(o[1], i[1]):.1e}mm")
    section("故意少接一個直線模組")
    mods = ([("S", 310)] * 2 + [("L", 315, 90)] + [("L", 315, 90)]
            + [("S", 310)] * 1 + [("L", 315, 90)] + [("L", 315, 90)])
    _, x, y, h = assemble(mods)
    print(f"  長邊一邊 2 個、一邊 1 個：終點離起點 {math.hypot(x, y):.0f}mm，方向 {math.degrees(h) % 360:.0f}°，接不起來")


if __name__ == "__main__":
    heights()
    radii()
    freemo_grade()
    ttrak()
