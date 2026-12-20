// 호스트(PC) 테스트용 아두이노 흉내 헤더
#pragma once
#include <stdint.h>
#include <math.h>
#include <string.h>
#include <string>
#define HIGH 1
#define LOW 0
#define OUTPUT 1
#ifndef F_CPU
#define F_CPU 16000000UL
#endif
inline uint32_t &fakeMillis() { static uint32_t t = 0; return t; }
inline uint32_t millis() { return fakeMillis(); }
inline void delay(unsigned long ms) { fakeMillis() += ms; }
inline void pinMode(uint8_t, uint8_t) {}
inline uint8_t &fakeEnable() { static uint8_t e = 1; return e; }
inline void digitalWrite(uint8_t, uint8_t v) { fakeEnable() = v; }
inline void noInterrupts() {}
inline void interrupts() {}
inline volatile uint8_t *fakePin(uint8_t p) { static volatile uint8_t r[80]; return &r[p]; }
inline volatile uint8_t *fakeOut(uint8_t p) { static volatile uint8_t r[80]; return &r[p]; }
#define digitalPinToPort(p) (p)
#define digitalPinToBitMask(p) ((uint8_t)1)
#define portInputRegister(p) fakePin(p)
#define portOutputRegister(p) fakeOut(p)
#define F(x) (x)
struct FakeSerial {
  std::string out;   // 펌웨어가 보낸 내용 (테스트에서 확인)
  void begin(long) {}
  int available() { return 0; }
  int read() { return -1; }
  void print(const char *s) { out += s; }
  void print(int v) { out += std::to_string(v); }
  void print(char c) { out += c; }
  size_t write(const char *b, size_t n) { out.append(b, n); return n; }
};
static FakeSerial Serial;
static uint8_t TCCR1A, TCCR1B, TIMSK1;
static uint16_t TCNT1, OCR1A;
#define WGM12 3
#define CS11 1
#define OCIE1A 1
#define ISR(v) void v(void)
#define TIMER1_COMPA_vect fake_timer_isr
