#!/usr/bin/env python3
"""鐵道模型的規格名稱：照 NEM 010 的規則推出名稱和軌距，再和 NMRA、英國 4mm 的做法比較。

數值來源：
- MOROP NEM 010（Edition 2011）表 1、第 3.4 節（mm per foot）
- NMRA S-3.2（2026-06-28）各比例的軌距（Metric 欄 G 的 Min）
- 英國 4mm scale：OO 16.5mm（Double O Gauge Association）、EM 18.2mm（EM Gauge Society）、
  P4 18.83mm（Scalefour Society）
只用標準庫，Python 3.8 以上。
"""

FOOT_MM = 304.8

# NEM 010 表 1：每個規格名稱的比例，和它在「標準軌」那一列用的模型軌距
SCALES = [  # 名稱, 比例分母
    ("Z", 220), ("N", 160), ("TT", 120), ("H0", 87), ("S", 64), ("0", 45),
    ("I", 32), ("II", 22.5), ("III", 16), ("V", 11), ("VII", 8), ("X", 5.5),
]
GAUGES = [4.5, 6.5, 9, 12, 16.5, 22.5, 32, 45, 64, 89, 127, 184, 260]  # 表 1 最下面一列

# 實物軌距分組：字尾、範圍（mm），往下一組，模型軌距就往左移一格
GROUPS = [
    ("", 1250, 1700),
    ("m", 850, 1250),
    ("e", 650, 850),
    ("i", 400, 650),
    ("p", 300, 400),
]


def nem_name(scale_name: str, proto_gauge: float):
    """回傳 (規格名稱, 模型軌距)；表 1 沒有這格時回傳 None。"""
    col = [s for s, _ in SCALES].index(scale_name) + 1  # Z 在 6.5mm 那一欄
    for shift, (suffix, lo, hi) in enumerate(GROUPS):
        if lo <= proto_gauge < hi or (shift == 0 and proto_gauge >= lo):
            idx = col - shift
            if idx < 0:
                return None
            return scale_name + suffix, GAUGES[idx]
    return None


def selftest() -> None:
    """用 NEM 010 內文的例子和表 1 讀出來的格子檢查程式。"""
    cases = {
        ("H0", 1435): ("H0", 16.5),   # 內文例子
        ("0", 1000): ("0m", 22.5),    # 內文例子：1:45 的米軌是 0m，22.5mm
        ("H0", 1000): ("H0m", 12),
        ("H0", 760): ("H0e", 9),
        ("Z", 1000): ("Zm", 4.5),
        ("N", 760): ("Ne", 4.5),
        ("TT", 600): ("TTi", 4.5),
        ("H0", 350): ("H0p", 4.5),
        ("II", 1000): ("IIm", 45),
        ("Z", 760): None,             # 表 1 沒有 Ze
    }
    for (s, g), want in cases.items():
        got = nem_name(s, g)
        assert got == want, (s, g, got, want)
    print(f"自我檢查：{len(cases)} 個格子都和 NEM 010 表 1 一致")
    print()


def nem_table() -> None:
    print("== NEM 010 表 1：每一格的「應有軌距範圍」和實際用的模型軌距")
    print(f"{'名稱':<6}{'比例':>8}{'模型軌距':>10}{'應有範圍':>18}{'落差':>16}")
    for name, den in SCALES[:6]:  # Z 到 0，室內常見的部分
        for suffix, lo, hi in GROUPS:
            r = nem_name(name, lo)
            if r is None:
                continue
            nm, g = r
            top = 1435 if suffix == "" else hi  # 標準軌那一列用 1435 當代表
            low = 1435 if suffix == "" else lo
            a, b = low / den, top / den
            ea, eb = (g - b) / b * 100, (g - a) / a * 100
            rng = f"{a:.2f}–{b:.2f}" if a != b else f"{a:.2f}"
            err = f"{ea:+.0f}%~{eb:+.0f}%" if a != b else f"{ea:+.1f}%"
            print(f"{nm:<6}{'1:' + str(den):>8}{g:>8}mm{rng:>16}mm{err:>16}")
    print()


def per_foot() -> None:
    print("== 英美的「每呎幾 mm」換成比例（1 呎 = 304.8mm）")
    for mm in (2, 3, 3.5, 4, 7):
        print(f"{mm}mm scale → 1:{FOOT_MM / mm:.1f}")
    print(f"1/4 吋 scale（O，每呎 1/4 吋）→ 1:{12 / 0.25:.0f}")
    print()


def car_length(proto_mm: float = 20000) -> None:
    print(f"== 一輛 {proto_mm / 1000:.0f}m 長的實物車輛，在各比例下的長度")
    for name, den in [("T", 450), ("Z", 220), ("N", 160), ("日規 N", 150), ("TT", 120),
                      ("H0", 87), ("OO", 76.2), ("S", 64), ("O（NMRA）", 48), ("0（NEM）", 45),
                      ("I", 32), ("1:22.5（IIm）", 22.5)]:
        print(f"{name:<14}1:{den:<6}{proto_mm / den:>7.1f}mm")
    print()


def compare(title, rows) -> None:
    print(f"== {title}")
    print(f"{'名稱':<14}{'比例':>8}{'實物':>8}{'應有':>9}{'實際':>9}{'落差':>8}")
    for name, den, proto, model in rows:
        ideal = proto / den
        print(f"{name:<14}{'1:' + str(den):>8}{proto:>6.0f}mm{ideal:>7.2f}mm{model:>7.2f}mm{(model - ideal) / ideal * 100:>+7.1f}%")
    print()


if __name__ == "__main__":
    selftest()
    nem_table()
    per_foot()
    car_length()
    compare("英國 4mm scale（1:76.2）三種軌距，和 NMRA 的 OO", [
        ("OO（英國）", 76.2, 1435, 16.5),
        ("EM", 76.2, 1435, 18.2),
        ("P4", 76.2, 1435, 18.83),
        ("OO（NMRA）", 76.2, 1435, 19.1),
    ])
    compare("NMRA S-3.2 的窄軌（n 後面是實物軌距，吋）", [
        ("HOn3", 87.1, 914.4, 10.5),
        ("HOn2", 87.1, 609.6, 7.0),
        ("On3", 48, 914.4, 19.1),
        ("On30", 48, 762, 16.5),
        ("Sn3", 64, 914.4, 14.3),
        ("Nn3", 160, 914.4, 6.5),
    ])
