#!/usr/bin/env python3
"""鐵道模型第 7 課：美規 NMRA、Kadee 磁力解聯、Lionel 三軌指令控制。

1. NMRA S-2 聯結器高度表：把公差和高度換回實物尺寸，看公差是不是 1.5 吋 ÷ 比例。
2. NMRA S-9 5.2：直流「右手邊的鋼軌為正就前進」，模擬兩台方向相反的機車放在同一條軌道上；
   再和 DCC 比較（S-9.2：指令裡的方向位元 D=1 是往機車自己的車頭方向走）。
3. Kadee 延遲解聯：車在磁鐵上方時聯結器張開，張開的狀態一直保持到離開磁鐵。
4. Lionel Legacy：軌道固定 18V 交流，速度與方向由指令決定；CAB-1 只能控制 1–9 號列車（TR）。
5. NMRA S-9 表 4.2：依軌距決定車上零件要能承受的峰值電壓。

數字來源（2026-12-08 讀取）：NMRA S-2（2010-07）、S-9（2025-01-24）、RP-9（2025-01-24）、
Kadee〈How Delayed Magnetic Uncoupling Works〉（Internet Archive 2026-05-10 存檔）、
NMRA S-9.2（2004-07）、Lionel LEGACY Control System 手冊 v1.5（2013）。只用標準庫，Python 3.8 以上。
"""

IN = 25.4
ZH = {"E": "東", "W": "西"}


def section(t):
    print(f"\n== {t}")


# ---------- 1. S-2 聯結器高度 ----------
S2 = [  # 名稱, 比例分母, 高度（吋）, 公差（吋）
    ("O", 48, 0.688, 0.031), ("S", 64, 0.531, 0.023), ("OO", 76.2, 0.453, 0.020),
    ("HO", 87.1, 0.391, 0.017), ("TT", 120, 0.281, 0.013), ("N", 160, 0.216, 0.010),
    ("Z", 220, 0.154, 0.007),
]


def coupler_heights():
    section("NMRA S-2 聯結器高度（軌頂到聯結器節中心），換回實物尺寸")
    print("  規格    比例      高度 mm        公差 mm   高度×比例    公差×比例")
    for name, s, h, tol in S2:
        print(f"  {name:<5} 1:{s:<6g} {h * IN:6.2f}  ±{tol * IN:5.2f}     {h * s:6.1f} 吋   {tol * s:5.2f} 吋")
    print("  表下註：公差依 AAR 的 1.5 吋標準公差換算。")


def coupler_ok(name, measured_mm):
    _, _, h, tol = next(r for r in S2 if r[0] == name)
    lo, hi = (h - tol) * IN, (h + tol) * IN
    return lo <= measured_mm <= hi, lo, hi


def coupler_check():
    section("用 S-2 檢查 HO 聯結器高度（量測值是示範數字）")
    for mm in (9.9, 10.3, 10.5, 9.4):
        ok, lo, hi = coupler_ok("HO", mm)
        print(f"  量到 {mm:4.1f}mm：範圍 {lo:.2f}–{hi:.2f}mm → {'合格' if ok else '超出，要墊片或換聯結器'}")


# ---------- 2. 直流方向 ----------
def dc_motion(facing, south_rail_volt):
    """軌道東西向；facing 是車頭朝 'E' 或 'W'。回傳車子往哪個方向走。
    S-9 5.2：站在兩軌之間、背對車頭時右手邊那根軌（即車頭朝向的右側）為正，車子前進。"""
    right_rail = "S" if facing == "E" else "N"
    right_positive = (south_rail_volt > 0) == (right_rail == "S")
    if right_positive:
        return facing
    return "W" if facing == "E" else "E"


def dcc_motion(facing, cmd_forward):
    return facing if cmd_forward else ("W" if facing == "E" else "E")


def direction_demo():
    section("直流：同一條軌道上，車頭方向相反的兩台機車（S-9 5.2）")
    for v in (+12, -12):
        a, b = dc_motion("E", v), dc_motion("W", v)
        print(f"  南軌 {v:+d}V：A（車頭朝東）往{ZH[a]}，B（車頭朝西）往{ZH[b]}")
    print("  → 直流下兩台車一定往同一個方向走，和車頭朝哪邊無關")
    section("DCC：同樣兩台車都收到 D=1（前進）的指令（S-9.2）")
    a, b = dcc_motion("E", True), dcc_motion("W", True)
    print(f"  A 往{ZH[a]}，B 往{ZH[b]} → 方向以每台車自己的車頭為準")


# ---------- 3. Kadee 延遲解聯 ----------
def kadee(events):
    """events：(說明, 車距變化, 是否在磁鐵上方)。狀態：coupled / delayed / apart。"""
    section("Kadee 延遲解聯：停在磁鐵上方、放鬆、拉開")
    state = "聯結"
    for desc, slack, over in events:
        if state == "聯結" and over and slack:
            state = "延遲位置（聯結器張開）"
        elif state.startswith("延遲") and not over:
            state = "分開" if slack == "apart" else "聯結"
        elif state.startswith("延遲") and slack == "apart":
            state = "延遲位置，車已分開"
        elif state == "延遲位置，車已分開" and not over:
            state = "分開"
        print(f"  {desc}（{'在' if over else '不在'}磁鐵上方）→ {state}")


# ---------- 4. Lionel Legacy ----------
def legacy():
    section("Lionel Legacy：軌道固定 18V 交流，列車編號 TR 1–99")
    track_v = 18
    trains = {1: "1 號列車", 7: "7 號列車", 23: "23 號列車"}
    for cab, reach in (("CAB-2", range(1, 100)), ("CAB-1", range(1, 10))):
        for tid, name in trains.items():
            ok = tid in reach
            print(f"  {cab} 控制 {name}（TR）：{'可以' if ok else '不行，10–99 號列車要用 CAB-2'}")
    print(f"  不管開幾台、開多快，軌道電壓都是 {track_v}V 交流")


# ---------- 5. S-9 峰值電壓 ----------
def peak_voltage(gauge_mm):
    if gauge_mm >= 16:
        return 27
    if gauge_mm >= 9:
        return 24
    return 12


def s9():
    section("NMRA S-9 表 4.2：車上馬達、燈要能承受的峰值電壓（依軌距）")
    for name, g in (("Z", 6.5), ("N", 9), ("HOn3", 10.5), ("TT", 12), ("HO", 16.5), ("O", 32)):
        print(f"  {name:<5}軌距 {g:5.1f}mm → {peak_voltage(g)}V")
    print("  交流設備（S-9 4.3）：最高 27V 交流")
    print("  RP-9 2.1：直流電源額定電流下輸出 7–18V，交流電源 18–27V")


if __name__ == "__main__":
    coupler_heights()
    coupler_check()
    direction_demo()
    kadee([
        ("推到磁鐵上方，聯結器還拉緊", False, True),
        ("放鬆（機車後退一點）", True, True),
        ("機車往前拉走", "apart", True),
        ("把留下的車推離磁鐵", "apart", False),
    ])
    legacy()
    s9()
