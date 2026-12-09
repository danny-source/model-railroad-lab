"""鐵道模型第 20 課：用 WiThrottle 協定當一支「手機手控器」連上 JMRI。

流程：報名字與裝置 ID → 取得 3 號車 → 開心跳 → 設速度 → 持續送心跳 → 停止送心跳，看 JMRI 何時緊急停車。
用法：python3 wt_client.py [主機] [埠]
"""
import socket
import sys
import threading
import time

HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 12090
T0 = time.time()
s = socket.create_connection((HOST, PORT))


def now():
    return time.time() - T0


def reader():
    buf = b""
    while True:
        d = s.recv(4096)
        if not d:
            return
        buf += d
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            line = line.decode(errors="replace").strip("\r")
            if not line or line.startswith("M0AL3<;>F"):  # 29 個功能鍵狀態省略不印
                continue
            print(f"[{now():6.2f}s] 收到 {line[:90]}")


threading.Thread(target=reader, daemon=True).start()


def send(cmd):
    print(f"[{now():6.2f}s] 送出 {cmd}")
    s.sendall((cmd + "\n").encode())


send("NPython 手控器")
send("HUlesson20-demo")
time.sleep(1)
send("M0+L3<;>L3")      # 取得 3 號車
time.sleep(1)
send("*+")               # 打開心跳監控
send("M0AL3<;>R1")       # 前進
send("M0AL3<;>V50")      # 速度 50（0–126）
for _ in range(3):       # 每 4 秒送一次心跳，共 12 秒：車不該停
    time.sleep(4)
    send("*")
last = now()
print(f"[{last:6.2f}s] ---- 模擬手機斷訊：之後不再送任何東西 ----")
time.sleep(25)
print(f"[{now():6.2f}s] 結束（最後一次送出在 {last:.2f}s）")
