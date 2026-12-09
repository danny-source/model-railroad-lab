# SPDX-License-Identifier: GPL-3.0-only
# 檔中 SCRIPT 是 DCC-EX 文件（GitHub DCC-EX/dcc-ex.github.io，GPL-3.0）範例腳本的改寫，本檔沿用同一授權
"""鐵道模型第 20 課：用 Python 模擬 DCC-EX EXRAIL 的區間預約（RESERVE／FREE）。

腳本照抄 DCC-EX 官方文件的兩列車範例（同目錄 myAutomation.h），指令的行為照 DCC-EX v5.6.6-Prod
EXRAIL2.cpp 的寫法：
  RESERVE  區間已被佔：把車設成速度 1（緊急停車），500 ms 後再試；沒被佔：佔下來，往下走
  AT       感應器沒觸發就 50 ms 後再看
  AFTER    先 AT，然後要感應器連續 500 ms 沒觸發才往下走
  DELAYRANDOM(a,b)  先等 a ms，再等 (隨機 0..(b-a)/100-1)×100 ms
簡化：火車沒有加減速；速度 1 級 = 每秒 0.5 公分；每 10 ms 讓每個任務跑到下一個等待點。
這是模擬，不是實機。
"""
import random
import sys

DT = 0.01
L = 30                       # 車長（公分）
T1X, T2X = 75, 225           # 道岔位置
SENS = {41: ("main", 10), 43: ("lower", 90), 46: ("upper", 90),
        44: ("lower", 210), 45: ("upper", 210), 42: ("main", 290)}

SEQ = {
    12: [("DELAYMS", 10000), ("RANDWAIT", 100), ("RESERVE", 2), ("CLOSE", 1), ("FWD", 30),
         ("AT", 43), ("AFTER", 43, 500), ("FREE", 1), ("AT", 44), ("FOLLOW", 23)],
    23: [("RESERVE", 3), ("CLOSE", 2), ("FWD", 20), ("AT", 42), ("SPEED", 0), ("FREE", 2),
         ("DELAYMS", 15000), ("FOLLOW", 34)],
    34: [("RESERVE", 4), ("THROW", 2), ("REV", 20), ("AT", 45), ("AFTER", 45, 500), ("FREE", 3),
         ("AT", 46), ("FOLLOW", 41)],
    41: [("RESERVE", 1), ("THROW", 1), ("REV", 20), ("AT", 41), ("SPEED", 0), ("FREE", 4), ("FOLLOW", 12)],
}


class Train:
    def __init__(self, cab, x, track):
        self.cab, self.x, self.track, self.speed, self.fwd = cab, x, track, 0, True

    def body(self):                       # 車身佔的範圍（車頭在行進方向）
        return (self.x - L, self.x) if self.fwd else (self.x, self.x + L)


class Sim:
    def __init__(self, trains, startup, seed=1):
        self.t, self.rng = 0.0, random.Random(seed)
        self.trains = {tr.cab: tr for tr in trains}
        self.flags, self.turnout = set(), {1: "closed", 2: "closed"}
        self.owner = {}              # 誰預約的：EXRAIL 只有旗標，這個只給畫圖用
        self.tasks, self.log, self.waits, self.crash = [], [], 0, None
        for op in startup:
            if op[0] == "RESERVE":
                self.flags.add(op[1])
            elif op[0] == "SENDLOCO":
                self.tasks.append({"cab": op[1], "seq": op[2], "pc": 0, "until": 0.0, "after": 0.0, "blocked": None})
        self.say(None, "開機：預約區間 " + "、".join(f"B{b}" for b in sorted(self.flags)))

    def say(self, cab, msg):
        self.log.append(f"[{self.t:7.2f}s] " + (f"{cab:>2} 號車 " if cab else "        ") + msg)

    def sensor(self, sid):
        trk, sx = SENS[sid]
        return any(tr.track == trk and tr.body()[0] <= sx <= tr.body()[1] for tr in self.trains.values())

    def step_task(self, k):
        tr = self.trains[k["cab"]]
        for _ in range(50):
            if self.t < k["until"]:
                return
            op = SEQ[k["seq"]][k["pc"]]
            name = op[0]
            if name == "DELAYMS":
                k["until"] = self.t + op[1] / 1000
            elif name == "RANDWAIT":
                k["until"] = self.t + self.rng.randrange(op[1]) * 0.1
            elif name == "RESERVE":
                if op[1] in self.flags:
                    if k["blocked"] != op[1]:
                        self.waits += 1
                        self.say(tr.cab, f"RESERVE(B{op[1]}) 失敗：B{op[1]} 已被預約 → 速度 1（緊急停車），每 500 ms 重試")
                        k["blocked"] = op[1]
                    tr.speed = 1
                    k["until"] = self.t + 0.5
                    return
                self.flags.add(op[1])
                self.owner[op[1]] = tr.cab
                self.say(tr.cab, f"RESERVE(B{op[1]}) 成功" + ("（等了之後）" if k["blocked"] else ""))
                k["blocked"] = None
            elif name == "FREE":
                self.flags.discard(op[1])
                self.owner.pop(op[1], None)
                self.say(tr.cab, f"FREE(B{op[1]})")
            elif name in ("CLOSE", "THROW"):
                self.turnout[op[1]] = "closed" if name == "CLOSE" else "thrown"
            elif name in ("FWD", "REV"):
                tr.speed, tr.fwd = op[1], name == "FWD"
                self.say(tr.cab, f"{name}({op[1]})，位置 {tr.x:.0f} 公分")
            elif name == "SPEED":
                tr.speed = op[1]
                self.say(tr.cab, f"STOP，位置 {tr.x:.0f} 公分")
            elif name == "AT":
                if not self.sensor(op[1]):
                    k["until"] = self.t + 0.05
                    return
                self.say(tr.cab, f"AT({op[1]}) 感應器觸發")
            elif name == "AFTER":
                if self.sensor(op[1]):
                    k["after"] = self.t
                    k["until"] = self.t + 0.05
                    return
                if self.t - k["after"] < op[2] / 1000:
                    return
                self.say(tr.cab, f"AFTER({op[1]}) 車尾離開感應器 500 ms")
            elif name == "FOLLOW":
                k["seq"], k["pc"] = op[1], 0
                self.say(tr.cab, f"FOLLOW({op[1]})")
                continue
            k["pc"] += 1

    def move(self):
        for tr in self.trains.values():
            v = 0 if tr.speed <= 1 else tr.speed * 0.5
            old = tr.x
            tr.x += v * DT if tr.fwd else -v * DT
            if tr.fwd and old < T1X <= tr.x:
                tr.track = "lower" if self.turnout[1] == "closed" else "upper"
            if tr.fwd and old < T2X <= tr.x:
                tr.track = "main"
            if not tr.fwd and old > T2X >= tr.x:
                tr.track = "upper" if self.turnout[2] == "thrown" else "lower"
            if not tr.fwd and old > T1X >= tr.x:
                tr.track = "main"
        ts = list(self.trains.values())
        for i in range(len(ts)):
            for j in range(i + 1, len(ts)):
                a, b = ts[i], ts[j]
                if a.track == b.track and a.body()[0] < b.body()[1] and b.body()[0] < a.body()[1] and not self.crash:
                    self.crash = f"{a.cab} 號車和 {b.cab} 號車相撞"
                    self.say(None, "!!! " + self.crash)

    def run(self, seconds):
        while self.t < seconds:
            for k in self.tasks:
                self.step_task(k)
            self.move()
            self.t = round(self.t + DT, 2)
        return self


def report(title, sim, seconds, show=999):
    print(f"\n===== {title}（模擬 {seconds} 秒）=====")
    for line in sim.log[:show]:
        print(line)
    if len(sim.log) > show:
        print(f"…（共 {len(sim.log)} 行，省略後面 {len(sim.log) - show} 行）")
    moving = [tr.cab for tr in sim.trains.values() if tr.speed > 1]
    stops = {k["cab"]: f"B{k['blocked']}" for k in sim.tasks if k["blocked"]}
    print(f"結果：RESERVE 失敗而停車 {sim.waits} 次；相撞：{sim.crash or '無'}；結束時在等的車：{stops or '無'}；行駛中：{moving or '無'}")


if __name__ == "__main__":
    # A. 官方範例：兩列車
    a = Sim([Train(3, 10, "main"), Train(17, 290, "main")],
            [("RESERVE", 1), ("RESERVE", 3), ("SENDLOCO", 3, 12), ("SENDLOCO", 17, 34)]).run(200)
    report("A. 官方範例：3 號車在 B1、17 號車在 B3", a, 200)
    # B. 自己加的第三列車：5 號車停在 B4 往西
    b = Sim([Train(3, 10, "main"), Train(17, 290, "main"), Train(5, 90, "upper")],
            [("RESERVE", 1), ("RESERVE", 3), ("RESERVE", 4),
             ("SENDLOCO", 3, 12), ("SENDLOCO", 17, 34), ("SENDLOCO", 5, 41)]).run(1800)
    report("B. 三列車（官方說最多三列）：多一列 5 號車在 B4", b, 1800, show=40)
    # C. 四列車：每個區間都有車
    c = Sim([Train(3, 10, "main"), Train(8, 200, "lower"), Train(17, 290, "main"), Train(5, 90, "upper")],
            [("RESERVE", 1), ("RESERVE", 2), ("RESERVE", 3), ("RESERVE", 4),
             ("SENDLOCO", 3, 12), ("SENDLOCO", 8, 23), ("SENDLOCO", 17, 34), ("SENDLOCO", 5, 41)]).run(600)
    report("C. 四列車：四個區間全部有車", c, 600)
