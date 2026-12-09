#!/usr/bin/env python3
"""鐵道模型第 12 課：把 DCC-EX CommandStation-EX 的關鍵邏輯搬到 Python，對照 NMRA／RCN。

依據 DCC-EX CommandStation-EX v5.6.6-Prod（2026-09-23）原始碼，2026-12-08 讀取：
- DCCEXParser.cpp  <t cab speed dir> 的檢查與速度換算
- DCC.cpp          setThrottleDCC()：128 階、28 階封包
- DCCTimer.h、DCCWaveform.cpp：每 58µs 一次中斷的狀態機、前導位元數
- DCCACK.cpp       ACK 判斷（基準電流 + 50mA、脈衝 2000–20000µs）、READ_CV_PROG 讀 CV 流程
- MotorDriver.h／.cpp：短路處理（ON → ALERT → OVERLOAD）與重試時間
這不是 DCC-EX 本身，只是照原始碼重寫的模型；沒有在 Arduino 上執行。只用標準庫，Python 3.8 以上。
"""

TICK = 58  # DCCTimer.h DCC_SIGNAL_TIME


def section(t):
    print(f"\n== {t}")


def fmt(data):
    return " ".join(format(b, "08b") for b in data)


# ---------- 指令解析（DCCEXParser.cpp case 't'） ----------
def parse_t(cmd):
    p = [int(x) for x in cmd.strip("<>").split()[1:]]
    if len(p) != 3:
        return None, "參數個數不對"
    cab, tspeed, direction = p
    if tspeed > 126 or tspeed < -1:
        return None, "速度超出 -1～126，忽略"
    if tspeed < 0:
        tspeed = 1
    elif tspeed > 0:
        tspeed += 1
    if cab == 0 and tspeed > 1:
        return None, "地址 0（廣播）只接受停車／緊急停車"
    if direction not in (0, 1):
        return None, "方向只能是 0 或 1"
    if cab > 10239 or cab < 0:
        return None, "地址超出 DCC 範圍 0～10239"
    return (cab, (tspeed & 0x7F) + direction * 128), "OK"


# ---------- 封包（DCC.cpp setThrottleDCC） ----------
HIGHEST_SHORT_ADDR = 127


def throttle_bytes(cab, speed_code, steps=128):
    b = []
    if cab > HIGHEST_SHORT_ADDR:
        b.append((cab >> 8) | 0xC0)
    b.append(cab & 0xFF)
    if steps <= 28:
        s128 = speed_code & 0x7F
        if s128 in (0, 1):
            code28 = s128
        else:
            s28 = (s128 * 10 + 36) // 46
            code28 = (s28 + 3) // 2 | (0 if s28 & 1 else 0b00010000)
        b.append(0b01000000 | code28 | (0b00100000 if speed_code & 0x80 else 0))
    else:
        b += [0b00111111, speed_code]
    return b


def nmra28(step):
    """第 10 課的寫法：S-9.2 Figure 2，C 是最低速度位元。"""
    v = step + 3
    return ((v & 1) << 4) | (v >> 1)


# ---------- 波形（DCCWaveform.cpp 狀態機） ----------
def ticks(bits):
    """1：START(高) MID_1(低)；0：START(高) HIGH_0(高) MID_0(低) LOW_0(低)。每格 58µs。"""
    seq = []
    for b in bits:
        seq += [1, 0] if b == "1" else [1, 1, 0, 0]
    return seq


def halves(seq):
    out = []
    for v in seq:
        if out and out[-1][1] == v:
            out[-1][0] += TICK
        else:
            out.append([TICK, v])
    return out


def packet_bits(data, preamble):
    chk = 0
    for x in data:
        chk ^= x
    s = "1" * preamble
    for x in data + [chk]:
        s += "0" + format(x, "08b")
    return s + "1"


# ---------- ACK（DCCACK.cpp checkAck） ----------
def check_ack(samples, baseline, limit=50, tmin=2000, tmax=20000, dt=58):
    """samples：每 dt µs 一個電流值（mA）。照原始碼：超過門檻記下起點，
    回到門檻以下要連續 3 次才算尾端，長度在 tmin～tmax 才算 ACK。"""
    thr = baseline + limit
    start = None
    trailing = 0
    dur = 0
    for i, c in enumerate(samples):
        t = i * dt
        if c > thr:
            if trailing:
                trailing = 0
            if start is None:
                start = t
            continue
        if start is None:
            continue
        if trailing == 0:
            dur = t - start
        if trailing < 2:
            trailing += 1
            continue
        trailing = 0
        if tmin <= dur <= tmax:
            return True, dur
        start = None
    return False, dur


def pulse(baseline, extra, ms, total_ms=30, dt=58):
    n = int(total_ms * 1000 / dt)
    a, b = int(3000 / dt), int((3000 + ms * 1000) / dt)
    return [baseline + (extra if a <= i < b else 0) for i in range(n)]


# ---------- 讀 CV（DCCACK READ_CV_PROG） ----------
def read_cv(value):
    """每一位都問「是 0 嗎」（V0），有 ACK 就是 0；最後整個位元組驗證一次（VB）。
    第一位（位元 7）沒有 ACK 時，多問一次「是 1 嗎」，兩次都沒回應就判定失敗。"""
    asks, acks, got = [], 0, 0
    for bit in range(7, -1, -1):
        is0 = not (value >> bit) & 1
        asks.append(f"V0 位元{bit}")
        if is0:
            acks += 1
        else:
            got |= 1 << bit
            if bit == 7:
                asks.append("V1 位元7")
                acks += 1
    asks.append("VB")
    acks += 1 if got == value else 0
    return got, len(asks), acks


# ---------- 短路處理（MotorDriver.cpp） ----------
def overload_timeline(total_s=30):
    """持續短路、只靠電流偵測（標準馬達擴充板沒有故障腳位）。"""
    t, wait, ev = 0.0, 0.040, []
    ev.append((t, "ON → ALERT：偵測到過電流，電源還開著"))
    while t < total_s:
        t += 0.100
        ev.append((t, f"ALERT → OVERLOAD：過電流超過 100ms，關電 {wait * 1000:.0f}ms"))
        t += wait
        wait = min(wait * 2, 10.0)
        if t < total_s:
            ev.append((t, "OVERLOAD → ALERT：重新送電試試看"))
    return ev


# ---------- 示範 ----------
def demo_parse():
    section("指令 <t cab speed dir>：DCCEXParser 的檢查")
    for c in ("<t 3 50 1>", "<t 3 0 0>", "<t 3 -1 1>", "<t 3 126 1>", "<t 3 127 1>",
              "<t 1234 80 1>", "<t 10240 10 1>", "<t 0 50 1>"):
        r, st = parse_t(c)
        if r:
            cab, code = r
            print(f"  {c:15} → 地址 {cab}，速度位元組 {code:3}（{code:08b}）→ 封包 {fmt(throttle_bytes(cab, code))}")
        else:
            print(f"  {c:15} → {st}")
    print("  文件寫 speed 是 0–127，原始碼實際只收 -1～126（-1 緊急停車）")


def demo_28():
    section("28 階換算：DCC-EX 的公式 vs. S-9.2 的表")
    hit = {}
    mism = 0
    for s128 in range(2, 128):
        s28 = (s128 * 10 + 36) // 46
        hit.setdefault(s28, []).append(s128 - 1)
        code = throttle_bytes(3, s128 + 128, steps=28)[1] & 0x1F
        if code != nmra28(s28):
            mism += 1
    print(f"  126 個速度值換到 28 階：用到第 {min(hit)}～{max(hit)} 階，共 {len(hit)} 階")
    print(f"  每階對應的速度值數量：{sorted({len(v) for v in hit.values()})} 個")
    print(f"  CSSSS 編碼和 S-9.2 表不同的次數：{mism}")
    print(f"  例：<t 3 50 1> 在 28 階模式 → 第 {(51 * 10 + 36) // 46} 階，指令位元組 {throttle_bytes(3, 51 + 128, 28)[1]:08b}")


def demo_wave():
    section("波形：一個 58µs 計時器做出 1 和 0")
    for b in "10":
        h = halves(ticks(b))
        print(f"  位元 {b}：{' + '.join(f'{d}µs' for d, _ in h)}")
    print("  0 的半位元 116µs：在 S-9.1 送出範圍 95–123µs 內，也是 RCN-210 為相容性定的上限")
    main = packet_bits([0xFF, 0x00], 16)
    prog = packet_bits([0x00, 0x00], 22)
    for name, bits in (("主線閒置封包（前導 16）", main), ("程式軌重置封包（前導 22）", prog)):
        us = sum(d for d, _ in halves(ticks(bits)))
        print(f"  {name}：{len(bits)} 位元，{us / 1000:.2f}ms")
    print("  原始碼 requiredPreambles = 前導 + 1，多的那一個是上一個封包的結束位元")
    print("  → 主線連續 17 個 1：NMRA 要求至少 14；RCN-211 要求 17，並允許把結束位元算進去")
    print("  → 程式軌 22 個前導：S-9.2.3 要求至少 20")


def demo_ack():
    section("ACK 判斷：基準電流 + 50mA、脈衝 2–20ms（DCCACK.cpp）")
    base = 25
    print(f"  （基準電流 {base}mA 是假設值；DCC-EX 每次開始前會實際量一次）")
    for extra, ms, nm in ((80, 6, "S-9.2.3 範圍內"), (60, 5, "S-9.2.3 範圍內"), (40, 6, "電流不夠"),
                          (70, 4, "短於 S-9.2.3 的 5ms"), (70, 1.5, "太短"), (55, 25, "太長")):
        ok, dur = check_ack(pulse(base, extra, ms), base)
        print(f"  增量 {extra:2}mA、{ms:4}ms（{nm}）→ DCC-EX {'判定 ACK' if ok else '不算 ACK'}（量到 {dur / 1000:.2f}ms）")
    print("  DCC-EX 收得比標準寬：門檻 50mA < 60mA、最短 2ms < 5ms；可用 <D ACK LIMIT>、<D ACK MIN>、<D ACK MAX> 調整")


def demo_read():
    section("讀 CV：DCC-EX 問「這一位是 0 嗎」")
    for v in (3, 6, 38, 151, 255):
        got, n, acks = read_cv(v)
        print(f"  CV 值 {v:3}（{v:08b}）：讀出 {got:3}，問 {n} 次，收到 ACK {acks} 次")
    print("  原始碼註解：CV 值裡 0 通常比 1 多，所以問「是 0 嗎」")
    print("  有 ACK 時 DCC-EX 會中止剩下的重送封包（clearRepeats），等不到 ACK 才要等完")


def demo_overload():
    section("短路處理：持續短路時的時間線（只用電流偵測）")
    for t, e in overload_timeline(30):
        print(f"  {t:7.3f}s  {e}")
    print("  關電時間從 40ms 每次加倍，最長 10 秒；正常供電 5 秒後才重置回 40ms")
    print("  程式軌的過載門檻是 250mA（MotorDriver.h TRIP_CURRENT_PROG），標準馬達擴充板主線設 1500mA")


if __name__ == "__main__":
    demo_parse()
    demo_28()
    demo_wave()
    demo_ack()
    demo_read()
    demo_overload()
