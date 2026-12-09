#!/bin/sh
# 下載指定版本的 NmraDcc，在電腦上用 g++ 編譯，餵入 gen_packets.py 產生的測試封包。
set -e
cd "$(dirname "$0")"
COMMIT=15e8eb50a878476fe317cdfaaf6dcc81745254e0   # NmraDcc 2.0.17（2026-11-23）
[ -d NmraDcc ] || git clone -q https://github.com/mrrwa/NmraDcc.git NmraDcc
git -C NmraDcc checkout -q $COMMIT
g++ -std=c++17 -O1 -DARDUINO=10819 -Istub -INmraDcc -o nmradcc_host host_main.cpp NmraDcc/NmraDcc.cpp
python3 gen_packets.py | ./nmradcc_host
