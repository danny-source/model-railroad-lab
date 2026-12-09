#pragma once
#include <stdint.h>
struct EEPROMStub { uint8_t m[1024]; uint8_t read(int a){return m[a];} void write(int a,uint8_t v){m[a]=v;} void update(int a,uint8_t v){m[a]=v;} int length(){return 1024;} void begin(int){} void end(){} bool commit(){return true;} };
extern EEPROMStub EEPROM;
