"""鐵道模型第 17 課：佔用偵測與道岔驅動的數字。

每個常數都標了出處；標「本站示範值」的是為了說明自己挑的數字，不是規格。
執行：python3 detection_turnouts.py
"""

# ---------- 出處常數 ----------
# NMRA TN-9（2024-08-19）表 2.3：計算終端電阻功率用的各比例最高電壓
TRACK_V = {"Z/N": 14.0, "HO": 17.0}

# NCE BD-20 說明書（2002）表 2：線穿過比流器的圈數 → 讓輸出降到 0.7V 所需的電流（mA）
BD20_SENS_MA = {1: 8.0, 2: 4.0, 3: 2.5, 4: 1.9, 5: 1.5}
# 同一份說明書表 1：各加力器電流下允許的圈數（打 X 的格子）
BD20_TURNS_OK = {3: 5, 4: 5, 5: 5, 10: 2}  # 加力器 A → 最多幾圈

# NCE 電阻輪組說明：0805 尺寸、1/10W 的貼片電阻
R_0805_W = 0.1

# Circuitron Tortoise 說明書（800-6000）：不超過 12V、停轉時每台 15–16mA、每顆串聯 LED 吃掉約 2V
TORTOISE_V_MAX = 12.0
TORTOISE_STALL_MA = 16.0
LED_DROP_V = 2.0

# Arduino Servo 函式庫 1.3.0（src/Servo.h）
SERVO_MIN_US, SERVO_MAX_US, SERVO_DEFAULT_US, SERVO_REFRESH_US = 544, 2400, 1500, 20000

# DCC-EX CommandStation-EX 5.6.6（IO_PCA9685.cpp、IODevice.h）
PCA_FREQ_HZ = 50           # create() 預設頻率
PCA_STEPS = 4096           # 12 位元
PCA_REFRESH_MS = 50        # refreshInterval
PCA_PROFILE_STEPS = {"Fast": 10, "Medium": 20, "Slow": 40}


def arduino_map(x, in_min, in_max, out_min, out_max):
    """Arduino 的 map()：整數運算，小數直接捨去。"""
    return (x - in_min) * (out_max - out_min) // (in_max - in_min) + out_min


def section(title):
    print(f"\n== {title}")


# ---------- 1. 電阻輪組 ----------
section("電阻輪組：一組輪軸吃多少電流（I = V / R）")
for scale, v in TRACK_V.items():
    for r in (3300, 4700, 10000):
        i_ma = v / r * 1000
        p = v * v / r
        ok = "OK" if p <= R_0805_W else "超過 0805 的 1/10W"
        print(f"  {scale} {v:4.1f}V，{r / 1000:4.1f}kΩ → {i_ma:4.2f}mA，電阻發熱 {p * 1000:5.1f}mW（{ok}）")
print("  NCE 說明書的說法：4.7kΩ 約 3mA、3.3kΩ 約 5mA；10kΩ 可能要每節車兩組")

section("BD-20：要幾組 10kΩ 輪軸才偵測得到（14V）")
i10 = TRACK_V["Z/N"] / 10000 * 1000
for turns, need in BD20_SENS_MA.items():
    n = 1
    while n * i10 < need:
        n += 1
    print(f"  {turns} 圈，門檻 {need:3.1f}mA → 每組 {i10:.2f}mA，要 {n} 組")

section("BD-20：加力器越大，能穿的圈數越少（表 1）")
for amp, turns in BD20_TURNS_OK.items():
    print(f"  {amp:2d}A 加力器：最多 {turns} 圈 → 最靈敏 {BD20_SENS_MA[turns]}mA")

# ---------- 2. 漏電誤判 ----------
section("漏電：軌道之間的電阻低到多少，偵測器就會以為有車（14V）")
for turns, need in BD20_SENS_MA.items():
    r_limit = TRACK_V["Z/N"] / (need / 1000)
    print(f"  {turns} 圈（{need:3.1f}mA）：兩軌之間漏電路徑低於 {r_limit / 1000:5.2f}kΩ 就誤判")
print("  同一個門檻，電阻輪組要「高於」它，漏電要「低於」它；靈敏度調高，兩邊一起變")

# ---------- 3. Tortoise ----------
section("Tortoise：電源夠幾台（停轉時 16mA）")
for supply_ma in (500, 1000):
    n = int(supply_ma // TORTOISE_STALL_MA)
    print(f"  {supply_ma}mA 電源 → 最多 {n} 台")
print(f"  說明書寫 500mA 推 30 台：30 × 16 = {30 * TORTOISE_STALL_MA:.0f}mA，留一點餘裕")

section("Tortoise：馬達串 LED 當位置指示（每顆約 2V）")
for leds in (1, 2):
    v_motor = TORTOISE_V_MAX - leds * LED_DROP_V
    print(f"  12V 電源，串 {leds} 顆 LED → 馬達剩 {v_motor:.0f}V（電壓越低轉得越慢）")
print("  紅綠兩顆反向並聯時，同一時間只有一顆導通，所以只算一顆的壓降")

# ---------- 4. 伺服 ----------
section("Arduino Servo：角度 → 脈波寬度（每 20ms 一個脈波）")
for deg in (0, 45, 90, 135, 180):
    us = arduino_map(deg, 0, 180, SERVO_MIN_US, SERVO_MAX_US)
    print(f"  write({deg:3d}) → {us}µs")
print(f"  attach() 預設 {SERVO_DEFAULT_US}µs，但 write(90) 是 {arduino_map(90, 0, 180, SERVO_MIN_US, SERVO_MAX_US)}µs：兩者不一樣")

section("DCC-EX PCA9685：計數值 ↔ 脈波寬度（50Hz、一週期 4096 格）")
period_us = 1_000_000 / PCA_FREQ_HZ
for us in (1000, 1500, 2000):
    count = round(us / period_us * PCA_STEPS)
    print(f"  {us}µs → 約 {count}（{count} × {period_us:.0f} / {PCA_STEPS} = {count * period_us / PCA_STEPS:.0f}µs）")

section("DCC-EX 慢動作：每 50ms 走一步，線性內插")
frm, to = 205, 410  # 本站示範值：約 1000µs 到 2000µs
for name, steps in PCA_PROFILE_STEPS.items():
    first = [arduino_map(s, 0, steps, frm, to) for s in range(1, 4)]
    print(f"  {name:6s}：{steps} 步 × {PCA_REFRESH_MS}ms = {steps * PCA_REFRESH_MS / 1000:.1f} 秒，"
          f"從 {frm} 到 {to}，前三步 {first}")
