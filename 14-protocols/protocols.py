#!/usr/bin/env python3
"""鐵道模型第 14 課：DCC 以外的協定。照各自的原始文件寫編碼器，拿文件裡的範例比對。

- Selectrix（SX1）：MOROP NEM 680（2006，位元）、NEM 681（2007，封包）
- Roco Z21 LAN 協定：Z21 LAN Protocol Specification 1.13 en（2023-11-06）
- Märklin CS2 CAN 協定：Kommunikationsprotokoll … über CAN 2.0（2012-02-07）
2026-12-08 讀取。只用標準庫，Python 3.8 以上。
"""


def section(t):
    print(f"\n== {t}")


def hx(b):
    return " ".join(f"{x:02X}" for x in b)


# ---------- Selectrix ----------
SX_CLOCK, SX_DATA = 10, 40   # NEM 680 2.1、2.2 標稱值 µs


def sx_sync(ba, power=1):
    """NEM 681 4.1：0 0 0 1 Z 1 BA3 BA2 1 BA1 BA0 1"""
    b = [(ba >> i) & 1 for i in range(4)]
    return [0, 0, 0, 1, power, 1, b[3], b[2], 1, b[1], b[0], 1]


def sx_data(speed, reverse=0, light=0, func=0):
    """NEM 681 4.3：S0 S1 1 S2 S3 1 S4 D 1 L F 1，S0 是最低位"""
    s = [(speed >> i) & 1 for i in range(5)]
    return [s[0], s[1], 1, s[2], s[3], 1, s[4], reverse, 1, light, func, 1]


def sx_levels(bits, start=+1):
    """NEM 680 2.3：0 = 時脈前後極性相同，1 = 極性相反。回傳每個資料脈衝的極性。"""
    lv, out = start, []
    for b in bits:
        if b:
            lv = -lv
        out.append(lv)
    return out


def sx_decode(levels, start=+1):
    prev, out = start, []
    for lv in levels:
        out.append(0 if lv == prev else 1)
        prev = lv
    return out


def sx_addr(ba, channel):
    return 16 * channel + (~ba & 0xF)


def demo_sx():
    section("Selectrix：NEM 681 的例子與位元編碼")
    ba, ch = 0b0100, 4
    print(f"  BA = {ba:04b}，反相 = {~ba & 0xF:04b} = {~ba & 0xF}；頻道 {ch} → 機車地址 16 × {ch} + {~ba & 0xF} = {sx_addr(ba, ch)}（NEM 681 例子：75）")
    pkt = sx_sync(ba)
    for k in range(6, -1, -1):
        pkt += sx_data(12, reverse=0, light=1) if k == ch else sx_data(0)
    print(f"  一個封包 = 同步組 + 7 個頻道 = {len(pkt)} 位元")
    print(f"  同步組 {''.join(map(str, pkt[:12]))}；頻道 4（速度 12、前進、燈亮）{''.join(map(str, sx_data(12, 0, 1)))}")
    lv = sx_levels(pkt)
    ok = sx_decode(lv) == pkt
    inv = sx_decode([-x for x in lv], start=-1) == pkt
    print(f"  轉成極性再解回來：{'一致' if ok else '不一致'}；整個反相：{'一致' if inv else '不一致'}")
    zeros3 = any(pkt[i:i + 3] == [0, 0, 0] for i in range(12, len(pkt) - 2))
    print(f"  資料組裡出現連續三個 0：{'有' if zeros3 else '沒有'}（分隔用的 1 讓 000 只會出現在同步組）")
    bit_us = SX_CLOCK + SX_DATA
    pk_ms = len(pkt) * bit_us / 1000
    print(f"  一個位元 {SX_CLOCK} + {SX_DATA} = {bit_us}µs；一個封包 {pk_ms:.1f}ms；16 個基底位址輪一圈 {16 * pk_ms:.1f}ms，涵蓋 {16 * 7} 個地址（0–111）")
    print(f"  資料脈衝最長 {SX_DATA + 50}µs（+50µs 容許）時，一圈 {16 * len(pkt) * (SX_CLOCK + SX_DATA + 50) / 1000:.1f}ms")


# ---------- Z21 ----------
def z21(header, data):
    n = 4 + len(data)
    return bytes([n & 0xFF, n >> 8, header & 0xFF, header >> 8]) + bytes(data)


def z21_x(xdata):
    c = 0
    for b in xdata:
        c ^= b
    return z21(0x40, list(xdata) + [c])


def z21_loco_drive(addr, speed_byte, steps=128):
    s = {14: 0, 28: 2, 128: 3}[steps]
    msb = (addr >> 8) | (0xC0 if addr >= 128 else 0)
    return z21_x([0xE4, 0x10 | s, msb, addr & 0xFF, speed_byte])


def z21_turnout_to_dcc(fadr):
    """Z21 規格 5.2 的轉換程式碼，照抄成 Python。"""
    dcc_addr = fadr >> 2
    aaa = (~dcc_addr & 0x1C0) | (dcc_addr & 0x3F)
    port = fadr & 3
    return dcc_addr, port, aaa


def demo_z21():
    section("Z21 LAN 協定（UDP 21105）")
    off = z21_x([0x21, 0x80])
    print(f"  LAN_X_SET_TRACK_POWER_OFF：{hx(off)}（規格 2.5：07 00 40 00 21 80 A1）→ {'一致' if off.hex() == '0700400021 80a1'.replace(' ', '') else '不一致'}")
    p = z21_loco_drive(3, 0x80 | 51)
    print(f"  LAN_X_SET_LOCO_DRIVE 地址 3、128 階、前進、第 50 階：{hx(p)}")
    p = z21_loco_drive(1234, 0x80 | 61)
    print(f"  同上，地址 1234：{hx(p)}（DB1 最高兩位要設 1）")
    print("  道岔地址：Z21 內部從 0 起算，App／multiMaus 顯示加 1（規格 3.3）")
    for fadr in (0, 3, 4, 5, 8):
        d, port, _ = z21_turnout_to_dcc(fadr)
        a = (d << 2) | port
        user = a - 3 if a >= 4 else f"{a + 2045}（Linear 繞回）"
        print(f"    FAdr {fadr}（multiMaus 顯示 #{fadr + 1}）→ 封包 A10..A0 = {a:2} → NMRA 使用者地址 {user}")
    print("  規格 5.2：同一個道岔在 ESU 控制台是 1 號，在 multiMaus 和 Z21 是 5 號（差 4）")


# ---------- Märklin CAN ----------
def can_id(cmd, resp=0, hsh=0x4711, prio=0):
    return (prio << 25) | (cmd << 17) | (resp << 16) | hsh


def uid_hash(uid):
    """規格 1.2.4：UID 高 16 位 XOR 低 16 位，再把位元 9..7 設成 110。"""
    h = (uid >> 16) ^ (uid & 0xFFFF)
    return (h & ~0x0380) | 0x0300


def can_udp(cid, data):
    """規格 1.2.7：13 bytes = 4 bytes ID（big endian）+ 1 byte DLC + 8 bytes 資料（補 0）。"""
    return cid.to_bytes(4, "big") + bytes([len(data)]) + bytes(data) + bytes(8 - len(data))


LOCID = {"MM": 0x0000, "SX1": 0x0800, "mfx": 0x4000, "SX2": 0x8000, "DCC": 0xC000}


def demo_can():
    section("Märklin CS2 CAN（UDP 15731／15730）")
    ex = [("SX1", 3, 0x0320, "00084711 6 00 00 08 03 03 20"),
          ("mfx", 1, 0x0320, "00084711 6 00 00 40 01 03 20"),
          ("DCC", 3, 0x0120, "00084711 6 00 00 C0 03 01 20")]
    for proto, adr, v, ref in ex:
        loc = LOCID[proto] + adr
        data = list(loc.to_bytes(4, "big")) + [v >> 8, v & 0xFF]
        cid = can_id(0x04)
        got = f"{cid:08X} {len(data)} {hx(data)}"
        print(f"  {proto:3} 地址 {adr}、速度值 {v}：{got} → {'和規格 3.4 例子一致' if got == ref else '不一致：' + ref}")
    print(f"  CAN-ID 0x00084711 拆開：優先權 0、指令 0x{(0x00084711 >> 17) & 0xFF:02X}（Lok Geschwindigkeit）、回應 {(0x00084711 >> 16) & 1}、雜湊 0x4711")
    print(f"  雜湊 0x4711 的位元 9..7 = {(0x4711 >> 7) & 7:03b}（規格要求 110，避開 CS1 協定）")
    print(f"  規格 3.4 第二個例子註解寫「V=0x00A0=10」，0x00A0 實際是 {0x00A0}")
    u = can_udp(can_id(0x04), [0, 0, 0xC0, 3, 0x01, 0x20])
    print(f"  包成 UDP：{hx(u)}（{len(u)} bytes）")
    uid = 0xFFFA8C43
    print(f"  雜湊產生（規格 1.2.4 文字照寫）：UID {uid:08X} → 0x{uid_hash(uid):04X}")
    print("  Loc-ID 區段：" + "、".join(f"{k} 0x{v:04X}" for k, v in LOCID.items()))
    print("  速度一律 0–1000（10 位元），由軌道格式處理器換算成各協定實際的速度階")


if __name__ == "__main__":
    demo_sx()
    demo_z21()
    demo_can()
