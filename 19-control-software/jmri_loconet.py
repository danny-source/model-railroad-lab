# -*- coding: utf-8 -*-
# 鐵道模型第 19 課：JMRI 5.16 扳 LocoNet 道岔時送出哪些位元組、怎麼解讀感測器訊息。
# 不接主機：用一個只記錄訊息的「傳輸控制器」代替 LocoNet 介面。
# 執行（JMRI 目錄下）：
#   java -Djava.awt.headless=true -Dpython.cachedir.skip=false -Dpython.cachedir=/tmp/jycache \
#        -cp "jmri.jar:lib/*" org.python.util.jython jmri_loconet.py
import time
import java.lang.System as System
import jmri
from jmri.jmrix.loconet import LnTrafficController, LnTurnout, LnSensor, LocoNetMessage, LnSensorAddress

T0 = [None]
SENT = []


class Recorder(LnTrafficController):
    """把 JMRI 要送上 LocoNet 的訊息記下來，順便補上檢查碼。"""
    def status(self):
        return True

    def isXmtBusy(self):
        return False

    def sendLocoNetMessage(self, m):
        m.setParity()
        ms = int((time.time() - T0[0]) * 1000)
        SENT.append((ms, " ".join("%02X" % m.getElement(i) for i in range(m.getNumDataElements())), m.checkParity()))


def hexs(m):
    return " ".join("%02X" % m.getElement(i) for i in range(m.getNumDataElements()))


rec = Recorder()

print(u"== JMRI %s 扳道岔 LT292（LocoNet 位址欄 = 編號 - 1 = 291 = 0x123）==" % jmri.Version.name())
t = LnTurnout("L", 292, rec)
for want, name in ((jmri.Turnout.CLOSED, u"CLOSED（直線）"), (jmri.Turnout.THROWN, u"THROWN（分歧）")):
    del SENT[:]
    T0[0] = time.time()
    t.setCommandedState(want)
    time.sleep(0.6)   # 等 JMRI 自己排程的第二筆訊息
    print(u"指令 %s：" % name)
    for ms, h, ok in SENT:
        print(u"  約 %4d ms 送出 %s   檢查碼 %s" % (ms, h, "OK" if ok else u"錯"))

print("")
print(u"== 第 16 課那筆 OPC_INPUT_REP：B2 23 72 1C ==")
m = LocoNetMessage([0xB2, 0x23, 0x72, 0x1C])
print(u"檢查碼：%s" % ("OK" if m.checkParity() else u"錯"))
a = LnSensorAddress(0x23, 0x72, "L")
print(u"JMRI 的感測器名稱：%s" % a.getNumericAddress())
s = LnSensor(a.getNumericAddress(), rec, "L")
print(u"收到前：%s" % s.describeState(s.getKnownState()))
s.messageFromManager(m)
print(u"收到後：%s" % s.describeState(s.getKnownState()))
m2 = LocoNetMessage([0xB2, 0x23, 0x62, 0x00]); m2.setParity()
s.messageFromManager(m2)
print(u"再收到 %s（L 位元 = 0）：%s" % (hexs(m2), s.describeState(s.getKnownState())))

System.exit(0)
