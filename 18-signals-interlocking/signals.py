"""鐵道模型第 18 課：自動閉塞號誌、聯鎖、號誌封包。

規則出處：
- 自動閉塞（ABS）：JMRI Simple Signal Logic 說明（區段有車或道岔不對 → 紅；下一個號誌紅 → 黃；
  勾選「閃黃」時下一個號誌黃 → 閃黃）。
- 偵測器狀態不明當成有車：49 CFR 236.205(d)（軌道繼電器失磁或控制電路斷電時顯示最嚴格的現示）。
- 進路鎖定、接近鎖定：49 CFR 236.760、236.767 的定義。
- 號誌封包：NMRA S-9.2.1（2025-01-24）2.4.2；Digitrax SE74 說明書；DCC-EX 5.6.6 DCC.cpp。
標「示範值」的是本站自己挑的數字。
執行：python3 signals.py
"""

RED, YEL, FYEL, GRN = "紅", "黃", "閃黃", "綠"


def section(t):
    print(f"\n== {t}")


# ---------------------------------------------------------------- 1. 自動閉塞
def abs_aspects(occupied, four_aspect=False):
    """occupied[i] 是第 i 段的狀態：True 有車、False 沒車、None 偵測器故障。
    號誌 i 設在第 i 段入口，保護第 i 段；下一個號誌是 i+1。從最遠的號誌往回算。"""
    n = len(occupied)
    asp = [None] * n
    for i in range(n - 1, -1, -1):
        if occupied[i] is not False:          # 有車或狀態不明都當成有車
            asp[i] = RED
        elif i == n - 1:
            asp[i] = GRN                      # 最後一個號誌：前方沒有下一個號誌，示範時當成綠
        elif asp[i + 1] == RED:
            asp[i] = YEL
        elif four_aspect and asp[i + 1] == YEL:
            asp[i] = FYEL
        else:
            asp[i] = GRN
    return asp


def show_abs(title, occ, four=False):
    asp = abs_aspects(occ, four)
    cells = "".join("■" if o is True else ("?" if o is None else "□") for o in occ)
    print(f"  {title:14s} 區段 {cells}  號誌 " + " ".join(f"S{i + 1}{a}" for i, a in enumerate(asp)))


section("自動閉塞：列車從左往右開，五個區段（■有車 □沒車）")
for pos in range(5):
    occ = [i == pos for i in range(5)]
    show_abs(f"車在第 {pos + 1} 段", occ)
show_abs("跨在 3、4 段", [False, False, True, True, False])

section("四顯示（勾選閃黃）：多一段預告")
show_abs("車在第 5 段", [False, False, False, False, True], four=True)

section("偵測器故障：狀態不明當成有車（49 CFR 236.205(d)）")
show_abs("第 3 段不明", [False, False, None, False, False])


# ---------------------------------------------------------------- 2. 聯鎖
class Interlocking:
    """一個單線進站：西邊單線（W），道岔 1 分成 1 股（主線）和 2 股（側線）。
    號誌 1 在西邊往東進站；號誌 2、3 在 1、2 股往西出站。"""

    ROUTES = {
        "1→1股": dict(signal=1, turnout="定位", sections=["W", "P1", "T1"]),
        "1→2股": dict(signal=1, turnout="反位", sections=["W", "P1", "T2"]),
        "2→西": dict(signal=2, turnout="定位", sections=["T1", "P1", "W"]),
        "3→西": dict(signal=3, turnout="反位", sections=["T2", "P1", "W"]),
    }
    APPROACH_TIME = 30  # 示範值：接近鎖定的等待秒數

    def __init__(self):
        self.turnout = "定位"
        self.locked = {}            # 區段 → 鎖住它的進路
        self.signals = {1: RED, 2: RED, 3: RED}
        self.occupied = set()
        self.timer = None

    def log(self, msg):
        print(f"  {msg}")

    def request(self, name):
        r = self.ROUTES[name]
        busy = [s for s in r["sections"] if s in self.locked]
        if busy:
            self.log(f"排 {name}：拒絕，{'、'.join(busy)} 已被 {self.locked[busy[0]]} 鎖住")
            return False
        occ = [s for s in r["sections"] if s in self.occupied]
        if occ:
            self.log(f"排 {name}：拒絕，{'、'.join(occ)} 有車")
            return False
        self.turnout = r["turnout"]
        for s in r["sections"]:
            self.locked[s] = name
        self.signals[r["signal"]] = GRN
        self.log(f"排 {name}：道岔扳到{self.turnout}並鎖住，鎖住 {'、'.join(r['sections'])}，號誌 {r['signal']} 綠")
        return True

    def throw(self, pos):
        if "P1" in self.locked:
            self.log(f"扳道岔到{pos}：拒絕，道岔在 {self.locked['P1']} 的進路裡")
            return
        self.turnout = pos
        self.log(f"扳道岔到{pos}：可以")

    def cancel(self, name, approaching):
        r = self.ROUTES[name]
        self.signals[r["signal"]] = RED
        if approaching:
            self.timer = self.APPROACH_TIME
            self.log(f"取消 {name}，有車接近：號誌 {r['signal']} 立刻變紅，進路還要鎖 {self.timer} 秒（接近鎖定）")
        else:
            self._release(name)
            self.log(f"取消 {name}，沒有車接近：號誌 {r['signal']} 變紅，進路馬上解鎖")

    def tick(self, seconds, name):
        if self.timer is not None:
            self.timer -= seconds
            if self.timer <= 0:
                self.timer = None
                self._release(name)
                self.log(f"過了 {seconds} 秒：時間到，{name} 解鎖")
            else:
                self.log(f"過了 {seconds} 秒：還剩 {self.timer} 秒，進路仍鎖住")

    def _release(self, name):
        for s in [s for s, v in self.locked.items() if v == name]:
            del self.locked[s]

    def train(self, name, enter=None, leave=None):
        r = self.ROUTES[name]
        if enter:
            self.occupied.add(enter)
            if enter == r["sections"][0]:
                self.signals[r["signal"]] = RED
                self.log(f"列車進入 {enter}：號誌 {r['signal']} 變紅，進路鎖定開始（進路鎖定）")
            else:
                self.log(f"列車進入 {enter}")
        if leave:
            self.occupied.discard(leave)
            if self.locked.get(leave) == name:
                del self.locked[leave]
                left = [s for s, v in self.locked.items() if v == name]
                self.log(f"列車離開 {leave}：這段解鎖，" + (f"還鎖著 {'、'.join(left)}" if left else "進路全部解鎖"))


section("聯鎖：排進路、衝突、扳道岔")
il = Interlocking()
il.request("1→1股")
il.request("3→西")
il.request("2→西")
il.throw("反位")

section("接近鎖定：已經開放的號誌被取消")
il.cancel("1→1股", approaching=True)
il.throw("反位")
il.tick(10, "1→1股")
il.tick(20, "1→1股")
il.throw("反位")
il.throw("定位")

section("進路鎖定：列車一段一段通過，一段一段解鎖")
il.request("1→1股")
il.train("1→1股", enter="W")
il.throw("反位")
il.train("1→1股", enter="P1", leave="W")
il.train("1→1股", enter="T1", leave="P1")
il.throw("反位")
il.train("1→1股", leave="T1")


# ---------------------------------------------------------------- 3. 號誌封包
def ext_accessory(user_addr, aspect):
    """S-9.2.1 2.4.2：{preamble} 0 10AAAAAA 0 0ĀĀĀ0AA1 0 XXXXXXXX 0 EEEEEEEE 1。
    使用者地址 1 對到封包裡的 A=4（和基本附件封包同樣的慣例）。"""
    a = user_addr + 3
    b1 = 0x80 | ((a >> 2) & 0x3F)
    b2 = 0x01 | (((~(a >> 8)) & 0x07) << 4) | ((a & 0x03) << 1)
    b3 = aspect & 0xFF
    return [b1, b2, b3, b1 ^ b2 ^ b3]


section("擴充附件封包（號誌）：S-9.2.1 2.4.2")
for addr, asp in ((1, 0), (1, 1), (1, 31), (1, 200), (2044, 0)):
    pk = ext_accessory(addr, asp)
    note = "絕對停止" if asp == 0 else "意義由號誌系統決定"
    print(f"  地址 {addr:4d}、現示值 {asp:3d}（{note}）：" + " ".join(f"{b:02X}" for b in pk))
pk = ext_accessory(1, 0)
print(f"  規格寫的地址 1：10000001 01110001 → 程式算出 {pk[0]:08b} {pk[1]:08b}："
      + ("一致" if pk[:2] == [0b10000001, 0b01110001] else "不一致"))
print("  DCC-EX 5.6.6 的 setExtendedAccessory() 引用 2012 年版，只接受 0–31：")
for v in (0, 31, 32, 200):
    print(f"    現示值 {v:3d} → {'送出' if v == (v & 0x1F) else '拒絕（return false）'}")

section("Digitrax SE74（出廠預設 SW 控制模式）：每個號誌頭用兩個道岔地址")
base = 253
for head in range(1, 5):
    sw = base + 4 + (head - 1) * 2
    print(f"  號誌頭 {head}：SW{sw} C=綠、T=紅；SW{sw + 1} T=黃、C=閃黃")
