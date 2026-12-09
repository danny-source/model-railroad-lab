// 在電腦上編譯 NmraDcc 用的最小 Arduino 替身（只為了測試，不是真的 Arduino 核心）
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
typedef uint8_t byte;
typedef bool boolean;
typedef uint16_t word;
#define E2END 1023
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
#define INPUT_PULLUP 2
#define CHANGE 1
#define FALLING 2
#define RISING 3
#define F(x) (x)
#define PROGMEM
class __FlashStringHelper;
unsigned long micros();
unsigned long millis();
int digitalRead(uint8_t pin);
void digitalWrite(uint8_t pin, uint8_t v);
void pinMode(uint8_t pin, uint8_t mode);
void attachInterrupt(uint8_t num, void (*fn)(void), int mode);
void detachInterrupt(uint8_t num);
#define digitalPinToInterrupt(p) (p)
inline void noInterrupts() {}
inline void interrupts() {}
inline void delay(unsigned long) {}
struct SerialStub { template<class T> void print(T){} template<class T> void println(T){} void println(){} template<class T> void print(T,int){} };
extern SerialStub Serial;
