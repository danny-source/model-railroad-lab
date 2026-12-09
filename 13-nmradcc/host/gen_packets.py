"""照 S-9.2.1 產生測試封包，一行一個，餵給 nmradcc_host。"""


def bits(data, pre=14):
    c = 0
    for x in data:
        c ^= x
    s = "1" * pre
    for x in data + [c]:
        s += "0" + format(x, "08b")
    return s + "1"


def acc(user, d=1, r=1):
    """Linear 慣例：使用者地址 1 → A10..A0 = 4。"""
    a = (user + 3) % 2048
    b1 = 0x80 | ((a >> 2) & 0x3F)
    b2 = 0x80 | ((~(a >> 8) & 7) << 4) | (d << 3) | ((a & 3) << 1) | r
    return [b1, b2]


rows = []
for u in (1, 2, 4, 5, 100, 2044, 2045, 2048):
    rows.append((f"使用者地址 {u}（A10..A0 = {(u + 3) % 2048}）", bits(acc(u)), 58, 100, 0))
rows.append(("使用者地址 5、整個波形反相", bits(acc(5)), 58, 100, 1))
rows.append(("使用者地址 5、DCC-EX 的 0 位元（116µs）", bits(acc(5)), 58, 116, 0))
bad = list(bits(acc(5)))
bad[14 + 1 + 8 + 1 + 5] = "1" if bad[29] == "0" else "0"
rows.append(("使用者地址 5、一個位元被干擾翻轉", "".join(bad), 58, 100, 0))
rows.append(("使用者地址 5、1 的半位元拉長到 76µs", bits(acc(5)), 76, 100, 0))
rows.append(("MODE", "", 0, 0, 0))
rows.append(("S-9.2 Figure 1：機車 55、前進、28 階第 6 階", bits([0x37, 0x74], 12), 58, 100, 0))
rows.append(("長地址 1234、128 階、前進、速度值 60", bits([0xC4, 0xD2, 0x3F, 0x80 | 60]), 58, 100, 0))
rows.append(("短地址 3、128 階、速度位元組 U0000000（DCC：停車）", bits([3, 0x3F, 0x80]), 58, 100, 0))
rows.append(("短地址 3、128 階、速度位元組 U0000001（DCC：緊急停車）", bits([3, 0x3F, 0x81]), 58, 100, 0))
for r in rows:
    print("|".join(str(x) for x in r))
