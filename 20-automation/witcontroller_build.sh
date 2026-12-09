#!/bin/bash
# 鐵道模型第 20 課：編譯 ESP32 實體手控器 WiTcontroller v1.123（只編譯，沒有燒進板子）。
# 需要 arduino-cli、esp32:esp32 核心。用法：bash witcontroller_build.sh <工作目錄>
set -e
cd "$1"
[ -d WiTcontroller ] || git clone -q --depth 1 --branch v1.123 https://github.com/flash62au/WiTcontroller.git
arduino-cli lib install "U8g2" "Ai Esp32 Rotary Encoder@1.6" "Keypad" "WiThrottleProtocol" > /dev/null
cd WiTcontroller
[ -f config_buttons.h ] || cp config_buttons_example.h config_buttons.h
[ -f config_network.h ] || cp config_network_example.h config_network.h
echo "核心：$(arduino-cli core list | awk '/esp32:esp32/{print $1" "$2}')"
echo "函式庫（名稱、安裝版本、最新版本）："; arduino-cli lib list | grep -E "U8g2|Rotary|Keypad|WiThrottleProtocol" | cut -c1-60
arduino-cli compile -b esp32:esp32:lolin32-lite . 2>&1 | grep -E "^(Sketch uses|Global variables)"
