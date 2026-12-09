#!/usr/bin/env python3
"""模擬：道岔三種接線方式，在三種情況下會不會短路、有沒有斷電段。

以左開道岔為例（往前看，分歧線往左）：
  外軌 SR：右邊外軌，直線路線的右軌，接「甲」極
  外軌 SL：左邊外軌，分歧路線的左軌，接「乙」極
  尖軌 PR：靠著 SR；扳到分歧時貼住 SR，右輪沿 PR → 導軌 CR → 岔心 → 分歧出口右軌
  尖軌 PL：靠著 SL；扳到直線時貼住 SL，左輪沿 PL → 導軌 CL → 岔心 → 直線出口左軌
  岔心 F：直線路線時要是乙極，分歧路線時要是甲極（同一塊金屬，兩條路線要的極性相反）
  出口軌 XS（直線出口左軌，乙極）、XD（分歧出口右軌，甲極）：接到其他軌道，極性固定

導體之間的連接用 union-find 合併；每一組導體的極性來自它連到的電源。
「短路」＝某個輪對或接觸把甲、乙兩極接在一起；「斷電」＝車輪踩的導體沒有極性。
只用標準庫。
"""

ROUTES = ("直線", "分歧")


class Net:
    def __init__(self):
        self.p = {}

    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def join(self, a, b):
        self.p[self.find(a)] = self.find(b)


def build(design: str, route: str, gaps: bool, sync: bool = True):
    """回傳 (net, 電源表)。電源表：導體 → 極性。"""
    n = Net()
    src = {"SR": "甲", "SL": "乙", "XS": "乙", "XD": "甲"}
    for c in ("SR", "SL", "PR", "PL", "CR", "CL", "F", "XS", "XD"):
        n.find(c)
    # 閉合的尖軌貼住旁邊的外軌（金屬接觸）
    if route == "直線":
        n.join("PL", "SL")
    else:
        n.join("PR", "SR")

    if design == "A":  # 尖軌、導軌、岔心全部接在一起，靠尖軌接觸取電（通電岔心、不切換）
        for c in ("PR", "PL", "CR", "CL"):
            n.join(c, "F")
    elif design == "B":  # 尖軌各自和旁邊外軌接通；岔心獨立，用開關切換極性
        n.join("PR", "SR"), n.join("PL", "SL")
        n.join("CR", "PR"), n.join("CL", "PL")
        right = "乙" if route == "直線" else "甲"
        src["F"] = right if sync else ("甲" if right == "乙" else "乙")  # sync=False：開關沒跟著扳
    elif design == "C":  # 尖軌各自和旁邊外軌接通；岔心是絕緣材料，不帶電
        n.join("PR", "SR"), n.join("PL", "SL")
        n.join("CR", "PR"), n.join("CL", "PL")
        src["F_dead"] = None
    if not gaps and design in ("A", "B"):  # 金屬岔心直接接到兩條出口軌
        n.join("F", "XS"), n.join("F", "XD")
    return n, src


def polarity(n, src, c):
    pols = {v for k, v in src.items() if v and n.find(k) == n.find(c)}
    return pols


def any_short(n, src):
    """電源本身是否已經被接在一起（不必有車就短路）。"""
    groups = {}
    for k, v in src.items():
        if v:
            groups.setdefault(n.find(k), set()).add(v)
    return any(len(s) > 1 for s in groups.values())


def check(design, route, gaps, sync=True):
    n, src = build(design, route, gaps, sync)
    if any_short(n, src):
        return "短路（不必有車）", ""
    # 1. 車輪沿選定路線通過岔心
    need = "乙" if route == "直線" else "甲"
    fp = polarity(n, src, "F")
    if design == "C":
        through = "岔心斷電一小段"
    elif fp == {need}:
        through = "正常"
    elif not fp:
        through = "岔心斷電"
    else:
        through = "車輪碰岔心短路"  # 例如導軌 CL（乙）經車輪接到極性相反的岔心
    # 2. 車輪背面擦到「開著的」尖軌：該尖軌和旁邊外軌被接在一起
    open_pt, stock = ("PR", "SR") if route == "直線" else ("PL", "SL")
    a, b = polarity(n, src, open_pt), polarity(n, src, stock)
    back = "短路" if a and b and a != b else "沒事"
    return through, back


DESIGNS = {
    "A": "全部接在一起（尖軌靠接觸取電）",
    "B": "尖軌接外軌＋岔心用開關切換",
    "C": "尖軌接外軌＋絕緣岔心",
}

if __name__ == "__main__":
    print(f"{'接法':<24}{'岔心兩端':<8}{'路線':<6}{'車輪通過岔心':<16}{'輪背擦到開著的尖軌'}")
    for d, name in DESIGNS.items():
        for gaps in (True, False):
            if d == "C" and not gaps:
                continue
            for r in ROUTES:
                through, back = check(d, r, gaps)
                print(f"{d} {name:<22}{'有斷口' if gaps else '沒斷口':<8}{r:<6}{through:<16}{back}")
    for r in ROUTES:
        through, back = check("B", r, True, sync=False)
        print(f"B 岔心開關沒跟著扳{'':<14}{'有斷口':<8}{r:<6}{through:<16}{back}")
