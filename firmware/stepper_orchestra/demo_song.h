// =====================================================================
//  demo_song.h — 내장 데모: 베토벤 「환희의 송가」 (퍼블릭 도메인) 3성부 편곡
//
//  트래커 형식: 한 줄 = 8분음표, 한 열 = 성부(모터)
//   숫자 : MIDI 노트 번호 (새로 타건)
//   HO   : 앞 음 유지 (hold)
//   RE   : 쉼표 (rest)
//  열 0 = 멜로디, 열 1 = 알토, 열 2 = 베이스  (각각 MIDI 채널 1, 2, 3으로 연주)
//  벨로시티는 DEMO_VELOCITY 참고: 멜로디·베이스는 세게(모터 2개), 알토는 약하게(모터 1개)
// =====================================================================
#pragma once
#include <avr/pgmspace.h>

#define HO 255
#define RE 0

#define DEMO_VOICES 3
static const uint8_t DEMO_VELOCITY[DEMO_VOICES] = {127, 50, 127};

static const uint8_t DEMO_SCORE[][DEMO_VOICES] PROGMEM = {
  // ---- 1마디: E E F G  (C) ----
  {64, 55, 48}, {HO, HO, HO}, {64, HO, HO}, {HO, HO, HO},
  {65, 60, HO}, {HO, HO, HO}, {67, HO, HO}, {HO, HO, HO},
  // ---- 2마디: G F E D  (G) ----
  {67, 59, 43}, {HO, HO, HO}, {65, HO, HO}, {HO, HO, HO},
  {64, 55, HO}, {HO, HO, HO}, {62, HO, HO}, {HO, HO, HO},
  // ---- 3마디: C C D E  (C) ----
  {60, 55, 48}, {HO, HO, HO}, {60, HO, HO}, {HO, HO, HO},
  {62, 55, HO}, {HO, HO, HO}, {64, HO, HO}, {HO, HO, HO},
  // ---- 4마디: E. D D  (C -> G) ----
  {64, 55, 48}, {HO, HO, HO}, {HO, HO, HO}, {62, HO, HO},
  {62, 59, 43}, {HO, HO, HO}, {HO, HO, HO}, {HO, HO, HO},
  // ---- 5마디: E E F G  (C) ----
  {64, 55, 48}, {HO, HO, HO}, {64, HO, HO}, {HO, HO, HO},
  {65, 60, HO}, {HO, HO, HO}, {67, HO, HO}, {HO, HO, HO},
  // ---- 6마디: G F E D  (G) ----
  {67, 59, 43}, {HO, HO, HO}, {65, HO, HO}, {HO, HO, HO},
  {64, 55, HO}, {HO, HO, HO}, {62, HO, HO}, {HO, HO, HO},
  // ---- 7마디: C C D E  (C) ----
  {60, 55, 48}, {HO, HO, HO}, {60, HO, HO}, {HO, HO, HO},
  {62, 55, HO}, {HO, HO, HO}, {64, HO, HO}, {HO, HO, HO},
  // ---- 8마디: D. C C  (G -> C) ----
  {62, 59, 43}, {HO, HO, HO}, {HO, HO, HO}, {60, HO, HO},
  {60, 52, 48}, {HO, HO, HO}, {HO, HO, HO}, {HO, HO, HO},
  // ---- 끝 ----
  {RE, RE, RE},
};

static const uint16_t DEMO_ROWS = sizeof(DEMO_SCORE) / sizeof(DEMO_SCORE[0]);
