"""鐵道模型第 21 課：從讀出來的 CV 判斷「這台車到底聽哪個地址」。

規則出處：
  NMRA S-9.2.2（2012-07）CV1、CV15/16、CV17/18、CV19、CV21/22、CV29
  NMRA S-9.2.1（2025-01-24）2.3.1.4 重聯控制：重聯啟用時，解碼器不理會送到自己地址的速度與方向指令
  RCN-225（2025-07-27）CV19/CV20 的 14 位元重聯地址、CV15/16 解碼器鎖、CV1 = 0 的處理
用法：python3 address_doctor.py
"""


def diagnose(cv):
    out = []
    cv29 = cv.get(29, 6)
    long_mode = bool(cv29 & 0x20)

    # 1. 平常的地址
    if long_mode:
        c17, c18 = cv.get(17, 192), cv.get(18, 0)
        if not 0xC0 <= c17 <= 0xE7:
            out.append(f"CV29 位元 5 = 1（用長地址），但 CV17 = {c17} 不在 192–231，長地址無效")
            own = None
        else:
            own = (c17 - 192) * 256 + c18
            out.append(f"用長地址 {own}（CV17 = {c17}、CV18 = {c18}）；CV1 = {cv.get(1, 3)} 這時不會被理會")
    else:
        c1 = cv.get(1, 3)
        if c1 == 0 or c1 > 127:
            out.append(f"CV1 = {c1}，又沒開長地址：RCN-225：DCC 協定被關掉，但程式設定軌照樣能讀寫（S-9.2.2：CV1 = 0 時改用 CV12 指定的電源）")
            own = None
        else:
            own = c1
            out.append(f"用短地址 {own}（CV1）")

    # 2. 重聯地址
    c19, c20 = cv.get(19, 0), cv.get(20, 0)
    consist = c19 & 0x7F if c20 == 0 else (c20 & 0x7F) * 100 + (c19 & 0x7F) % 100
    if c20 and consist > 10239:
        consist = 0
    if consist:
        rev = "，方向和重聯相反" if c19 & 0x80 else ""
        out.append(f"重聯啟用：速度和方向只聽重聯地址 {consist}{rev}；送到 {own} 的速度指令會被忽略")
        f_cons = [f"F{i + 1}" for i in range(8) if cv.get(21, 0) >> i & 1]
        if cv.get(22, 0) & 1:
            f_cons.insert(0, "F0")
        if f_cons:
            out.append("  這些功能改聽重聯地址：" + "、".join(f_cons))
        else:
            out.append(f"  CV21、CV22 都是 0：燈和其他功能仍聽 {own}，所以會出現「燈會亮、車不會動」")

    # 3. 其他會讓人以為壞掉的設定
    if cv29 & 0x01:
        out.append("CV29 位元 0 = 1：前進後退對調（燈也跟著對調）")
    if cv29 & 0x04:
        out.append("CV29 位元 2 = 1：允許電源轉換（CV12 指定的替代電源，例如類比直流）")
    else:
        out.append("CV29 位元 2 = 0：只吃 DCC，放到類比直流軌道上不會動")

    # 4. 解碼器鎖
    if 15 in cv and 16 in cv and cv[15] != cv[16]:
        out.append(f"CV15 = {cv[15]}、CV16 = {cv[16]} 不同：解碼器鎖住，寫入會被忽略、程式設定軌讀不到 ACK；"
                   "先寫 CV15 = CV16（RCN-225：CV15 任何時候都能寫）")
    return own, consist, out


CASES = [
    ("A. 出廠值", {1: 3, 29: 6}),
    ("B. 設過長地址 1234，手控器還在叫 3", {1: 3, 17: 196, 18: 210, 29: 38}),
    ("C. 上次重聯沒解除：CV19 = 10", {1: 3, 19: 10, 21: 0, 22: 0, 29: 6}),
    ("D. 重聯沒解除，但 F0 也交給重聯", {1: 3, 19: 10 | 0x80, 21: 0, 22: 1, 29: 6}),
    ("E. RCN-225 的 14 位元重聯：CV20 = 12、CV19 = 34", {1: 3, 19: 34, 20: 12, 29: 6}),
    ("F. 前後顛倒、只吃 DCC", {1: 3, 29: 3}),
    ("G. 雙解碼器車，CV15 被清成 0", {1: 3, 15: 0, 16: 2, 29: 6}),
    ("H. 長地址模式但 CV17 是 0", {1: 3, 17: 0, 18: 50, 29: 38}),
]

if __name__ == "__main__":
    for title, cvs in CASES:
        print(f"== {title}")
        print("   CV：" + "、".join(f"CV{k}={v}" for k, v in sorted(cvs.items())))
        own, consist, lines = diagnose(cvs)
        for line in lines:
            print("   " + line)
        print()
