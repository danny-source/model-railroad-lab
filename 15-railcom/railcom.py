#!/usr/bin/env python3
"""鐵道模型第 15 課：RailCom 與 DCC-A。照 RCN-217（2025-11-24）、RCN-218（2023-11-26）
與 NMRA S-9.3.2 草案（2021-01-03）寫，拿規格裡的數字和範例比對。只用標準庫，Python 3.8 以上。
"""
import random
from itertools import combinations

# RCN-217 表 2 的 4 aus 8 編碼（和 NMRA S-9.3.2 草案表 2 逐項相同）
CODE = [0xAC, 0xAA, 0xA9, 0xA5, 0xA3, 0xA6, 0x9C, 0x9A, 0x99, 0x95, 0x93, 0x96, 0x8E, 0x8D, 0x8B, 0xB1,
        0xB2, 0xB4, 0xB8, 0x74, 0x72, 0x6C, 0x6A, 0x69, 0x65, 0x63, 0x66, 0x5C, 0x5A, 0x59, 0x55, 0x53,
        0x56, 0x4E, 0x4D, 0x4B, 0x47, 0x71, 0xE8, 0xE4, 0xE2, 0xD1, 0xC9, 0xC5, 0xD8, 0xD4, 0xD2, 0xCA,
        0xC6, 0xCC, 0x78, 0x17, 0x1B, 0x1D, 0x1E, 0x2E, 0x36, 0x3A, 0x27, 0x2B, 0x2D, 0x35, 0x39, 0x33]
SPECIAL = {0x0F: "ACK", 0xF0: "ACK", 0x3C: "NACK", 0xE1: "保留", 0xC3: "保留", 0x87: "保留"}
DECODE = {c: v for v, c in enumerate(CODE)}

BIT_US = 1e6 / 250_000            # 250 kbit/s
BYTE_US = 10 * BIT_US             # 起始位元 + 8 位元 + 停止位元
CH1 = (80, 177)                   # RCN-217 表 1：TTS1 最早、TTC1 最晚（µs）
CH2 = (193, 454)
CUTOUT = (26, 32, 454, 488)       # TCS min/max、TCE min/max


def w(x):
    return bin(x).count("1")


def section(t):
    print(f"\n== {t}")


def encode(bits, nbits):
    """把 nbits 位元的資料報切成 6 位元一組，查表成 4/8 位元組。"""
    return [CODE[(bits >> s) & 0x3F] for s in range(nbits - 6, -1, -6)]


def datagram(ident, payload, nbits):
    return encode((ident << (nbits - 4)) | payload, nbits)


def decode(codes):
    v = 0
    for c in codes:
        if c not in DECODE:
            return None
        v = (v << 6) | DECODE[c]
    return v


def show(codes):
    return " ".join(f"{c:08b}" for c in codes)


def demo_code():
    section("4 aus 8 編碼")
    w4 = [x for x in range(256) if w(x) == 4]
    left = sorted(set(w4) - set(CODE))
    print(f"  0–255 裡剛好 4 個 1 的位元組：{len(w4)} 個（C(8,4)）；表中資料碼 {len(set(CODE))} 個，全部權重 4：{all(w(c) == 4 for c in CODE)}")
    print("  剩下 6 個：" + "、".join(f"{c:08b}={SPECIAL[c]}" for c in left))
    one = sum(1 for c in CODE for b in range(8) if w(c ^ (1 << b)) == 4)
    pairs = [(c, (1 << i) | (1 << j)) for c in CODE for i, j in combinations(range(8), 2)]
    miss = sum(1 for c, m in pairs if (c ^ m) in DECODE)
    print(f"  單一位元錯：{64 * 8} 種，變成合法碼 {one} 種 → 全部抓得到")
    print(f"  兩個位元錯：{len(pairs)} 種，變成另一個合法資料碼 {miss} 種（{miss / len(pairs):.1%}）")
    # 碰撞模型（推論）：送 0 的解碼器在供電 30mA，偵測器 >10mA 判 0；兩台同時送 → 位元 AND
    distinct = list(combinations(CODE, 2))
    ok = sum(1 for a, b in distinct if w(a & b) == 4)
    print(f"  碰撞模型：兩台解碼器同時送不同的碼，偵測器看到 a AND b；{len(distinct)} 種組合中權重仍為 4 的有 {ok} 種")


def demo_timing():
    section("時序（RCN-217 2.4、表 1）")
    print(f"  250 kbit/s → 每位元 {BIT_US:.0f}µs，每個位元組 10 位元 = {BYTE_US:.0f}µs")
    for name, (a, b), n in (("頻道 1", CH1, 2), ("頻道 2", CH2, 6)):
        need = n * BYTE_US
        print(f"  {name}：{a}–{b}µs，可用 {b - a}µs；{n} 個位元組要 {need:.0f}µs → 餘 {b - a - need:.0f}µs")
    print(f"  cutout 從封包結束後 {CUTOUT[0]}–{CUTOUT[1]}µs 開始，{CUTOUT[2]}–{CUTOUT[3]}µs 結束")
    print(f"  以 DCC「1」位元 2 × 58 = 116µs 計，{CUTOUT[3]}µs 約等於 {CUTOUT[3] / 116:.1f} 個「1」位元（RCN-217：至少 4 + 12 = 16 個同步位元）")


def adr(addr, consist=False):
    """RCN-217 表 11：回傳 (ADR1, ADR2)。"""
    if consist:
        return 0x60, addr & 0x7F
    if addr <= 127:
        return 0x00, addr
    return 0x80 | (addr >> 8), addr & 0xFF


def demo_adr():
    section("頻道 1 的地址廣播（app:adr，ID 1 和 ID 2 輪流送）")
    for a in (3, 1234, 10239):
        a1, a2 = adr(a)
        d1, d2 = datagram(1, a1, 12), datagram(2, a2, 12)
        back = ((decode(d1) & 0xFF) << 8 | (decode(d2) & 0xFF))
        long_ = (back & 0x3FFF) if back & 0x8000 else back & 0x7F
        print(f"  地址 {a:5}：ADR1 {a1:08b}、ADR2 {a2:08b}")
        print(f"     ID1 → {show(d1)}　ID2 → {show(d2)}　解回 {long_}")
    print(f"  對照 DCC 長地址的第一個位元組是 11AAAAAA，RailCom ADR1 是 10AAAAAA")


def demo_dyn():
    section("頻道 2 的 DYN（ID 7，18 位元）：實際速度")
    for kmh in (87, 300):
        if kmh <= 255:
            x, d = 0, kmh
        else:
            x, d = 1, kmh - 256
        g = datagram(7, (d << 6) | x, 18)
        print(f"  {kmh} km/h → 子索引 {x}、值 {d} → {show(g)}（3 個位元組）")
    print("  規格：超過 255 時只送子索引 1，值 = 速度 − 256")


CRC_TAB = None


def crc8(data, init=0):
    """RCN-218：x^8 + x^5 + x^4 + 1，初值 0，不反相（附錄 C 的表格法）。"""
    global CRC_TAB
    if CRC_TAB is None:
        CRC_TAB = []
        for i in range(256):
            c = i
            for _ in range(8):
                c = (c >> 1) ^ 0x8C if c & 1 else c >> 1
            CRC_TAB.append(c)
    c = init
    for b in data:
        c = CRC_TAB[b ^ c]
    return c


def dcc_a(cmd):
    """0xFE + 指令；含 0xFE 共 6 個位元組以上才加 CRC，最後一律加 XOR（RCN-218 1.3）。"""
    msg = [0xFE] + cmd
    if len(msg) >= 6:
        msg.append(crc8(msg))
    x = 0
    for b in msg:
        x ^= b
    return msg + [x]


def demo_dcca():
    section("DCC-A（RCN-218）")
    print(f"  附錄 C.2 表格前 8 項：{' '.join(f'{crc8([i]):02x}' for i in range(8))}（規格：00 5e bc e2 61 3f dd 83）")
    ex = [0x0B, 0x0A, 0x00, 0x00, 0x8E, 0x40, 0x00, 0x0D, 0x67, 0x00, 0x01, 0x00]
    c = crc8(ex)
    print(f"  附錄 C.5 範例資料 → CRC 0x{c:02X}（規格 0x4C）；連同 CRC 再算一次 = 0x{crc8(ex + [c]):02X}（應為 0）")
    cid, sess = 0x1234, 7
    en = dcc_a([0xFC | 0b01, cid >> 8, cid & 0xFF, sess])
    print(f"  LOGON_ENABLE（LOCO、CID 0x{cid:04X}、Session {sess}，數值是示範）：{' '.join(f'{b:02X}' for b in en)}（5 個位元組，不加 CRC）")
    vid, uid, addr = 151, 0x12345678, 1234          # 151 = ESU（S-9.2.2 Appendix A）；UID 是示範值
    asg = dcc_a([0xE0 | (vid >> 8), vid & 0xFF] + list(uid.to_bytes(4, "big")) + [0xC0 | (addr >> 8), addr & 0xFF])
    print(f"  LOGON_ASSIGN（製造商 {vid}、UID 0x{uid:08X}、地址 {addr}）：{' '.join(f'{b:02X}' for b in asg)}（9 個位元組 + CRC + XOR）")
    bits = (15 << 44) | (vid << 32) | uid
    g = encode(bits, 48)
    print(f"  解碼器回 ID15（4 + 12 + 32 = 48 位元）→ {len(g)} 個 4/8 位元組，頻道 1 + 2 合併才放得下（2 + 6 = 8）")


def backoff_sim(n, trials=2000, seed=1):
    rng = random.Random(seed)
    tot = []
    for _ in range(trials):
        pending = {i: [0, 0] for i in range(n)}       # [剩下要略過幾次, 失敗次數]
        k = 0
        while pending:
            k += 1
            ans = [i for i, s in pending.items() if s[0] == 0]
            for i, s in pending.items():
                if s[0] > 0:
                    s[0] -= 1
            if len(ans) == 1:
                del pending[ans[0]]
            else:
                for i in ans:
                    s = pending[i]
                    s[1] = min(s[1] + 1, 4)
                    s[0] = rng.randint(0, (8 << (s[1] - 1)) - 1)
        tot.append(k)
    tot.sort()
    return sum(tot) / trials, tot[int(trials * .95)]


def demo_backoff():
    section("DCC-A 退避模擬（RCN-218 7.2：0–7、0–15、0–31、之後 0–63）")
    print("  模型：所有車同時上軌；同一次 LOGON_ENABLE 只有一台回答才算成功，兩台以上視為碰撞")
    for n in (1, 2, 5, 10, 20):
        avg, p95 = backoff_sim(n)
        print(f"  {n:2} 台：平均 {avg:5.1f} 次 LOGON_ENABLE，95% 在 {p95:3} 次內；以規格上限每 300ms 一次算約 {p95 * 0.3:.1f} 秒")


if __name__ == "__main__":
    demo_code()
    demo_timing()
    demo_adr()
    demo_dyn()
    demo_dcca()
    demo_backoff()
