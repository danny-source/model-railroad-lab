"""鐵道模型第 19 課：用 Rocrail 的客戶端協定（RCP）和伺服器對話。

Rocrail 伺服器用內建的虛擬主機（Virtual CS），不接硬體。
每則訊息 = <xmlh><xml size="位元組數" name="名稱"/></xmlh> + XML 本體（wiki：develop/cs-protocol-en）。
用法：python3 rocrail_client.py [主機] [埠]，預設 127.0.0.1 8051
"""
import re
import socket
import sys
import time

HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8051
T0 = time.time()


def frame(xml):
    body = xml.encode("utf-8")
    name = re.match(r"<(\w+)", xml).group(1)
    return f'<xmlh><xml size="{len(body)}" name="{name}"/></xmlh>'.encode() + body


class Conn:
    def __init__(self):
        self.s = socket.create_connection((HOST, PORT), timeout=5)
        self.buf = b""

    def send(self, xml):
        data = frame(xml)
        print(f"[{time.time() - T0:5.2f}s] 送出 {data.decode()}")
        self.s.sendall(data)

    def read_all(self, wait):
        """收 wait 秒內的所有訊息，回傳 (名稱, XML) 清單。"""
        end = time.time() + wait
        out = []
        while time.time() < end:
            self.s.settimeout(max(0.05, end - time.time()))
            try:
                chunk = self.s.recv(65536)
                if not chunk:
                    break
                self.buf += chunk
            except socket.timeout:
                pass
            while True:
                # 伺服器送來的標頭前面有 <?xml ...?> 宣告、有換行，<xml> 也不一定帶 name
                m = re.search(rb'<xmlh>\s*<xml size="(\d+)"[^>]*/>\s*</xmlh>', self.buf)
                if not m:
                    break
                n = int(m.group(1))
                if len(self.buf) < m.end() + n:
                    break
                body = self.buf[m.end():m.end() + n].decode("utf-8", "replace")
                self.buf = self.buf[m.end() + n:]
                out.append((re.match(r"\s*<(\w+)", body).group(1), body, time.time() - T0))
        return out


def attrs(xml, *keys):
    head = re.match(r"<\w+[^>]*>", xml).group(0)
    return " ".join(f'{k}="{v}"' for k in keys for v in re.findall(rf'\s{k}="([^"]*)"', head)[:1])


c = Conn()
c.read_all(1.0)  # 連上時伺服器先送的東西先丟掉

print("== 1. 問伺服器有哪些道岔 ==")
c.send('<model cmd="swlist"/>')
sws = []
for name, body, _ in c.read_all(1.5):
    for sw in re.findall(r"<sw\s[^>]*>", body):
        sws.append(sw)
print(f"收到 {len(sws)} 個道岔，前 3 個：")
for sw in sws[:3]:
    print("  ", attrs(sw, "id", "addr1", "port1", "state", "iid"))

# 挑一個現在是直線的道岔，扳了才看得出變化
swid = next(re.search(r'\sid="([^"]*)"', sw).group(1) for sw in sws if 'state="straight"' in sw)

print("\n== 2. 軌道通電 ==")
c.send('<sys cmd="go"/>')
for name, body, t in c.read_all(1.0):
    if name == "state":
        print(f"  [{t:5.2f}s] 事件 <state>：{attrs(body, 'power')}")

print(f"\n== 3. 扳道岔 {swid}：分歧，再扳回直線 ==")
for cmd in ("turnout", "straight"):
    c.send(f'<sw id="{swid}" cmd="{cmd}"/>')
    for name, body, t in c.read_all(1.5):
        if name == "sw":
            print(f"  [{t:5.2f}s] 廣播 <sw>：{attrs(body, 'id', 'state')}")

print("\n== 4. 模擬一個感測器被車壓到 ==")
# 協定定義裡沒有感測器清單指令；這個 ID 取自 Rocrail 附的示範配置 demo/plan.xml
fbid = "sb2e"
print(f"  用示範配置裡的感測器 {fbid}")
for st in ("true", "false"):
    c.send(f'<fb id="{fbid}" state="{st}"/>')
    for name, body, t in c.read_all(1.0):
        if name == "fb":
            print(f"  [{t:5.2f}s] 廣播 <fb>：{attrs(body, 'id', 'state')}")

c.send('<sys cmd="stop"/>')
for name, body, t in c.read_all(1.0):
    if name == "state":
        print(f"  [{t:5.2f}s] 斷電後事件 <state>：{attrs(body, 'power')}")
