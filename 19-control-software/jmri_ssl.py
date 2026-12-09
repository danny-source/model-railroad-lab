# -*- coding: utf-8 -*-
"""鐵道模型第 19 課：在 JMRI 5.16 裡用 Simple Signal Logic（BlockBossLogic）驅動五個號誌，
重跑第 18 課 signals.py 的自動閉塞情境，看 JMRI 算出來的燈色是不是一樣。

只用 JMRI 的內部（Internal）偵測器和虛擬號誌頭，不接任何硬體。
執行（JMRI 安裝目錄下，Java 21）：
  java -Djava.awt.headless=true -Dpython.cachedir.skip=false -Dpython.cachedir=/tmp/jycache \
       -cp "jmri.jar:lib/*" org.python.util.jython jmri_ssl.py
"""
import time
import jmri
from jmri import InstanceManager, Sensor, SignalHead
from jmri.implementation import VirtualSignalHead
from jmri.jmrit.blockboss import BlockBossLogic

N = 5
NAME = {SignalHead.RED: u"紅", SignalHead.YELLOW: u"黃", SignalHead.FLASHYELLOW: u"閃黃",
        SignalHead.GREEN: u"綠", SignalHead.DARK: u"暗", SignalHead.FLASHRED: u"閃紅"}

sm = InstanceManager.sensorManagerInstance()
hm = InstanceManager.getDefault(jmri.SignalHeadManager)
sensors = [sm.provideSensor("IS%d" % (i + 1)) for i in range(N)]
heads = []
for i in range(N):
    h = VirtualSignalHead("IH%d" % (i + 1), "S%d" % (i + 1))
    hm.register(h)
    heads.append(h)


def build(flash):
    """每個號誌頭一個 SSL：保護自己這段的偵測器，看下一個號誌頭（最後一個不設）。"""
    logics = []
    for i in range(N):
        b = BlockBossLogic("IH%d" % (i + 1))
        b.setMode(BlockBossLogic.SINGLEBLOCK)
        b.setSensor1("IS%d" % (i + 1))
        if i < N - 1:
            b.setWatchedSignal1("IH%d" % (i + 2), flash)
        b.start()
        logics.append(b)
    return logics


def settle():
    time.sleep(1.0)  # SSL 在背景執行緒重算，等連鎖更新做完


def show(title, occ):
    for s, o in zip(sensors, occ):
        s.setKnownState(Sensor.UNKNOWN if o is None else (Sensor.ACTIVE if o else Sensor.INACTIVE))
    settle()
    cells = u"".join(u"?" if o is None else (u"■" if o else u"□") for o in occ)
    line = u"  %s 區段 %s  號誌 %s" % (title.ljust(12), cells,
                                       u" ".join(u"S%d%s" % (i + 1, NAME[h.getAppearance()]) for i, h in enumerate(heads)))
    print(line.encode("utf-8"))


print((u"JMRI %s，Simple Signal Logic（BlockBossLogic，SINGLEBLOCK 模式）" % jmri.Version.name()).encode("utf-8"))

print(u"\n== 三顯示：列車從左往右開".encode("utf-8"))
logics = build(False)
for pos in range(N):
    show(u"車在第 %d 段" % (pos + 1), [i == pos for i in range(N)])
show(u"跨在 3、4 段", [False, False, True, True, False])
show(u"全部沒車", [False] * N)

print(u"\n== 狀態不明（Sensor UNKNOWN）".encode("utf-8"))
show(u"第 3 段不明", [False, False, None, False, False])

for b in logics:
    b.stop()
print(u"\n== 四顯示（setWatchedSignal1 的 useFlash = true）".encode("utf-8"))
logics = build(True)
show(u"車在第 5 段", [False, False, False, False, True])
show(u"車在第 3 段", [False, False, True, False, False])

from java.lang import System
System.exit(0)  # JMRI 還有非背景執行緒，要明確結束
