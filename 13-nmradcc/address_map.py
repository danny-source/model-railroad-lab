#!/usr/bin/env python3
"""鐵道模型第 13 課：附件解碼器的地址。

1. 照 S-9.2.1 2.4.1 把「使用者地址」編成兩個位元組（Linear 與 Non-Linear 兩種慣例），
   和標準表 2.2 逐列比對。
2. 用 NmraDcc 2.0.17 原始碼的公式（NmraDcc.cpp）算出函式庫回報的板地址、輸出地址：
   BoardAddress  = (~byte2 & 0x70) << 2 | (byte1 & 0x3F)
   OutputAddress = ((BoardAddress - 1) << 2 | 配對索引) + 1，以 uint16_t 傳給回呼
只用標準庫，Python 3.8 以上。
"""


def linear(user):
    return (user + 3) % 2048


def nonlinear(user):
    """表 2.2 的 Non-Linear：A7..A2 繞回 0 時，A10..A8 不進位，也就是比 Linear 少 256。"""
    a = user + 3
    if (a >> 2) & 0x3F == 0:
        a -= 256
    return a


def encode(a, d=None, r=None):
    b1 = "10" + format((a >> 2) & 0x3F, "06b")
    b2 = "1" + format(~(a >> 8) & 7, "03b") + "D" + format(a & 3, "02b") + "R"
    return b1, b2


def nmradcc(a):
    b1 = 0x80 | ((a >> 2) & 0x3F)
    b2 = 0x80 | ((~(a >> 8) & 7) << 4) | ((a & 3) << 1)
    board = ((~b2 & 0x70) << 2) | (b1 & 0x3F)
    out = (((board - 1) << 2) | ((b2 & 0b110) >> 1)) + 1
    return board, out & 0xFFFF


TABLE = {  # S-9.2.1 表 2.2 節錄：使用者地址: (Linear byte1, byte2, A), (Non-Linear byte1, byte2, A)
    1: (("10000001", "1111D00R", 4), ("10000001", "1111D00R", 4)),
    252: (("10111111", "1111D11R", 255), ("10111111", "1111D11R", 255)),
    253: (("10000000", "1110D00R", 256), ("10000000", "1111D00R", 0)),
    256: (("10000000", "1110D11R", 259), ("10000000", "1111D11R", 3)),
    257: (("10000001", "1110D00R", 260), ("10000001", "1110D00R", 260)),
    509: (("10000000", "1101D00R", 512), ("10000000", "1110D00R", 256)),
    2044: (("10111111", "1000D11R", 2047), ("10111111", "1000D11R", 2047)),
    2045: (("10000000", "1111D00R", 0), ("10000000", "1000D00R", 1789)),
    2048: (("10000000", "1111D11R", 3), ("10000000", "1000D11R", 1792)),
}

print("== S-9.2.1 表 2.2：本程式的編碼 vs. 標準原表")
bad = 0
for u, (lin, non) in TABLE.items():
    for name, fn, ref in (("Linear", linear, lin), ("Non-Linear", nonlinear, non)):
        a = fn(u)
        got = encode(a)
        ok = got == ref[:2]
        bad += not ok
        note = "" if a == ref[2] else f"；標準表的 A 欄寫 {ref[2]}"
        print(f"  {u:4} {name:10} → {got[0]} {got[1]}  A={a:4}  位元組{'一致' if ok else '不一致'}{note}")
print(f"  位元組不一致：{bad} 列")

print("\n== 同一個封包，NmraDcc 回報的地址（輸出地址模式）")
for u in (1, 2, 4, 5, 252, 253, 2044, 2045, 2046, 2047, 2048):
    a = linear(u)
    board, out = nmradcc(a)
    print(f"  使用者地址 {u:4}（Linear，A={a:4}）→ 板地址 {board:3}、輸出地址 {out}")
print("  A=0～3（板地址 0）算出 -3～0，以 uint16_t 傳出就變成 65533～65535、0")
