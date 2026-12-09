#!/usr/bin/env python3
"""鐵道模型第 6 課：歐規 NEM 的供電系統、交流三軌與換向脈衝。

1. 照 NEM 620 的規則重建「供電系統相容表」（Abb. 2），和標準原圖對照。
2. 雙軌（NEM 621，系統 1-2）和中間導軌（NEM 645，系統 0-4）各接一個折返線，
   用 union-find 把接在一起的鋼軌併成同一導體，檢查會不會短路。
3. NEM 630：直流標稱電壓，以及電表讀到的有效值怎麼換成平均值。
4. NEM 640：交流 16V、24V 換向脈衝 0.1–3 秒，模擬兩台機車各自記住方向。

標準原文：MOROP NEM 620（1983）、621（1981）、630（1982）、640（1988）、645（1990），
德文版 PDF，2026-12-08 從 morop.org 下載。只用標準庫，Python 3.8 以上。
"""


def section(t):
    print(f"\n== {t}")


# --- 1. NEM 620 相容表 ------------------------------------------------------
# 導體編號（NEM 620 Abb. 1）：0 兩根走行軌接在一起；1、2 互相絕緣的走行軌；
# 3 架空線；4 中間導軌；5 側面導軌。
SYSTEMS = ["0-3", "0-4", "0-5", "3-4", "3-5", "4-5", "1-2", "1-3", "1-4", "1-5", "2-3", "2-4", "2-5"]


def conductors(s):
    return set(int(x) for x in s.split("-"))


def compat(a, b):
    """'/' 不相容；數字 = 共用導體；'' = 完全分開。"""
    ca, cb = conductors(a), conductors(b)
    rails_joined = 0 in ca or 0 in cb
    rails_split = bool((ca | cb) & {1, 2})
    if rails_joined and rails_split:
        return "/"           # 一個要兩軌相連，另一個要兩軌絕緣
    common = ca & cb
    return str(min(common)) if common else ""


def nem620():
    section("NEM 620 供電系統相容表（本站依規則重建）")
    print("        " + " ".join(f"{s:>4}" for s in SYSTEMS))
    for i, a in enumerate(SYSTEMS):
        cells = [f"{compat(a, b):>4}" if j < i else "    " for j, b in enumerate(SYSTEMS)]
        print(f"  {a:>4}  " + " ".join(cells))
    print("  '/' 不能同時用；數字是兩個系統共用的導體；空白是完全分開。")
    print(f"  例：Märklin 交流 0-4 對兩軌直流 1-2 → '{compat('1-2', '0-4')}'；"
          f"0-4 對架空線 0-3 → '{compat('0-3', '0-4')}'（共用走行軌）")


# --- 2. 折返線 ------------------------------------------------------------
class UF:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def wire(segments, joints, system):
    """segments：軌道段名稱；joints：(段A, 端A, 段B, 端B)，端是 'start' 或 'end'。
    行進方向的左軌叫 L、右軌叫 R。start 接 end 時 L 接 L；end 接 end 或 start 接 start
    （兩段面對面）時 L 接 R。中間導軌 C 永遠接 C。
    system '1-2'：L、R 是兩個導體；'0-4'：L、R 在每一段裡本來就接在一起（導體 0）。"""
    uf = UF()
    for s in segments:
        if system == "0-4":
            uf.union((s, "L"), (s, "R"))
    for a, ea, b, eb in joints:
        facing = ea == eb
        uf.union((a, "L"), (b, "R" if facing else "L"))
        uf.union((a, "R"), (b, "L" if facing else "R"))
        if system == "0-4":
            uf.union((a, "C"), (b, "C"))
    return uf


def check(name, segments, joints):
    for system in ("1-2", "0-4"):
        uf = wire(segments, joints, system)
        if system == "1-2":
            plus, minus = ("feed", "L"), ("feed", "R")      # 電源正接左軌、負接右軌
        else:
            plus, minus = ("feed", "C"), ("feed", "L")      # 正接中間導軌、負接走行軌
        short = uf.find(plus) == uf.find(minus)
        label = "雙軌直流 1-2" if system == "1-2" else "中間導軌 0-4"
        print(f"  {name:<10}{label:<12} {'短路' if short else '正常'}")


def loops():
    section("環形線和折返線：兩軌系統與中間導軌系統")
    # 環形線：feed → a → b → 回到 feed 起點，方向一致
    oval = (["feed", "a", "b"],
            [("feed", "end", "a", "start"), ("a", "end", "b", "start"), ("b", "end", "feed", "start")])
    # 折返線：feed 的終點分出兩條，loop 繞一圈回來，以 end 對 end 接回 feed
    rev = (["feed", "out", "loop"],
           [("feed", "end", "out", "start"), ("out", "end", "loop", "start"), ("loop", "end", "feed", "end")])
    check("環形線", *oval)
    check("折返線", *rev)


# --- 3. NEM 630 直流電壓 -------------------------------------------------
def nem630():
    section("NEM 630 直流：標稱電壓與量測換算")
    print("  軌距 6.5mm（Z）：8V；6.5 < 軌距 < 32mm（N、TT、H0）：12V；32mm 以上：16V")
    print("  標稱電壓指平均值 Um；多數電表顯示有效值 Ueff，Um = k × Ueff")
    for name, k in (("純直流", 1.0), ("全波整流", 0.90), ("半波整流", 0.64)):
        print(f"    {name:<6} k = {k:.2f}：平均 12V 時電表約顯示 {12 / k:5.1f}V")


# --- 4. NEM 640 換向脈衝 -------------------------------------------------
PULSE_V = 24.0        # NEM 640：換向脈衝標稱 24V
DETECT_V = 20.0       # 本站假設：機車內換向器在 20V 以上判定為脈衝


def reverser(trace, dt):
    """trace：每 dt 秒一個電壓有效值。回傳每段時間的方向與換向事件。
    超過 DETECT_V 且持續 0.1–3 秒的脈衝，結束時切換方向（NEM 640 第 3 節的時間範圍）。"""
    direction, t_high, events = "前進", 0.0, []
    for i, v in enumerate(trace):
        if v >= DETECT_V:
            t_high += dt
        else:
            if t_high > 0:
                ok = 0.1 <= t_high <= 3.0
                if ok:
                    direction = "後退" if direction == "前進" else "前進"
                events.append((round(i * dt, 2), round(t_high, 2), ok, direction))
            t_high = 0.0
    return events


def nem640():
    section("NEM 640 交流：16V 行駛、24V 脈衝換向（換向門檻 20V 是本站假設）")
    dt = 0.05
    def run(sec, v):
        return [v] * round(sec / dt)
    trace = run(2, 12) + run(0.5, 0) + run(0.3, PULSE_V) + run(1, 0) + run(2, 14) \
        + run(0.04, PULSE_V) + run(1, 10) + run(0.5, 0) + run(0.6, PULSE_V) + run(1, 8)
    for t, width, ok, d in reverser(trace, dt):
        print(f"  t={t:5.2f}s 脈衝 {width:.2f}s：{'換向 → ' + d if ok else '太短，不換向（' + d + '）'}")
    section("同一個電源上的兩台機車（NEM 645 第 5 節）")
    a, b = "前進", "後退"     # 兩台車上一次停下時的方向不同
    print(f"  A 車記住 {a}、B 車記住 {b}；送出一個脈衝後：A {('後退' if a == '前進' else '前進')}、"
          f"B {('後退' if b == '前進' else '前進')}")
    print("  兩台車吃同一個電源，仍可能往相反方向開；停車時看不出下一次會往哪走。")


if __name__ == "__main__":
    nem620()
    loops()
    nem630()
    nem640()
