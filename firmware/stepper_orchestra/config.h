// =====================================================================
//  config.h — 하드웨어/연주 설정
//
//  보드를 자동으로 구분합니다.
//   - Arduino Mega 2560 : 모터 8개, 울림통 2개 (멜로디 4 + 베이스 4)  ← 시제품 구성
//   - Arduino Uno/Nano  : 모터 4개, 울림통 1개 (CNC Shield V3)
// =====================================================================
#pragma once
#include <Arduino.h>

#define GROUP_MELODY 0
#define GROUP_BASS   1

#if defined(__AVR_ATmega2560__)
// ---------------------------------------------------------------------
// Arduino Mega + 드라이버 모듈 8개 (개별 배선)
//  모터 0~3 : 멜로디 울림통,  모터 4~7 : 베이스 울림통
// ---------------------------------------------------------------------
#define NUM_MOTORS 8
static const uint8_t STEP_PINS[NUM_MOTORS]   = {22, 24, 26, 28, 30, 32, 34, 36};
static const uint8_t DIR_PINS[NUM_MOTORS]    = {23, 25, 27, 29, 31, 33, 35, 37};
static const uint8_t MOTOR_GROUP[NUM_MOTORS] = {GROUP_MELODY, GROUP_MELODY, GROUP_MELODY, GROUP_MELODY,
                                                GROUP_BASS,   GROUP_BASS,   GROUP_BASS,   GROUP_BASS};
#define ENABLE_PIN 38          // 드라이버 8개의 EN 핀을 모두 여기에 연결 (LOW = 동작)
#define TICK_HZ    25000UL     // 모터가 많아 인터럽트 주파수를 낮춤 (16MHz/8/25000 = 80)
#define USE_SPLIT  1           // 음높이에 따라 울림통 나누기

#else
// ---------------------------------------------------------------------
// Arduino Uno + CNC Shield V3 (X, Y, Z, A축)
//  A축은 쉴드의 점퍼로 A.STEP -> D12, A.DIR -> D13 을 연결해야 함
// ---------------------------------------------------------------------
#define NUM_MOTORS 4
static const uint8_t STEP_PINS[NUM_MOTORS]   = {2, 3, 4, 12};
static const uint8_t DIR_PINS[NUM_MOTORS]    = {5, 6, 7, 13};
static const uint8_t MOTOR_GROUP[NUM_MOTORS] = {GROUP_MELODY, GROUP_MELODY, GROUP_MELODY, GROUP_MELODY};
#define ENABLE_PIN 8
#define TICK_HZ    40000UL     // 16MHz/8/40000 = 50
#define USE_SPLIT  0
#endif

// ---------------------------------------------------------------------
// 울림통 나누기 (USE_SPLIT = 1 일 때)
//  SPLIT_NOTE 보다 낮은 음은 베이스 통, 같거나 높은 음은 멜로디 통 모터에 우선 배정.
//  한쪽 통의 모터가 모자라면 다른 통 모터를 빌려 씀 (음이 빠지지 않게).
// ---------------------------------------------------------------------
#define SPLIT_NOTE 55          // G3

// 음높이와 상관없이 항상 베이스 통으로 보낼 MIDI 채널 (비트마스크, 채널 1 = 비트 0)
//  예: 채널 3, 4를 베이스로 → ((1u << 2) | (1u << 3))
#define BASS_CHANNEL_MASK 0x0000u

// ---------------------------------------------------------------------
// 유니즌(같은 음을 여러 모터로) — 음량 조절
//  UNISON_MAX      : 한 음에 쓸 수 있는 최대 모터 수
//  VELOCITY_UNISON : 1 이면 벨로시티(건반 세기)로 모터 수 결정
//                    UNISON_MAX = 2 → 1~63: 1개, 64~127: 2개
//                    UNISON_MAX = 4 → 1~31: 1개, 32~63: 2개, 64~95: 3개, 96~127: 4개
//                    0 이면 항상 UNISON_MAX 개 (최대 음량)
//  모터가 모자라면 겹쳐 있던 모터를 먼저 풀어서 새 음에 배정하므로 동시 발음 수는 줄지 않음.
// ---------------------------------------------------------------------
#define UNISON_MAX      2
#define VELOCITY_UNISON 1

// ---------------------------------------------------------------------
// MIDI 입력 (USB 시리얼로 MIDI 바이트를 그대로 받음)
// ---------------------------------------------------------------------
#define SERIAL_BAUD 115200

// 모터 상태를 USB로 PC(웹 앱)에 알림. 웹 화면에 실제 연주 상태가 표시됨
//  부팅 시·요청(0xF9) 시: "#SO,1,<모터수>,<통 구성>,<UNISON_MAX>,<SPLIT_NOTE>,<NOTE_MIN>,<NOTE_MAX>,<VELOCITY_UNISON>"
//  상태가 바뀔 때(최대 50번/초)와 0.5초마다: "@" + 모터마다 4글자(16진수: 노트 2 + 채널 1 + 슬롯 1, 쉬면 "----")
#define TELEMETRY 1

// 모터가 잘 내는 음역. 범위를 벗어난 음은 옥타브 단위로 접어 넣음.
//  NEMA17 풀스텝 기준 36(C2, 65Hz) ~ 84(C6, 1047Hz) 가 무난.
//  (NOTE_MAX - NOTE_MIN) 은 반드시 11 이상이어야 함
#define NOTE_MIN 36
#define NOTE_MAX 84

#define TUNING_A4        440.0f   // 기준음
#define PITCH_BEND_RANGE 2.0f     // 피치벤드 최대폭 (반음)

// 0 이면 계속 한 방향으로 회전.
// 리니어 액추에이터/플로피처럼 이동 거리가 제한된 장치는 왕복 스텝 수를 지정
#define REVERSE_EVERY_STEPS 0

// 소리가 없을 때 이 시간이 지나면 드라이버 전원을 꺼서 발열/잡음 감소
#define IDLE_DISABLE_MS 1500UL

// ---------------------------------------------------------------------
// 데모 곡 (외부 입력 없이 전원만 넣어도 연주)
// ---------------------------------------------------------------------
#define DEMO_ON_BOOT 1        // 부팅 시 데모 자동 재생
#define DEMO_ROW_MS  250UL    // 한 줄(8분음표) 길이
#define DEMO_GAP_MS  30UL     // 같은 음 재타건 사이의 무음 길이
