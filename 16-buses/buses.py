#!/usr/bin/env python3
"""鐵道模型第 16 課：佈局匯流排。照各自的原始文件寫編碼器，拿文件裡的範例比對。

- LocoNet：Digitrax LocoNet Personal Use Edition 1.0（1997-10-16）
- XpressNet：Lenz XpressNet Version 4.0（12/2021）
- s88-N：RailCommunity RCD-688（2020-12-06）、s88-n.eu
- BiDiB：bidib.org 協定（general 1.30，2026-05-05）與範例資料頁
- LCC：NMRA S-9.7.1.1、S-9.7.2.1、S-9.7.0.4、S-9.7.3.1（2024-07-22）
只用標準庫，Python 3.8 以上。
"""


def hx(b):
    return " ".join(f"{x:02X}" for x in b)


def section(t):
    print(f"\n== {t}")


# ---------- LocoNet ----------
def ln_msg(body):
    """校驗碼 = 所有位元組 XOR 後取 1 的補數；整個訊息 XOR 起來要是 0xFF。"""
    x = 0
    for b in body:
        x ^= b
    return bytes(body) + bytes([x ^ 0xFF])


def ln_len(opc):
    return {0b00: 2, 0b01: 4, 0b10: 6, 0b11: None}[(opc >> 5) & 3]


def demo_loconet():
    section("LocoNet（16.66 kbaud、CSMA/CD）")
    for name, body in (("OPC_GPON 全區通電", [0x83]),
                       ("OPC_LOCO_ADR 要求 3 號車", [0xBF, 0, 3]),
                       ("OPC_LOCO_ADR 要求 1234 號車", [0xBF, 1234 >> 7, 1234 & 0x7F]),
                       ("OPC_SW_REQ 道岔 A=0x123、DIR=1、ON=1", [0xB0, 0x123 & 0x7F, 0x30 | (0x123 >> 7)]),
                       ("OPC_INPUT_REP 感測器 A=0x123、I=1、L=1", [0xB2, 0x123 & 0x7F, 0x40 | 0x20 | 0x10 | (0x123 >> 7)])):
        m = ln_msg(body)
        x = 0
        for b in m:
            x ^= b
        print(f"  {name}：{hx(m)}（opcode 第 6、5 位元說長度 {ln_len(m[0])} bytes，實際 {len(m)}；全部 XOR = {x:02X}）")
    print("  除了 opcode，其他位元組最高位都是 0，所以收到最高位是 1 的位元組就是新訊息的開頭")
    bit = 60
    msg4 = 4 * 10 * bit
    print(f"  每位元 {bit}µs，每位元組 10 位元 = {10 * bit}µs；4 bytes 訊息 {msg4 / 1000:.1f}ms")
    print(f"  搶線前要等：CD 退避 20 位元 = {20 * bit / 1000:.1f}ms；主機以外再加 6 位元 = {6 * bit}µs；第一次送再加優先延遲最多 20 位元 = {20 * bit / 1000:.1f}ms")
    print(f"  感測器類裝置的初始優先延遲可設 6 以下（說明書原文），最多要等 {(20 + 6 + 6) * bit / 1000:.2f}ms 才開始送")


# ---------- XpressNet ----------
def xn_call(kind, addr):
    """Rufbyte：P + 類型（2 位元）+ 5 位元地址；P 讓整個位元組 1 的個數為偶數。"""
    b = (kind << 5) | addr
    p = bin(b).count("1") & 1
    return b | (p << 7)


def xn_xor(data):
    x = 0
    for b in data:
        x ^= b
    return x


def demo_xpressnet():
    section("XpressNet（RS-485、62.5 kbaud、9 位元資料）")
    for name, ref in (("BC Alles An", [0x60, 0x61, 0x01, 0x60]), ("BC Alles Aus", [0x60, 0x61, 0x00, 0x61])):
        hdr, data = ref[1], ref[2:-1]
        got = [xn_call(0b11, 0), hdr] + data + [xn_xor([hdr] + data)]
        print(f"  {name}：{hx(got)}（規格 2.4：{hx(ref)}）→ {'一致' if got == ref else '不一致'}")
    print("  Normale Anfrage（P10A AAAA）各地址的呼叫位元組：")
    print("   " + "  ".join(f"{a}:{xn_call(0b10, a):02X}" for a in (1, 2, 3, 4, 5, 7, 31)))
    byte_us = 11 / 62500 * 1e6
    print(f"  每位元組 1 起始 + 9 資料 + 1 停止 = 11 位元，{byte_us:.0f}µs")
    print("  被呼叫的裝置要在 40–100µs 內開始回答；同一裝置兩次被呼叫的間隔 400µs–500ms（規格 1.3）")


# ---------- s88 ----------
def s88_scan(modules):
    """modules[0] 離主機最近。LOAD 把所有輸入同時存進移位暫存器，之後每個 CLOCK 移出一位。"""
    chain = [bit for m in modules for bit in m]
    return chain


def demo_s88():
    section("s88-N（移位暫存器）")
    mods = [[0] * 16 for _ in range(3)]
    mods[0][2] = 1
    mods[2][15] = 1
    bits = s88_scan(mods)
    on = [i + 1 for i, b in enumerate(bits) if b]
    print(f"  3 個 16 輸入模組，第 1 個模組第 3 號、第 3 個模組第 16 號有車 → 讀到第 {on} 個位元")
    print("  （本站的通用移位暫存器模型；每個模組內輸入的先後順序要看產品說明）")
    t_cycle = 30
    for n in (1, 4, 10, 32):
        print(f"  {n:2} 個模組 × 16 位元 × 最短時脈週期 {t_cycle}µs = {n * 16 * t_cycle / 1000:5.2f}ms（不含 LOAD、RESET）")
    print("  s88-N 規定：t_cycle > 30µs、t_high > 15µs、t_low > 15µs；模組輸出 1µs < t_pd < 14µs")


# ---------- BiDiB ----------
def crc8(data):
    c = 0
    for b in data:
        c ^= b
        for _ in range(8):
            c = (c >> 1) ^ 0x8C if c & 1 else c >> 1
    return c


def bidib_pack(msg):
    raw = list(msg) + [crc8(msg)]
    out = [0xFE]
    for b in raw:
        if b in (0xFE, 0xFD):
            out += [0xFD, b ^ 0x20]
        else:
            out.append(b)
    return out + [0xFE]


def bidib_unpack(pkt):
    body, esc = [], False
    for b in pkt[1:-1]:
        if esc:
            body.append(b ^ 0x20)
            esc = False
        elif b == 0xFD:
            esc = True
        else:
            body.append(b)
    return body[:-1], crc8(body) == 0


def demo_bidib():
    section("BiDiB 序列封包（bidib.org 範例資料）")
    q = bidib_pack([0x03, 0x00, 0x00, 0x01])
    ref_q = [0xFE, 0x03, 0x00, 0x00, 0x01, 0xD6, 0xFE]
    print(f"  主機 MSG_SYS_GET_MAGIC：{hx(q)}（範例：{hx(ref_q)}）→ {'一致' if q == ref_q else '不一致'}")
    r = bidib_pack([0x05, 0x00, 0x00, 0x81, 0xFE, 0xAF])
    ref_r = [0xFE, 0x05, 0x00, 0x00, 0x81, 0xFD, 0xDE, 0xAF, 0x89, 0xFE]
    print(f"  節點 MSG_SYS_MAGIC（資料 FE AF）：{hx(r)}（範例：{hx(ref_r)}）→ {'一致' if r == ref_r else '不一致'}")
    body, ok = bidib_unpack(r)
    print(f"  解回：{hx(body)}，CRC 檢查 {'通過' if ok else '失敗'}；資料裡的 FE 被換成 FD DE")
    print("  CRC 多項式 x^8 + x^5 + x^4 + 1，和第 15 課 DCC-A 的 CRC 相同")


# ---------- LCC ----------
def lcc_header(frame_type, content, alias):
    return (1 << 28) | (frame_type << 27) | (content << 12) | alias


def demo_lcc():
    section("LCC／OpenLCB on CAN（125 kbit/s、29 位元 ID）")
    ex = 0x195B4123
    print(f"  S-9.7.2.1 的例子 [195B4sss]，sss 取 123：0x{ex:08X}")
    print(f"    保留位 {(ex >> 28) & 1}、Frame Type {(ex >> 27) & 1}（1 = OpenLCB 訊息）、Content 0x{(ex >> 12) & 0x7FFF:04X}、來源別名 0x{ex & 0xFFF:03X}")
    print(f"    Content 低 12 位元 0x{(ex >> 12) & 0xFFF:03X} = Producer/Consumer Event Report 的 MTI 0x05B4（S-9.7.3.1）")
    print("    資料 01.01.00.00.00.00.02.01 = 保留事件「Duplicate Node ID Detected」（S-9.7.0.4）")
    nid, alias = 0x0A0B0C0D0E0F, 0xABC          # 示範值：0A 開頭在 S-9.7.0.3 沒有分配，不會撞到真的節點
    print(f"  上線程序（Node ID {'.'.join(f'{(nid >> s) & 0xFF:02X}' for s in range(40, -1, -8))}、暫定別名 0x{alias:03X}，都是示範值；0A 開頭的範圍沒有分配）：")
    for mmm, lo in ((7, 36), (6, 24), (5, 12), (4, 0)):
        h = lcc_header(0, (mmm << 12) | ((nid >> lo) & 0xFFF), alias)
        print(f"    CID{mmm}：0x{h:08X}（Node ID 第 {lo}–{lo + 11} 位元）")
    print("    等至少 200ms")
    print(f"    RID：0x{lcc_header(0, 0x0700, alias):08X}")
    print(f"    AMD：0x{lcc_header(0, 0x0701, alias):08X} + 6 bytes Node ID → 進入 Permitted 狀態")
    print("  事件 ID 8 bytes，前 6 bytes 通常是產生事件那個節點的 Node ID")


if __name__ == "__main__":
    demo_loconet()
    demo_xpressnet()
    demo_s88()
    demo_bidib()
    demo_lcc()
