#!/usr/bin/env python3
"""模擬：輪對通過道岔岔心時，輪對尺寸和軌道尺寸是否配得起來。

依 NMRA S-1（2021-04-20）第 2 節的輪軌關係，檢查四件事：
  1. 岔心保護：輪對檢查距 K ≤ 道岔檢查距 C（護軌拉住另一個車輪，輪緣才不會撞上岔心尖端）
  2. 不會卡住：輪緣內側距 B > 護軌到翼軌的間距 S（span）
  3. 過岔心有支撐：岔心輪緣槽寬 F < 車輪寬 N 的一半
  4. 不會掉進軌道：K + N > 軌距 G（NEM 310 備註 3 的條件）

尺寸範圍（mm）：
  輪對：NMRA S-4.2（2026-06-26，英制為準，這裡換成 mm）、NEM 310（2009）
  軌道：NMRA S-3.2（2026-06-28，英制為準）、NEM 110（2009）
車輪寬 N 一律取標準的最小值（對條件 3、4 最不利）。

做兩種模擬：
  - 最壞情況：取對該條件最不利的極端值，看有沒有可能失敗
  - 隨機抽樣：在範圍內均勻抽 20 萬組，算失敗比例。真實產品的尺寸不是均勻分布，
    這個比例只表示「兩份範圍互相衝突的部分有多大」，不是實際出軌機率。
只用標準庫。
"""

import random

IN = 25.4  # 英制換算


def inch(lo, hi):
    return (round(lo * IN, 3), round(hi * IN, 3))


WHEEL = {
    "N": {
        "NMRA": {"K": inch(0.317, 0.323), "B": inch(0.297, 0.303), "Nmin": 0.070 * IN},
        "NEM": {"K": (7.9, 8.1), "B": (7.4, 7.6), "Nmin": 2.0},
    },
    "HO": {
        "NMRA": {"K": inch(0.596, 0.605), "B": inch(0.566, 0.575), "Nmin": 0.108 * IN},
        "NEM": {"K": (15.1, 15.3), "B": (14.4, 14.6), "Nmin": 2.7},
    },
}

TRACK = {
    "N": {
        "NMRA": {"G": inch(0.353, 0.359), "C": inch(0.323, 0.326), "S": inch(0.293, 0.296), "F": inch(0.027, 0.030)},
        "NEM": {"G": (9.0, 9.2), "C": (8.1, 8.2), "S": (7.2, 7.3), "F": (0.8, 0.9)},
    },
    "HO": {
        "NMRA": {"G": inch(0.649, 0.661), "C": inch(0.605, 0.614), "S": inch(0.555, 0.559), "F": inch(0.035, 0.050)},
        "NEM": {"G": (16.5, 16.8), "C": (15.3, 15.5), "S": (14.0, 14.2), "F": (1.1, 1.3)},
    },
}

CHECKS = [
    ("岔心保護 K ≤ C", lambda w, t: w["K"] <= t["C"]),
    ("不會卡住 B > S", lambda w, t: w["B"] > t["S"]),
    ("岔心有支撐 F < N/2", lambda w, t: t["F"] < w["N"] / 2),
    ("不會掉落 K+N > G", lambda w, t: w["K"] + w["N"] > t["G"]),
]


def worst_case(wr, tr):
    """每個條件各自取最不利的組合。"""
    out = []
    n = wr["Nmin"]
    cases = [
        ({"K": wr["K"][1]}, {"C": tr["C"][0]}),
        ({"B": wr["B"][0]}, {"S": tr["S"][1]}),
        ({"N": n}, {"F": tr["F"][1]}),
        ({"K": wr["K"][0], "N": n}, {"G": tr["G"][1]}),
    ]
    for (name, fn), (w, t) in zip(CHECKS, cases):
        ok = fn(w, t)
        detail = ", ".join(f"{k}={v:.2f}" for k, v in {**w, **t}.items())
        out.append((name, ok, detail))
    return out


def monte_carlo(wr, tr, n=200_000, seed=1):
    rng = random.Random(seed)
    fails = [0] * len(CHECKS)
    any_fail = 0
    for _ in range(n):
        w = {"K": rng.uniform(*wr["K"]), "B": rng.uniform(*wr["B"]), "N": wr["Nmin"]}
        t = {k: rng.uniform(*v) for k, v in tr.items()}
        bad = False
        for i, (_, fn) in enumerate(CHECKS):
            if not fn(w, t):
                fails[i] += 1
                bad = True
        any_fail += bad
    return [f / n * 100 for f in fails], any_fail / n * 100


if __name__ == "__main__":
    for scale in ("N", "HO"):
        for ws in ("NMRA", "NEM"):
            for ts in ("NMRA", "NEM"):
                wr, tr = WHEEL[scale][ws], TRACK[scale][ts]
                print(f"== {scale}：{ws} 輪對 × {ts} 軌道")
                pct, total = monte_carlo(wr, tr)
                for (name, ok, detail), p in zip(worst_case(wr, tr), pct):
                    mark = "可能失敗" if not ok else "不會失敗"
                    print(f"   {name:<18} 最壞情況 {mark}（{detail}）  抽樣失敗 {p:5.1f}%")
                print(f"   任一條件失敗的抽樣比例：{total:.1f}%")
                print()
