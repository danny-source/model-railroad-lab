// 鐵道模型第 13 課：用 NmraDcc 做一個兩路道岔（附件）解碼器，同時把收到的封包印出來（監聽）。
// 只在電腦上用 arduino-cli 編譯過（ESP32），沒有接過真的 DCC 訊號。
#include <NmraDcc.h>

const uint8_t DCC_PIN = 4;        // 接 6N136 光耦的輸出
const uint8_t ACK_PIN = 16;       // 接 ACK 電路（程式軌回應用）
const uint8_t LED_PIN[2][2] = {   // 兩個道岔，每個一對輸出：[R=0 分歧, R=1 直通]
  {25, 26},
  {27, 32},
};
const uint16_t BASE_ADDR = 5;     // 這片板子回應使用者地址 5、6

NmraDcc Dcc;

void notifyDccAccTurnoutOutput(uint16_t addr, uint8_t direction, uint8_t outputPower) {
  if (addr < BASE_ADDR || addr >= BASE_ADDR + 2) return;
  uint8_t n = addr - BASE_ADDR;
  if (outputPower) {
    digitalWrite(LED_PIN[n][direction], HIGH);
    digitalWrite(LED_PIN[n][!direction], LOW);
  }
  Serial.printf("道岔 %u：%s\n", addr, direction ? "直通" : "分歧");
}

void notifyDccMsg(DCC_MSG *msg) {   // 監聽：每個通過檢查碼的封包都會到這裡
  Serial.print("封包:");
  for (uint8_t i = 0; i < msg->Size; i++) Serial.printf(" %02X", msg->Data[i]);
  Serial.println();
}

void notifyCVAck(void) {            // 程式軌要求回應時，拉高 ACK 腳位 6ms
  digitalWrite(ACK_PIN, HIGH);
  delay(6);
  digitalWrite(ACK_PIN, LOW);
}

void setup() {
  Serial.begin(115200);
  pinMode(ACK_PIN, OUTPUT);
  for (auto &p : LED_PIN) for (uint8_t pin : p) pinMode(pin, OUTPUT);
  Dcc.pin(DCC_PIN, 0);
  Dcc.init(MAN_ID_DIY, 1, CV29_ACCESSORY_DECODER | CV29_OUTPUT_ADDRESS_MODE, 0);
}

void loop() {
  Dcc.process();
}
