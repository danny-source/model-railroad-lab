#!/bin/bash
# 鐵道模型第 20 課：DCC-EX 指令站 v5.6.6-Prod 編譯三次，比較 EXRAIL 引擎和腳本各佔多少記憶體。
# 用法：bash compile_check.sh <CommandStation-EX 原始碼目錄>（目錄會被改動，請用複本）
# 需要 arduino-cli 和 arduino:avr 核心。
set -e
CS=$1; HERE=$(cd "$(dirname "$0")" && pwd)
cd "$CS"; [ -f config.h ] || cp config.example.h config.h
size() { arduino-cli compile -b arduino:avr:mega . 2>&1 | grep -E "^(Sketch uses|Global variables)"; }
echo "== 1. 沒有 myAutomation.h（不啟用 EXRAIL）"; rm -f myAutomation.h; size
echo "== 2. myAutomation.h 只有 DONE（啟用 EXRAIL 引擎，沒有腳本）"; printf 'DONE\n' > myAutomation.h; size
echo "== 3. 官方兩列車範例（本目錄的 myAutomation.h）"; cp "$HERE/myAutomation.h" .; size
