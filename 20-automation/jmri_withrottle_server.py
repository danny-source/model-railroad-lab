# -*- coding: utf-8 -*-
# 鐵道模型第 20 課：在 JMRI 5.16 裡啟動 WiThrottle 伺服器（不開圖形介面、不接硬體）。
# 節流器用 JMRI 內部連線的除錯節流器（DebugThrottle），速度變化印在畫面上。
# 執行（JMRI 目錄下）：
#   java -Djava.awt.headless=true -Dpython.cachedir.skip=false -Dpython.cachedir=/tmp/jycache \
#        -cp "jmri.jar:lib/*" org.python.util.jython jmri_withrottle_server.py 秒數 [gui]
# 加 gui（並拿掉 -Djava.awt.headless=true、設好 DISPLAY）會改開 JMRI 的 WiThrottle 視窗，用來截圖
import sys, time
import java.lang.System as System
import jmri
from jmri import InstanceManager
from jmri.jmrix.internal import InternalSystemConnectionMemo
from jmri.jmrit.withrottle import WiThrottlePreferences, FacelessServer

RUN = int(sys.argv[1]) if len(sys.argv) > 1 else 60
T0 = time.time()

from jmri.jmrix.debugthrottle import DebugThrottleManager
memo = InternalSystemConnectionMemo()
memo.configureManagers()
tm = DebugThrottleManager(memo)          # 不接硬體的節流器
InstanceManager.setThrottleManager(tm)
print(u"JMRI %s，節流器管理員：%s" % (jmri.Version.name(), tm.getClass().getSimpleName()))

# 沒有圖形介面時，機車清單（Roster）的設定管理員不會自動建立，WiThrottle 連線時要用
from jmri.jmrit.roster import RosterConfigManager
InstanceManager.setDefault(RosterConfigManager, RosterConfigManager())

prefs = InstanceManager.getDefault(WiThrottlePreferences)
prefs.setUseEStop(True)
prefs.setEStopDelay(10)
print(u"WiThrottle 埠 %d，心跳逾時 %d 秒" % (prefs.getPort(), prefs.getEStopDelay()))

# 第 3 號車的速度變化（JMRI 收到手機指令或心跳逾時時都會變）
class Watch(jmri.ThrottleListener):
    def notifyThrottleFound(self, t):
        def ch(e):
            if e.getPropertyName() in ("SpeedSetting", "IsForward"):
                print(u"[%6.2fs] 3 號車 %s：%s → %s" % (time.time() - T0, e.getPropertyName(), e.getOldValue(), e.getNewValue()))
                sys.stdout.flush()
        t.addPropertyChangeListener(ch)
        self.t = t
    def notifyFailedThrottleRequest(self, a, r):
        print("failed " + r)
    def notifyDecisionRequired(self, a, q):
        pass

w = Watch()
tm.requestThrottle(jmri.DccLocoAddress(3, True), w, False)   # 手機要的是長位址 L3

# FacelessServer 的建構子不是 public（JMRI 圖形介面裡由選單建立），這裡用 Java 反射呼叫
GUI = len(sys.argv) > 2 and sys.argv[2] == "gui"
if GUI:
    from jmri.jmrit.withrottle import UserInterface
ctor = (UserInterface if GUI else FacelessServer).getDeclaredConstructor()
ctor.setAccessible(True)
srv = ctor.newInstance()
print(u"[%6.2fs] 伺服器已啟動，等待連線" % (time.time() - T0))
sys.stdout.flush()
time.sleep(RUN)
System.exit(0)
