"""鐵道模型第 21 課：髒軌道、集電輪數和電容（stay-alive）對「頓一下」的影響。

這是本站自己的簡化模型，不是任何產品的實測：
  - 軌道一圈 5m，兩根鋼軌各自隨機散布髒點（每公尺平均 n 個，每個 2～10mm 長）
  - 車輪壓在髒點上就沒有接觸；兩根鋼軌各自至少要有一個車輪有接觸，解碼器才有電
  - 車速 150mm/s，每 1ms 檢查一次
  - 斷電時間比電容撐得住的時間長，車才會停頓；撐住的時間 B 直接當參數
    （ESU 官方寫 PowerPack MiniXS 最多約 1.5 秒、Midi 最多約 3 秒，視車輛耗電而定）
所有數字（車輪間距、髒點密度、車速）都是假設值，結果只能看趨勢。
用法：python3 pickup_sim.py
"""
import random

LOOP_MM, SPEED, DT = 5000, 150.0, 0.001
LAPS = 20

# 每根鋼軌上集電車輪的位置（mm，從車頭量）：N 規轉向架軸距約 8mm、兩轉向架中心距約 60mm（假設值）
CONFIGS = {
    "一個轉向架集電（每邊 2 輪）": [0, 8],
    "兩個轉向架集電（每邊 4 輪）": [0, 8, 60, 68],
    "兩節車連通集電（每邊 8 輪）": [0, 8, 60, 68, 100, 108, 160, 168],
}


RES = 10  # 每 mm 分 10 格，用陣列查表比較快


def make_rail(density, rng):
    """回傳每 0.1mm 一格的髒污表（True = 髒）。"""
    cells = [False] * (LOOP_MM * RES)
    for _ in range(int(density * LOOP_MM / 1000)):
        start = rng.uniform(0, LOOP_MM)
        for c in range(int(start * RES), int((start + rng.uniform(2, 10)) * RES) + 1):
            cells[c % len(cells)] = True
    return cells


def dirty(cells, x):
    return cells[int(x * RES) % len(cells)]


def run(wheels, density, buffers, dead_wheels=(), seed=1):
    rng = random.Random(seed)
    gaps = []
    for _ in range(LAPS):
        rails = [make_rail(density, rng), make_rail(density, rng)]
        gap = 0.0
        steps = int(LOOP_MM / SPEED / DT)
        for i in range(steps):
            x = i * SPEED * DT
            powered = all(
                any(not dirty(rail, x - w) and (r, k) not in dead_wheels for k, w in enumerate(wheels))
                for r, rail in enumerate(rails))
            if powered:
                if gap:
                    gaps.append(gap)
                gap = 0.0
            else:
                gap += DT
        if gap:
            gaps.append(gap)
    per_lap = len(gaps) / LAPS
    stalls = {b: sum(g > b for g in gaps) / LAPS for b in buffers}
    return per_lap, stalls, max(gaps, default=0)


if __name__ == "__main__":
    buffers = [0.0, 0.02, 0.05]
    for density in (2, 10, 30):
        print(f"== 每公尺平均 {density} 個髒點（每根鋼軌），每種設定跑 {LAPS} 圈，數字是每圈平均")
        print("   設定                          斷電次數   最長斷電   停頓（無電容）  停頓（撐 0.02s）  停頓（撐 0.05s）")
        for name, wheels in CONFIGS.items():
            n, st, longest = run(wheels, density, buffers)
            print(f"   {name:<24} {n:8.2f}   {longest*1000:6.0f}ms   {st[0.0]:10.2f}     {st[0.02]:10.2f}       {st[0.05]:10.2f}")
        print()

    print("== 每公尺 10 個髒點，兩個轉向架集電，其中一側有車輪髒到完全不導電")
    wheels = CONFIGS["兩個轉向架集電（每邊 4 輪）"]
    for dead, label in [((), "車輪全乾淨"), (((0, 0),), "一個車輪髒"), (((0, 0), (0, 1)), "前轉向架同側兩輪髒"),
                        (((0, 0), (0, 1), (0, 2)), "同側三輪髒")]:
        n, st, longest = run(wheels, 10, buffers, dead_wheels=dead)
        print(f"   {label:<12} 斷電 {n:6.2f} 次／圈，最長 {longest*1000:4.0f}ms，無電容時停頓 {st[0.0]:6.2f} 次，撐 0.05s 時 {st[0.05]:5.2f} 次")
