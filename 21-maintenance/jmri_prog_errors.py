# -*- coding: utf-8 -*-
# 鐵道模型第 21 課：JMRI 5.16 的程式設定軌錯誤碼，以及 DCC-EX 回 -1、沒有回應時 JMRI 怎麼報。
# 不接硬體：用一個不會真的送出的假通訊物件接住 JMRI 要送給 DCC-EX 的指令，再手動餵回覆。
# 執行（JMRI 目錄下）：
#   java -Djava.awt.headless=true -Dpython.cachedir.skip=false -Dpython.cachedir=/tmp/jycache \
#        -cp "jmri.jar:lib/*" org.python.util.jython jmri_prog_errors.py
import time
import java.lang.System as System
import jmri
from jmri import ProgListener
from jmri.jmrix.dccpp import DCCppPacketizer, DCCppCommandStation, DCCppProgrammer, DCCppReply

print(u"JMRI %s" % jmri.Version.name())

class FakeTC(DCCppPacketizer):
    """接住要送出的指令，只印出來，不送到任何硬體。"""
    def sendDCCppMessage(self, msg, listener):
        print(u"  JMRI 送出：<%s>" % msg.toString())

cs = DCCppCommandStation()
cs.setStationType("DCC-EX"); cs.setVersion("5.6.6")  # 假裝連到 DCC-EX 5.6.6（本站第 12 課用的版本）
tc = FakeTC(cs)
prog = DCCppProgrammer(tc)

print(u"\n== 1. 每個錯誤位元，JMRI 顯示的文字（AbstractProgrammer.decodeErrorCode）")
for name in ["OK", "UnknownError", "NoLocoDetected", "ProgrammerBusy", "NotImplemented", "UserAborted",
             "NoAck", "ConfirmFailed", "FailedTimeout", "ProgrammingShort", "SequenceError", "CommError"]:
    code = getattr(ProgListener, name)
    print(u"  %-17s 0x%03X  %s" % (name, code, prog.decodeErrorCode(code)))

result = {}
class L(ProgListener):
    def programmingOpReply(self, value, status):
        result["value"], result["status"], result["t"] = value, status, time.time()

def read_cv(cv, reply, label):
    result.clear()
    print(u"\n== %s" % label)
    t0 = time.time()
    prog.readCV(str(cv), L())
    if reply is not None:
        print(u"  餵回覆：<%s>" % reply)
        prog.message(DCCppReply.parseDCCppReply(reply))
    while "status" not in result:
        time.sleep(0.5)
    st = result["status"]
    print(u"  %.1f 秒後結束：值 %d，狀態 0x%03X（%s）" % (result["t"] - t0, result["value"], st, prog.decodeErrorCode(st)))

print(u"\nDCC-EX 版本判斷：支援讀取起始值 = %s" % cs.isReadStartValSupported())
read_cv(8, "v 8 151", u"2. 讀 CV8，主機回 151（有解碼器、ACK 正常）")
read_cv(8, "v 8 -1", u"3. 讀 CV8，主機回 -1（沒收到 ACK：沒放車、車輪髒、解碼器被鎖）")
read_cv(8, None, u"4. 讀 CV8，主機完全沒回應（USB 斷線、主機當機）")
System.exit(0)
