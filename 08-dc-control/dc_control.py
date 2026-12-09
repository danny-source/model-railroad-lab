#!/usr/bin/env python3
"""鐵道模型第 8 課：類比直流、PWM 與區間控制。

1. 平滑直流 vs PWM 的低速行為：用一個簡化的直流馬達模型（含靜摩擦）比較同樣平均電壓下的轉速。
   馬達參數全是假設值，只用來說明現象，不代表任何真實馬達。
2. 鋼軌電壓降：用 NMRA TN-9 表 2.2 的鎳銀軌電阻，算只有一個饋電點時遠端剩多少電壓，
   以及照 TN-9「每條饋電線不超過 3 英尺鋼軌」時的差別。
3. 區間控制（共用軌配線）：兩台控制器 A、B，各區間用開關選 A 或 B；
   車輪跨過絕緣接縫時，如果兩邊電壓不同，電流會從一台控制器流進另一台。
4. DC 佔用偵測：二極體壓降 0.7V（TN-9 2.5.1），同樣的控制器設定車會變慢。

數字來源（2026-12-08 讀取）：NMRA TN-9 Wiring for DC & DCC（Aug 19, 2024）、S-9（Jan 24, 2025）、
MOROP NEM 630（1982）。只用標準庫，Python 3.8 以上。
"""

FT = 0.3048


def section(t):
    print(f"\n== {t}")


# ---------- 1. 馬達模型 ----------
# 假設值：電樞電阻 R、反電動勢常數 k、靜摩擦電流 Is、動摩擦為靜摩擦的 60%、轉動慣量 J
R, K, IS, KIN, J = 10.0, 0.010, 0.15, 0.6, 2e-6
T_STATIC = K * IS
T_KIN = KIN * T_STATIC


def run_motor(volt_at, t_end=2.0, dt=1e-5):
    """volt_at(t) 回傳端電壓；忽略電感。回傳最後 1 秒的平均轉速（rad/s）與停住的時間比例。"""
    w, t, acc, n, stopped = 0.0, 0.0, 0.0, 0, 0
    while t < t_end:
        v = volt_at(t)
        i = (v - K * w) / R
        torque = K * i
        if w == 0.0:
            if abs(torque) <= T_STATIC:
                net = 0.0
            else:
                net = torque - T_KIN * (1 if torque > 0 else -1)
        else:
            net = torque - T_KIN * (1 if w > 0 else -1)
        w_new = w + net / J * dt
        if w != 0.0 and (w > 0) != (w_new > 0):  # 摩擦讓它停下，不反轉
            w_new = 0.0
        w = w_new
        if t >= t_end - 1.0:
            acc += w
            n += 1
            stopped += (w == 0.0)
        t += dt
    return acc / n, stopped / n


def pwm(vpk, duty, freq):
    period = 1.0 / freq
    return lambda t: vpk if (t % period) < duty * period else 0.0


def motor_demo():
    section("平滑直流 vs PWM：同樣的平均電壓（馬達參數是假設值）")
    print(f"  假設：R={R}Ω、k={K} V·s/rad、靜摩擦要 {IS}A 才轉得動 → 平滑直流起動電壓 {IS * R:.1f}V")
    print("  平均電壓  平滑直流 rad/s（停住比例）   PWM 12V 100Hz rad/s（停住比例）")
    for vavg in (0.8, 1.2, 1.6, 3.0, 6.0):
        a, sa = run_motor(lambda t, v=vavg: v)
        b, sb = run_motor(pwm(12.0, vavg / 12.0, 100))
        print(f"  {vavg:5.1f}V     {a:7.1f}（{sa:4.0%}）                 {b:7.1f}（{sb:4.0%}）")
    print("  PWM 每個脈衝都是 12V，足以克服靜摩擦，所以平均電壓低於起動電壓時也轉得動（一頓一頓地轉）")


# ---------- 2. 鋼軌電壓降 ----------
RAIL = {"Code 100": (17.4, 30.6), "Code 83": (39.3, 83.1), "Code 55": (76.3, 150.3)}  # Ω/1000ft


def rail_drop():
    section("鋼軌電壓降：饋電點到機車的距離（兩根鋼軌來回都算），電流 1A")
    i = 1.0
    for code, (lo, hi) in RAIL.items():
        for dist_ft in (3, 10, 20):
            r_lo = 2 * dist_ft * lo / 1000
            r_hi = 2 * dist_ft * hi / 1000
            print(f"  {code:<9}{dist_ft:3d} 英尺（{dist_ft * FT:4.1f}m）：{r_lo * i:4.2f}–{r_hi * i:4.2f}V")
    print("  TN-9：Code 100 以下的鋼軌，一條饋電線不要負責超過 3 英尺（約 1m）；不要靠沒焊的軌道接頭導電")
    print("  接頭本身的接觸電阻沒算進去，實際只會更大")


# ---------- 3. 區間控制 ----------
def gap_crossing(va, vb, r_src=1.0):
    """車輪跨過 A、B 兩區間的接縫：共用軌相同，另一根軌分別接 A、B 的輸出。
    va、vb 是 None 表示那個區間的開關在「關」，沒有接任何控制器（開路）。
    兩台控制器的輸出經車輪接在一起，電流 = 電壓差 ÷（兩台控制器內阻）。"""
    if va is None or vb is None:
        return 0.0
    return abs(va - vb) / (2 * r_src)


def block_demo():
    section("區間控制：車輪跨過接縫時，兩台控制器之間的電流（控制器內阻假設 1Ω）")
    cases = [("A、B 同方向同速 +8V / +8V", 8, 8),
             ("A、B 同方向不同速 +8V / +5V", 8, 5),
             ("B 旋鈕轉到 0 但仍接著 +8V / 0V", 8, 0),
             ("A 前進、B 倒車 +8V / −8V", 8, -8),
             ("B 區間開關切到「關」 +8V / 開路", 8, None)]
    for name, a, b in cases:
        i = gap_crossing(a, b)
        print(f"  {name}：{i:4.1f}A")
    print("  電流只受兩台控制器的內阻限制；電壓差越大，越接近把兩台控制器的輸出短路")
    print("  開關切到「關」的區間沒有接控制器，跨縫時不會有電流在兩台之間流動，")
    print("  但這時車輪會把 A 的電送進那個區間，跨在縫上的車頭和車尾都由 A 供電")

    section("區間開關表：每個區間選 A、B 或關")
    blocks = {"1 主線東": "A", "2 主線西": "A", "3 車站": "B", "4 側線": "關"}
    cabs = {"A": +8, "B": -5, "關": None}
    for b, sel in blocks.items():
        v = cabs[sel]
        print(f"  區間 {b}：接 {sel} → {'不通電' if v is None else f'軌道 {v:+d}V'}")
    for x, y in (("1 主線東", "2 主線西"), ("2 主線西", "3 車站"), ("3 車站", "4 側線")):
        va, vb = cabs[blocks[x]], cabs[blocks[y]]
        if blocks[x] == blocks[y]:
            r = "同一台控制器，沒有電壓差"
        elif vb is None or va is None:
            r = "一邊不通電，沒有電流在兩台之間流動"
        else:
            r = f"電壓差 {abs(va - vb)}V，跨縫電流 {gap_crossing(va, vb):.1f}A"
        print(f"  車從「{x}」開進「{y}」：{r}")


# ---------- 4. 佔用偵測 ----------
def detect_demo():
    section("DC 佔用偵測：二極體壓降 0.7V（TN-9 2.5.1、2.5.3）")
    for v in (3.0, 6.0, 12.0):
        print(f"  控制器 {v:4.1f}V → 軌道 {v - 0.7:4.1f}V（少 {0.7 / v:4.0%}），車比沒裝偵測時慢")


if __name__ == "__main__":
    motor_demo()
    rail_drop()
    block_demo()
    detect_demo()
