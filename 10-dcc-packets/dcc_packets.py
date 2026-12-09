#!/usr/bin/env python3
"""鐵道模型第 10 課：DCC 位元與封包。

照標準原文做一個編碼器和解碼器：
1. 位元：1 是兩個 58µs 的半位元，0 是兩個 100µs 的半位元（NMRA S-9.1 表 2.1、RCN-210）。
2. 封包：前導 1、起始 0、每個位元組前一個 0、最後是 XOR 檢查位元組和結束 1（NMRA S-9.2）。
3. 重建 S-9.2 Figure 1（機車 55、前進、第 6 階），逐位元比對。
4. 算閒置封包的長度，對照 RCN-211「含 17 個同步位元約 6ms」。
5. 長地址（S-9.2.1）、128 階速度、功能群組一。
6. 解碼器：只看過零點的間隔，所以把波形整個反相（車子轉向放）也解得出同樣的封包；
   改壞一個位元，XOR 檢查會擋掉。
7. 拉長的 0 位元（stretched zero）：一半拉長，軌道出現直流成分。

數字來源（2026-12-08 讀取）：NMRA S-9.1（官網版本標 DRAFT，2026-06-16）、S-9.2（2004-07）、
S-9.2.1（2025-01-24）；RailCommunity RCN-210（2019-12-01）、RCN-211（2023-07-23），
後兩份讀 Internet Archive 存檔。只用標準庫，Python 3.8 以上。
"""

T1, T0 = 58, 100  # 半位元標稱長度 µs


def section(t):
    print(f"\n== {t}")


# ---------- 封包 ----------
def packet_bits(data, preamble=14):
    """data：位元組串（不含檢查位元組）。回傳 '1'/'0' 字串。"""
    chk = 0
    for b in data:
        chk ^= b
    s = "1" * preamble
    for b in list(data) + [chk]:
        s += "0" + format(b, "08b")
    return s + "1"


def baseline_speed(addr, forward, step28):
    """S-9.2 基本封包：01DCSSSS，28 階時 C 是最低位的速度位元。"""
    if step28 == 0:
        cs = 0b00000
    else:
        v = step28 + 3          # 第 1 階 = 00010 + C 的組合，見下方表
        cs = ((v & 1) << 4) | (v >> 1)
    return [addr, 0b01000000 | (forward << 5) | cs]


def speed28_table():
    """依 S-9.2 Figure 2 的規則：CS3S2S1S0，S 部分從 0010 起是第 1、2 階（C=0、1）。"""
    tab = {}
    for c in (0, 1):
        for s in range(16):
            code = (c << 4) | s
            if s == 0:
                tab[code] = "Stop"
            elif s == 1:
                tab[code] = "E-Stop"
            else:
                tab[code] = f"Step {(s - 2) * 2 + c + 1}"
    return tab


def long_addr(addr):
    assert 0 <= addr <= (231 - 192) * 256 + 255
    return [0b11000000 | (addr >> 8), addr & 0xFF]


# ---------- 波形 ----------
def waveform(bits, amp=15):
    """回傳 [(持續 µs, 電壓)]：每個位元先正後負。"""
    w = []
    for b in bits:
        h = T1 if b == "1" else T0
        w += [(h, +amp), (h, -amp)]
    return w


def duration(bits):
    return sum(2 * (T1 if b == "1" else T0) for b in bits)


# ---------- 解碼器 ----------
def halves(w):
    """把相同極性的連續片段合併，得到過零點之間的間隔。"""
    out = []
    for d, v in w:
        if out and (out[-1][1] > 0) == (v > 0):
            out[-1][0] += d
        else:
            out.append([d, v])
    return [d for d, _ in out]


def decode(w):
    """只看過零點間隔。兩個相鄰半位元都在 52–64µs → 1；都在 90–10000µs → 0（S-9.1 tr1、tr0）。"""
    h = halves(w)
    bits = ""
    i = 0
    while i + 1 < len(h):
        a, b = h[i], h[i + 1]
        if 52 <= a <= 64 and 52 <= b <= 64:
            bits += "1"; i += 2
        elif 90 <= a <= 10000 and 90 <= b <= 10000:
            bits += "0"; i += 2
        else:
            i += 1  # 對不上就往後滑一格重新對齊
    # 找前導：至少 10 個 1 接一個 0
    j = bits.find("1" * 10 + "0")
    if j < 0:
        return None, "找不到前導"
    k = j + 10
    while bits[k] == "1":
        k += 1
    k += 1  # 起始 0
    data = []
    while True:
        data.append(int(bits[k:k + 8], 2))
        k += 8
        if bits[k] == "1":
            break
        k += 1
    chk = 0
    for b in data[:-1]:
        chk ^= b
    if chk != data[-1]:
        return data, "檢查位元組不符，丟棄"
    return data, "OK"


def fmt(data):
    return " ".join(format(b, "08b") for b in data)


# ---------- 示範 ----------
def figure1():
    section("重建 NMRA S-9.2 Figure 1：機車 55、前進、第 6 階")
    tab = speed28_table()
    step = next(int(v.split()[1]) for k, v in tab.items() if v == "Step 6")
    data = baseline_speed(55, 1, step)
    bits = packet_bits(data, preamble=12)
    fig1 = "111111111111" + "0" + "00110111" + "0" + "01110100" + "0" + "01000011" + "1"
    print(f"  位址 55        = {data[0]:08b}")
    print(f"  指令 01DCSSSS  = {data[1]:08b}（D=1 前進，CSSSS={data[1] & 0x1F:05b} → {tab[data[1] & 0x1F]}）")
    print(f"  檢查 XOR       = {data[0] ^ data[1]:08b}")
    print(f"  本站產生：{bits}")
    print(f"  標準原圖：{fig1}")
    print(f"  → {'完全一致' if bits == fig1 else '不一致'}")


def timing():
    section("封包長度")
    idle = packet_bits([0xFF, 0x00], preamble=17)
    print(f"  閒置封包（17 個同步位元）：{idle.count('1')} 個 1、{idle.count('0')} 個 0，共 {duration(idle) / 1000:.2f}ms（RCN-211：約 6ms）")
    for name, data in (("短地址速度封包", baseline_speed(3, 1, 10)),
                       ("長地址 + 128 階", long_addr(1234) + [0b00111111, 0b10000000 | 60])):
        b = packet_bits(data, preamble=17)
        print(f"  {name}：{len(b)} 個位元，{duration(b) / 1000:.2f}ms")
    print("  S-9.2：同一個解碼器的兩個封包之間至少隔 5ms；主機要能每 30ms 至少送一個完整封包")


def extended():
    section("S-9.2.1 擴充格式")
    la = long_addr(1234)
    print(f"  長地址 1234 → {fmt(la)}（第一個位元組前兩位是 11，後 6 位是地址高位）")
    print(f"  長地址最大值：第一個位元組最大 231 = 11100111 → ({231 - 192} << 8) | 255 = {(231 - 192) * 256 + 255}")
    sp = [0b00111111, 0b10000000 | 60]
    print(f"  128 階速度：00111111 0 DSSSSSSS → {fmt(sp)}（D=1 前進，速度值 60；0 停車、1 緊急停車，所以有 126 階）")
    fg1 = 0b10000000 | (1 << 4) | 0b0001
    print(f"  功能群組一 100DDDDD：FL（CV29 位元 1 為 1 時）、F1 開 → {fg1:08b}")
    print(f"  完整封包：{len(la + sp) + 1} 個位元組（含檢查），XOR = {(la[0] ^ la[1] ^ sp[0] ^ sp[1]):08b}")


def decoder_demo():
    section("解碼器：只看過零點間隔")
    data = baseline_speed(55, 1, 6)
    bits = packet_bits(data, preamble=14)
    w = waveform(bits)
    got, st = decode(w)
    print(f"  正常波形 → {fmt(got)}（{st}）")
    inv = [(d, -v) for d, v in w]
    got, st = decode(inv)
    print(f"  整個反相（車子轉向放、或折返器翻轉極性）→ {fmt(got)}（{st}）")
    bad = list(bits)
    pos = 14 + 1 + 8 + 1 + 1  # 前導 14、起始 0、地址 8、分隔 0 之後，指令位元組的第 2 個位元
    bad[pos] = "1" if bad[pos] == "0" else "0"
    got, st = decode(waveform("".join(bad)))
    print(f"  指令位元組的第 2 個位元被干擾翻轉 → {fmt(got) if got else '-'}（{st}）")


def stretched():
    section("拉長的 0 位元（S-9.1 2.1）：只拉長一半")
    for first, second in ((100, 100), (100, 1000), (100, 9900)):
        dc = abs(first - second) / (first + second)
        print(f"  一半 {first}µs、另一半 {second}µs → 直流成分是峰值的 {dc:.0%}")
    print("  S-9.1：主機可以不支援；支援的話出廠要關閉。PM74 說明書也建議不要用，以免影響偵測")


if __name__ == "__main__":
    figure1()
    timing()
    extended()
    decoder_demo()
    stretched()
