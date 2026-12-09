#!/usr/bin/env python3
"""鐵道模型第 11 課：解碼器的 CV、程式設定軌、主線設定。

照標準原文做一個「紙上解碼器」和「紙上程式設定器」：
1. CV29 各位元的意思（NMRA S-9.2.2），用 JMRI 定義檔的遮罩寫法讀寫單一位元。
2. 長地址存在 CV17／CV18：和 S-9.2.1 封包裡的兩個地址位元組是同一組值。
3. CV3 加速率公式（S-9.2.2）：CV3 × 0.896 ÷ 速度階數，重算標準裡的例子。
4. Vstart／Vmid／Vhigh 三點速度曲線；兩點之間怎麼補，標準沒規定，這裡用直線，是假設。
5. 程式設定軌直接模式封包（S-9.2.3）：0111CCAA AAAAAAAA DDDDDDDD，前導至少 20 個 1。
6. 讀 CV：解碼器沒有辦法「回傳資料」，只能用 6ms、至少 60mA 的電流脈衝回答「是」。
   程式設定器逐位元問 8 次，再用整個位元組確認一次。
7. 主線設定（POM，S-9.2.1 2.3.7.3）：1110GGVV，帶著機車地址送。
8. CV8 製造商 ID（S-9.2.2 Appendix A，2026-11-09 版）。

標準原文 2026-12-08 讀取。只用標準庫，Python 3.8 以上。
"""


def section(t):
    print(f"\n== {t}")


# ---------- 封包（同第 10 課） ----------
def packet_bits(data, preamble=14):
    chk = 0
    for b in data:
        chk ^= b
    s = "1" * preamble
    for b in list(data) + [chk]:
        s += "0" + format(b, "08b")
    return s + "1"


def duration_ms(bits):
    return sum(2 * (58 if b == "1" else 100) for b in bits) / 1000


def fmt(data):
    return " ".join(format(b, "08b") for b in data)


# ---------- JMRI 的遮罩寫法 ----------
def mask_get(value, mask):
    """mask 像 JMRI 定義檔的 "XXVXXXXX"：最左邊是位元 7，V 是要用的位元。"""
    bits = [7 - i for i, c in enumerate(mask) if c == "V"]
    out = 0
    for b in sorted(bits, reverse=True):
        out = (out << 1) | ((value >> b) & 1)
    return out


def mask_set(value, mask, field):
    bits = sorted([7 - i for i, c in enumerate(mask) if c == "V"])
    for i, b in enumerate(bits):
        value = (value & ~(1 << b)) | (((field >> i) & 1) << b)
    return value


CV29_BITS = [
    (0, "XXXXXXXV", "行進方向反轉", "0 正常、1 反轉（只在數位模式）"),
    (1, "XXXXXXVX", "FL 位置", "0 用速度指令的位元 4（14 階）、1 用功能群組一（28／128 階）"),
    (2, "XXXXXVXX", "電源轉換", "1 允許在類比電源上跑（見 CV12）"),
    (3, "XXXXVXXX", "雙向通訊", "1 開啟（RailCom，第 15 課）"),
    (4, "XXXVXXXX", "速度表", "0 用 CV2／5／6、1 用 CV67–94"),
    (5, "XXVXXXXX", "地址格式", "0 短地址 CV1、1 長地址 CV17／18"),
    (7, "VXXXXXXX", "解碼器種類", "0 車上解碼器、1 附件解碼器"),
]


# ---------- 紙上解碼器 ----------
class Decoder:
    def __init__(self, mfg=151, version=1):
        self.cv = {1: 3, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: version, 8: mfg,
                   17: 192, 18: 0, 19: 0, 29: 0b00000010}
        self.ack_ma = 60      # 回應脈衝的電流增量（標準最低值）

    def address(self):
        if mask_get(self.cv[29], "XXVXXXXX"):
            return ((self.cv[17] - 192) << 8) | self.cv[18]
        return self.cv[1]

    def service(self, pkt):
        """收一個直接模式封包（不含檢查位元組），回傳是否送出 ACK 脈衝。"""
        b0, b1, b2 = pkt
        assert b0 >> 4 == 0b0111
        cc = (b0 >> 2) & 3
        cvn = (((b0 & 3) << 8) | b1) + 1
        cur = self.cv.get(cvn, 0)
        if cc == 0b01:                     # 驗證位元組
            return cur == b2
        if cc == 0b11:                     # 寫位元組
            if cvn != 8 and cvn != 7:      # CV7、CV8 唯讀
                self.cv[cvn] = b2
            if cvn == 1:                   # S-9.2.3：寫 CV1 要清掉 CV29 位元 5 和 CV19
                self.cv[29] = mask_set(self.cv[29], "XXVXXXXX", 0)
                self.cv[19] = 0
            return True
        if cc == 0b10:                     # 位元操作 111KDBBB
            k, d, bit = (b2 >> 4) & 1, (b2 >> 3) & 1, b2 & 7
            if k == 0:
                return ((cur >> bit) & 1) == d
            self.cv[cvn] = (cur & ~(1 << bit)) | (d << bit)
            return True
        return False


def direct(cc, cvn, data):
    a = cvn - 1
    return [0b01110000 | (cc << 2) | (a >> 8), a & 0xFF, data]


# ---------- 示範 ----------
def cv29_demo():
    section("CV29：一個位元組裡的七個設定（S-9.2.2）")
    v = 0
    v = mask_set(v, "XXXXXXVX", 1)
    v = mask_set(v, "XXXXXVXX", 1)
    v = mask_set(v, "XXVXXXXX", 1)
    print(f"  28／128 階 + 允許類比 + 長地址 → CV29 = {v}（{v:08b}）")
    for bit, mask, name, desc in CV29_BITS:
        print(f"  位元 {bit} {mask} {name:6}= {mask_get(v, mask)}　{desc}")
    print(f"  只把方向反轉打開：mask_set({v}, 'XXXXXXXV', 1) = {mask_set(v, 'XXXXXXXV', 1)}")


def long_address_demo():
    section("長地址存在 CV17、CV18")
    d = Decoder()
    for addr in (3, 1234, 10239):
        if addr <= 127:
            d.cv[1] = addr
            d.cv[29] = mask_set(d.cv[29], "XXVXXXXX", 0)
            print(f"  地址 {addr:5}：CV1 = {addr}，CV29 位元 5 = 0")
            continue
        d.cv[17], d.cv[18] = 192 + (addr >> 8), addr & 0xFF
        d.cv[29] = mask_set(d.cv[29], "XXVXXXXX", 1)
        pkt = [0b11000000 | (addr >> 8), addr & 0xFF]
        same = [d.cv[17], d.cv[18]] == pkt
        print(f"  地址 {addr:5}：CV17 = {d.cv[17]}（{d.cv[17]:08b}）、CV18 = {d.cv[18]}，"
              f"和封包地址位元組 {fmt(pkt)} {'相同' if same else '不同'}；解碼器讀回 {d.address()}")


def accel_demo():
    section("CV3 加速率：CV3 × 0.896 ÷ 速度階數（秒／階）")
    for cv3 in (0, 2, 10, 50, 255):
        for steps in (28, 128):
            per = cv3 * 0.896 / steps
            print(f"  CV3 = {cv3:3}、{steps:3} 階：每階 {per:.3f}s，從停到全速 {per * steps:6.1f}s")
    print("  標準的例子：CV3 = 2、28 階 → 0.064 秒／階")


def curve_demo():
    section("Vstart／Vmid／Vhigh 速度曲線（28 階）")
    vstart, vmid, vhigh = 40, 90, 200
    pts = [(1, vstart), (14, vmid), (28, vhigh)]

    def drive(step):
        for (s0, v0), (s1, v1) in zip(pts, pts[1:]):
            if s0 <= step <= s1:
                return v0 + (v1 - v0) * (step - s0) / (s1 - s0)

    print(f"  CV2 = {vstart}、CV6 = {vmid}、CV5 = {vhigh}（滿值 255 = 整流後的全電壓）")
    for st in (1, 7, 14, 21, 28):
        v = drive(st)
        print(f"  第 {st:2} 階：驅動值 {v:5.1f}，約全電壓的 {v / 255:.0%}")
    print("  兩點之間用直線補是本程式的假設；標準只規定第 1 階、中間階、最高階三個點")


def service_demo():
    section("程式設定軌：寫入與讀出（S-9.2.3 直接模式）")
    d = Decoder(mfg=151)
    w = direct(0b11, 29, 38)
    bits = packet_bits(w, preamble=20)
    print(f"  寫 CV29 = 38：{fmt(w)}（CV 編號 29 寫成 28，因為 CV1 是 00 00000000）")
    print(f"  一個封包 {len(bits)} 位元、{duration_ms(bits):.2f}ms")
    seq = 3 + 5 + 6
    print(f"  標準的最少序列：3 個重置 + 5 個寫入 + 6 個恢復 = {seq} 個封包，以寫入封包長度估算約 {seq * duration_ms(bits):.0f}ms")
    print(f"  解碼器 ACK：{d.service(w)}；CV29 現在 = {d.cv[29]}")

    for cvn in (8, 29):
        val, sent = 0, 0
        for bit in range(8):
            pkt = direct(0b10, cvn, 0b11100000 | (1 << 3) | bit)   # 驗證「這一位是 1 嗎」
            sent += 1
            if d.service(pkt):
                val |= 1 << bit
        ok = d.service(direct(0b01, cvn, val))
        print(f"  讀 CV{cvn}：問 8 次「位元 n 是 1 嗎」得到 {val}（{val:08b}），再整個位元組驗證一次 → {'ACK' if ok else '沒有 ACK'}")
    d.service(direct(0b11, 1, 5))
    print(f"  寫 CV1 = 5 之後：CV29 = {d.cv[29]}（{d.cv[29]:08b}），位元 5 被清掉，解碼器改回應短地址 {d.address()}")


def ack_demo():
    section("ACK 脈衝：至少 60mA、6ms ± 1ms")
    idle = 25  # 程式設定軌上待機電流，假設值
    print(f"  （待機電流 {idle}mA 是假設值，只為了畫出增量）")
    for name, extra, ms in (("增量 80mA", 80, 6), ("增量 60mA", 60, 5), ("增量 40mA", 40, 6), ("增量 70mA", 70, 4)):
        okc = extra >= 60
        okt = 5 <= ms <= 7
        print(f"  {name:12}：待機 {idle}mA → {idle + extra}mA，持續 {ms}ms → "
              f"{'符合' if okc and okt else '不符合'}標準（電流{'夠' if okc else '不夠'}、時間{'對' if okt else '不對'}）")
    print("  程式設定器怎麼判斷（門檻、取樣）各家不同，標準只規定解碼器那一端")
    print("  S-9.2.3 另外建議程式設定軌限制能量：250mA 持續超過 100ms 就算過載")


def pom_demo():
    section("主線設定 POM（S-9.2.1 2.3.7.3 長格式）")
    addr = 1234
    a = [0b11000000 | (addr >> 8), addr & 0xFF]
    cvn, val = 3, 10
    ins = [0b11101100 | ((cvn - 1) >> 8), (cvn - 1) & 0xFF, val]
    bits = packet_bits(a + ins, preamble=14)
    print(f"  機車 {addr}、寫 CV{cvn} = {val}：{fmt(a)} | {fmt(ins)}")
    print(f"  {len(a + ins) + 1} 個位元組（含檢查），{len(bits)} 位元，{duration_ms(bits):.2f}ms")
    print("  S-9.2.1：解碼器若開啟回應，要用 operations-mode acknowledgment，不是程式設定軌的電流脈衝")


def mfg_demo():
    section("CV8 製造商 ID（S-9.2.2 Appendix A，2026-11-09 版節錄）")
    ids = {13: "Public Domain & Do-It-Yourself Decoders", 40: "KATO Precision Models", 97: "Doehler & Haas",
           99: "Lenz Elektronik GmbH", 101: "Bachmann Trains", 129: "Digitrax", 141: "Throttle-Up (Soundtraxx)",
           145: "Zimo Elektronik", 151: "Electronic Solutions Ulm GmbH", 153: "Train Control Systems",
           161: "Modelleisenbahn GmbH (formerly Roco)", 162: "PIKO"}
    for k, v in ids.items():
        print(f"  {k:3}（0x{k:02X}）{v}")
    print("  自製或還沒申請到 ID 的解碼器用 13")


if __name__ == "__main__":
    cv29_demo()
    long_address_demo()
    accel_demo()
    curve_demo()
    service_demo()
    ack_demo()
    pom_demo()
    mfg_demo()
