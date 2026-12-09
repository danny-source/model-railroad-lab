// 在電腦上跑 NmraDcc：從標準輸入讀「標籤|位元|1 半位元µs|0 半位元µs|反相」，
// 把每個電壓翻轉當成中斷送進函式庫，印出函式庫的回呼。
#include "NmraDcc.h"
#include "EEPROM.h"
#include <iostream>
#include <string>
#include <sstream>
SerialStub Serial;
EEPROMStub EEPROM;
static unsigned long g_us = 0;
static int g_level = 0;
static void (*g_isr)(void) = nullptr;
static int g_mode = 0;
unsigned long micros() { return g_us; }
unsigned long millis() { return g_us / 1000; }
int digitalRead(uint8_t) { return g_level; }
void digitalWrite(uint8_t, uint8_t) {}
void pinMode(uint8_t, uint8_t) {}
void attachInterrupt(uint8_t, void (*fn)(void), int mode) { g_isr = fn; g_mode = mode; }
void detachInterrupt(uint8_t) {}
NmraDcc Dcc;

static int g_events = 0;
void notifyDccMsg(DCC_MSG *m) {
    printf("    [notifyDccMsg] 封包 %d 位元組：", m->Size);
    for (int i = 0; i < m->Size; i++) printf("%02X ", m->Data[i]);
    printf("\n");
}
void notifyDccAccTurnoutOutput(uint16_t a, uint8_t d, uint8_t p) {
    g_events++;
    printf("    [notifyDccAccTurnoutOutput] 輸出地址 %u、方向 %u、輸出 %s\n", a, d, p ? "開" : "關");
}
void notifyDccSpeed(uint16_t a, DCC_ADDR_TYPE t, uint8_t s, DCC_DIRECTION dir, DCC_SPEED_STEPS st) {
    g_events++;
    printf("    [notifyDccSpeed] 地址 %u（%s）速度 %u、%s、%d 階\n", a, t == DCC_ADDR_LONG ? "長" : "短", s, dir == DCC_DIR_FWD ? "前進" : "後退", (int)st);
}

static void edge(int newlevel, unsigned long t) {
    g_us = t;
    int old = g_level;
    g_level = newlevel;
    if (!g_isr || old == newlevel) return;
    bool rising = newlevel == 1;
    if (g_mode == CHANGE || (g_mode == RISING && rising) || (g_mode == FALLING && !rising)) g_isr();
}

int main() {
    Dcc.pin(2, 0);
    Dcc.init(MAN_ID_DIY, 10, CV29_ACCESSORY_DECODER | CV29_OUTPUT_ADDRESS_MODE, 0);
    std::string line;
    unsigned long t = 1000;
    while (std::getline(std::cin, line)) {
        std::stringstream ss(line);
        std::string label, bits, h1s, h0s, invs;
        std::getline(ss, label, '|'); std::getline(ss, bits, '|');
        std::getline(ss, h1s, '|'); std::getline(ss, h0s, '|'); std::getline(ss, invs, '|');
        if (label.rfind("MODE", 0) == 0) {   // 切換成車上解碼器模式
            Dcc.init(MAN_ID_DIY, 10, 0, 0);
            printf("\n(改成車上解碼器模式)\n");
            continue;
        }
        int h1 = std::stoi(h1s), h0 = std::stoi(h0s), inv = std::stoi(invs);
        printf("%s\n", label.c_str());
        g_events = 0;
        for (int rep = 0; rep < 2; rep++) {          // 主機會重送，這裡送 2 次
            for (char b : bits) {
                int h = b == '1' ? h1 : h0;
                edge(inv ? 0 : 1, t); t += h;
                edge(inv ? 1 : 0, t); t += h;
                Dcc.process();
            }
            for (int k = 0; k < 20; k++) {           // 補一段 1，讓最後一個封包收尾
                edge(inv ? 0 : 1, t); t += h1;
                edge(inv ? 1 : 0, t); t += h1;
                Dcc.process();
            }
        }
        if (!g_events) printf("    （沒有任何回呼）\n");
    }
}
