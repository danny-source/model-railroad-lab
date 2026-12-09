#!/usr/bin/env python3
"""鐵道模型第 5 課：KATO Unitrack 與 TOMIX Fine Track 的規格，和室內燈的電流與點亮條件。

1. 兩家軌道的基準長度、道床寬、複線間距，檢查官方數字之間的關係。
2. 曲線半徑系列：相鄰兩級的差是不是剛好等於複線間距，雙線同心圓的長度差。
3. 室內燈電流預算：依 TOMIX 說明書的電流值，算一台控制器帶得動幾列有室內燈的車。
4. 室內燈什麼時候亮：用一個通用的「整流橋＋LED＋電阻」模型，比較純直流和 PWM。
   這個模型的元件值是假設，不是 KATO 或 TOMIX 產品的電路。

數字來源（2026-12-08 讀取）：
  KATO「ユニトラックとは」、The Unitrack System 2024 系統圖（PDF）、
  KATO パワーパックハイパーDX 產品頁、TOMIX ファイントラック頁、
  トミックスレールの規格／レール製品名の見方（PDF）、TOMIX N-DU101-CL 產品頁、
  TOMIX 室内照明ユニット共通説明書（2026/03 更新版）。
只用標準庫，Python 3.8 以上。
"""

import math


def section(t):
    print(f"\n== {t}")


# --- 1. 軌道規格 ---------------------------------------------------------
KATO = {"name": "KATO Unitrack", "base": 248, "width": 25, "spacing": 33, "double_width": 58}
TOMIX = {"name": "TOMIX Fine Track", "base": 140, "width": 18.5, "spacing": 37, "island": 55}


def track_specs():
    section("軌道規格（官方數字）")
    for t in (KATO, TOMIX):
        print(f"  {t['name']:<17} 直線基準 {t['base']}mm、單線道床寬 {t['width']}mm、複線間距 {t['spacing']}mm")
    print(f"  KATO：單線寬 {KATO['width']} + 間距 {KATO['spacing']} = {KATO['width'] + KATO['spacing']}mm，"
          f"系統圖上的複線直軌寬 {KATO['double_width']}mm")
    print(f"  TOMIX：間距 {TOMIX['spacing']} = 2 × {TOMIX['width']}；島式月台間隔 3 × {TOMIX['width']} = {3 * TOMIX['width']}mm"
          f"（官網寫 {TOMIX['island']}mm）")
    print(f"  兩家複線間距差 {TOMIX['spacing'] - KATO['spacing']}mm")


# --- 2. 半徑系列 ---------------------------------------------------------
KATO_R = [117, 150, 183, 216, 249, 282, 315, 348, 381, 414, 448, 481]   # 系統圖的單線曲線
TOMIX_R = [103, 140, 177, 243, 280, 317, 354, 391, 541, 605]          # レール製品名の見方


def radius_series():
    section("曲線半徑：相鄰兩級差多少")
    for name, rs, sp in (("KATO", KATO_R, 33), ("TOMIX", TOMIX_R, 37)):
        diffs = [b - a for a, b in zip(rs, rs[1:])]
        print(f"  {name}：{rs}")
        print(f"    相鄰差 {diffs}")
        odd = [(a, b) for a, b in zip(rs, rs[1:]) if b - a != sp]
        print(f"    差不等於複線間距 {sp}mm 的：{odd if odd else '無'}")
    section("雙線同心圓：外圈比內圈長多少")
    for name, inner, sp in (("KATO R282/R315", 282, 33), ("TOMIX C280/C317", 280, 37)):
        outer = inner + sp
        d = 2 * math.pi * (outer - inner)
        print(f"  {name}：一整圈外圈 {2 * math.pi * outer:6.0f}mm、內圈 {2 * math.pi * inner:6.0f}mm，差 {d:5.0f}mm（= 2π × {sp}）")


# --- 3. 電流預算 ---------------------------------------------------------
MOTOR_MA = 300   # TOMIX 說明書：動力車（只有馬達）1 両最大約 300mA
LIGHT_MA = 25    # TOMIX 說明書：照明ユニット 1 個最大約 25mA
UNITS = [("TOMIX N-DU101-CL", 1200), ("KATO ハイパーDX（N 用變壓器）", 2000)]


def current_budget():
    section("室內燈電流預算（TOMIX 說明書的最大值）")
    trains = [("4 両、1 動力、4 両室內燈", 4, 1), ("10 両、1 動力、10 両室內燈", 10, 1),
              ("10 両、2 動力、10 両室內燈", 10, 2), ("16 両、2 動力、16 両室內燈", 16, 2)]
    for label, cars, motors in trains:
        ma = motors * MOTOR_MA + cars * LIGHT_MA
        fits = "、".join(f"{u} 最多 {cap // ma} 列" for u, cap in UNITS)
        print(f"  {label:<20} 最大約 {ma:4d}mA；{fits}")
    print("  註：「最多幾列」是同時放在通電軌道上的列數；類比控制時，同一區間的車會一起動。")
    print("  註：KATO 11-211 室內燈的耗電本站沒查到官方數字，這裡一律用 TOMIX 的 25mA。")


# --- 4. 室內燈點亮條件（通用模型，元件值是假設） -------------------------
VD = 0.7     # 整流橋每顆二極體壓降（假設），電流走兩顆
VF = 2.8     # 白光 LED 開始發光的順向電壓（假設）
R = 470.0    # 限流電阻（假設）


def led_ma(v):
    """軌道電壓 v（正負都可以，整流後一樣）時 LED 的電流 mA。"""
    return max(0.0, (abs(v) - 2 * VD - VF) / R * 1000)


def lighting():
    section("通用室內燈模型：整流橋 2×0.7V + LED 2.8V + 470Ω（假設值）")
    th = 2 * VD + VF
    print(f"  軌道電壓超過 {th:.1f}V 才會亮；12V 時 {led_ma(12):.1f}mA")
    print("  平均電壓相同時，純直流和 PWM（峰值 12V）的 LED 平均電流：")
    print("    平均電壓   純直流     PWM 12V（工作週期）")
    for avg in (0, 1, 2, 3, 4, 5, 6, 8, 10, 12):
        duty = avg / 12
        dc = led_ma(avg)
        pwm = duty * led_ma(12)
        print(f"    {avg:5.1f}V   {dc:6.2f}mA   {pwm:6.2f}mA（{duty * 100:3.0f}%）")
    print("  純直流在低速時電壓不到門檻，燈不亮；PWM 每個脈衝都是 12V，燈的平均亮度跟著工作週期變。")


if __name__ == "__main__":
    track_specs()
    radius_series()
    current_budget()
    lighting()
