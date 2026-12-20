// =====================================================================
//  Stepper Orchestra — 스테퍼모터 진동으로 음악을 연주하는 펌웨어
//
//  원리: 스테퍼모터는 STEP 펄스 하나마다 회전자가 "딱" 하고 한 칸 움직인다.
//        초당 f번 스텝을 주면 모터 몸체가 f Hz로 진동 → f Hz 음이 난다.
//        (A4 = 440Hz 이면 초당 440스텝)
//
//  구조:
//   - Timer1 인터럽트(기본 40kHz)에서 모터별 32비트 위상 누산기(DDS)를 돌려
//     오버플로마다 STEP 핀을 토글 → 평균 주파수가 정확하고 음정 오차가 거의 없음
//   - USB 시리얼로 들어오는 표준 MIDI 바이트(Note On/Off, Pitch Bend, CC)를 해석
//   - 폴리포니 보이스 할당(빈 모터 자동 배정, 부족하면 가장 오래된 음을 뺏음)
//   - 입력이 없으면 내장 데모곡 재생
//
//  대상: Arduino Uno/Nano/Mega (AVR). 설정은 config.h 참고.
// =====================================================================
#include <Arduino.h>
#include <util/atomic.h>
#include <avr/pgmspace.h>
#include "config.h"
#include "demo_song.h"

#if (NOTE_MAX - NOTE_MIN) < 11
#error "NOTE_MAX - NOTE_MIN 은 11 이상이어야 합니다 (옥타브 접기)"
#endif

// ---------------------------------------------------------------------
// ISR 공유 데이터
// ---------------------------------------------------------------------
static volatile uint32_t gInc[NUM_MOTORS];     // 틱당 위상 증가량 (0 = 정지)
static uint32_t gPhase[NUM_MOTORS];            // ISR 전용
static volatile uint8_t *gStepPinReg[NUM_MOTORS];
static uint8_t gStepMask[NUM_MOTORS];
#if REVERSE_EVERY_STEPS > 0
static volatile uint8_t *gDirPinReg[NUM_MOTORS];
static uint8_t gDirMask[NUM_MOTORS];
static uint16_t gToggleCount[NUM_MOTORS];
#endif

// AVR에서는 PINx 레지스터에 1을 쓰면 해당 출력 핀이 원자적으로 토글된다.
ISR(TIMER1_COMPA_vect) {
  for (uint8_t i = 0; i < NUM_MOTORS; i++) {
    const uint32_t inc = gInc[i];
    if (!inc) continue;
    const uint32_t before = gPhase[i];
    const uint32_t after = before + inc;
    gPhase[i] = after;
    if (after < before) {                 // 오버플로 = 반주기 경과
      *gStepPinReg[i] = gStepMask[i];     // STEP 토글 (상승 에지마다 1스텝)
#if REVERSE_EVERY_STEPS > 0
      if (++gToggleCount[i] >= (uint16_t)(REVERSE_EVERY_STEPS * 2)) {
        gToggleCount[i] = 0;
        *gDirPinReg[i] = gDirMask[i];     // 방향 반전
      }
#endif
    }
  }
}

static void setupTimer1() {
  noInterrupts();
  TCCR1A = 0;
  TCCR1B = 0;
  TCNT1 = 0;
  OCR1A = (uint16_t)(F_CPU / 8UL / TICK_HZ - 1);  // 분주비 8
  TCCR1B |= (1 << WGM12) | (1 << CS11);            // CTC 모드, clk/8
  TIMSK1 |= (1 << OCIE1A);
  interrupts();
}

// ---------------------------------------------------------------------
// 모터 제어
// ---------------------------------------------------------------------
static uint32_t gLastSoundMs = 0;
static bool gDriversOn = false;

static void driversEnable(bool on) {
#if ENABLE_PIN >= 0
  if (on == gDriversOn) return;
  digitalWrite(ENABLE_PIN, on ? LOW : HIGH);
#endif
  gDriversOn = on;
}

static uint32_t freqToInc(float hz) {
  // 스텝 주파수 hz = STEP 핀 토글 주파수의 절반 → 토글은 2*hz 번/초
  float ratio = (2.0f * hz) / (float)TICK_HZ;     // 틱당 오버플로 횟수
  if (ratio <= 0.0f) return 0;
  if (ratio > 0.45f) ratio = 0.45f;               // 나이퀴스트 근처는 의미 없음
  return (uint32_t)(ratio * 4294967296.0f);
}

static void motorPlayHz(uint8_t m, float hz) {
  const uint32_t inc = freqToInc(hz);
  driversEnable(true);
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { gInc[m] = inc; }
  gLastSoundMs = millis();
}

static void motorStop(uint8_t m) {
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { gInc[m] = 0; }
  gLastSoundMs = millis();
}

// ---------------------------------------------------------------------
// 음정 계산
// ---------------------------------------------------------------------
static int16_t gBend[16];   // 채널별 피치벤드 (-8192 ~ 8191)

static uint8_t foldNote(int16_t n) {
  while (n < NOTE_MIN) n += 12;
  while (n > NOTE_MAX) n -= 12;
  return (uint8_t)n;
}

static float noteToHz(uint8_t note, int16_t bend) {
  const float semis = (float)foldNote(note) - 69.0f +
                      ((float)bend / 8192.0f) * PITCH_BEND_RANGE;
  return TUNING_A4 * powf(2.0f, semis / 12.0f);
}

// ---------------------------------------------------------------------
// 보이스 할당
// ---------------------------------------------------------------------
#define DEMO_CH 0xFF

struct Voice {
  uint8_t note;
  uint8_t channel;
  bool active;
  uint32_t stamp;     // 마지막으로 상태가 바뀐 순서 (작을수록 오래됨)
};
static Voice gVoices[NUM_MOTORS];
static uint32_t gStamp = 0;

static int8_t allocateVoice(uint8_t ch, uint8_t note) {
#if ALLOC_MODE == ALLOC_CHANNEL
  (void)note;
  return (ch < NUM_MOTORS) ? (int8_t)ch : -1;
#else
  int8_t best = -1;
  // 1) 같은 채널·같은 음이 이미 울리는 중이면 재사용 (재타건)
  for (uint8_t i = 0; i < NUM_MOTORS; i++)
    if (gVoices[i].active && gVoices[i].channel == ch && gVoices[i].note == note) return i;
  // 2) 쉬고 있는 모터 중 가장 오래 쉰 것
  for (uint8_t i = 0; i < NUM_MOTORS; i++)
    if (!gVoices[i].active && (best < 0 || gVoices[i].stamp < gVoices[best].stamp)) best = i;
  if (best >= 0) return best;
  // 3) 모두 사용 중이면 가장 오래된 음을 뺏음
  for (uint8_t i = 0; i < NUM_MOTORS; i++)
    if (best < 0 || gVoices[i].stamp < gVoices[best].stamp) best = i;
  return best;
#endif
}

static void voiceOn(uint8_t m, uint8_t ch, uint8_t note) {
  gVoices[m].note = note;
  gVoices[m].channel = ch;
  gVoices[m].active = true;
  gVoices[m].stamp = ++gStamp;
  motorPlayHz(m, noteToHz(note, ch < 16 ? gBend[ch] : 0));
}

static void voiceOff(uint8_t m) {
  gVoices[m].active = false;
  gVoices[m].stamp = ++gStamp;
  motorStop(m);
}

static void allNotesOff() {
  for (uint8_t i = 0; i < NUM_MOTORS; i++) voiceOff(i);
}

static void noteOn(uint8_t ch, uint8_t note) {
  const int8_t m = allocateVoice(ch, note);
  if (m >= 0) voiceOn((uint8_t)m, ch, note);
}

static void noteOff(uint8_t ch, uint8_t note) {
  for (uint8_t i = 0; i < NUM_MOTORS; i++)
    if (gVoices[i].active && gVoices[i].channel == ch && gVoices[i].note == note) voiceOff(i);
}

static void pitchBend(uint8_t ch, int16_t value) {
  gBend[ch] = value;
  for (uint8_t i = 0; i < NUM_MOTORS; i++)
    if (gVoices[i].active && gVoices[i].channel == ch)
      motorPlayHz(i, noteToHz(gVoices[i].note, value));
}

// ---------------------------------------------------------------------
// 데모 곡 재생기
// ---------------------------------------------------------------------
static bool gDemoActive = false;
static uint16_t gDemoRow = 0;
static uint32_t gDemoRowStart = 0;
static bool gDemoGapDone = false;

static uint8_t demoCell(uint16_t row, uint8_t v) {
  if (row >= DEMO_ROWS) return RE;
  return pgm_read_byte(&DEMO_SCORE[row][v]);
}

static void demoSetVoice(uint8_t m, uint8_t cell) {
  if (m >= NUM_MOTORS || cell == HO) return;
  if (cell == RE) voiceOff(m);
  else voiceOn(m, DEMO_CH, cell);
}

static void demoStartRow(uint16_t row) {
  gDemoRow = row;
  gDemoRowStart = millis();
  gDemoGapDone = false;
  for (uint8_t v = 0; v < DEMO_VOICES; v++) {
    const uint8_t cell = demoCell(row, v);
    demoSetVoice(v, cell);
    // 모터 4번은 멜로디를 한 옥타브 아래로 겹침
    if (v == 0 && NUM_MOTORS > DEMO_VOICES && cell != HO)
      demoSetVoice(DEMO_VOICES, cell == RE ? RE : (uint8_t)(cell - 12));
  }
}

static void demoStart() {
  allNotesOff();
  gDemoActive = true;
  demoStartRow(0);
}

static void demoStop() {
  if (!gDemoActive) return;
  gDemoActive = false;
  allNotesOff();
}

static void demoUpdate() {
  if (!gDemoActive) return;
  const uint32_t elapsed = millis() - gDemoRowStart;
  if (elapsed >= DEMO_ROW_MS) {
    if (gDemoRow + 1 >= DEMO_ROWS) { demoStop(); return; }
    demoStartRow(gDemoRow + 1);
  } else if (!gDemoGapDone && elapsed >= DEMO_ROW_MS - DEMO_GAP_MS) {
    // 다음 줄에서 새로 타건하는 성부는 잠깐 끊어서 음이 구분되게 함
    gDemoGapDone = true;
    for (uint8_t v = 0; v < DEMO_VOICES; v++) {
      if (demoCell(gDemoRow + 1, v) == HO) continue;
      if (v < NUM_MOTORS) voiceOff(v);
      if (v == 0 && NUM_MOTORS > DEMO_VOICES) voiceOff(DEMO_VOICES);
    }
  }
}

// ---------------------------------------------------------------------
// MIDI 파서 (러닝 스테이터스 지원)
// ---------------------------------------------------------------------
static uint8_t gStatus = 0;
static uint8_t gData[2];
static uint8_t gDataIdx = 0;

static void handleMessage(uint8_t type, uint8_t ch, uint8_t d0, uint8_t d1) {
  switch (type) {
    case 0x90:
      if (d1 == 0) noteOff(ch, d0);
      else noteOn(ch, d0);
      break;
    case 0x80:
      noteOff(ch, d0);
      break;
    case 0xB0:
      if (d0 == 120 || d0 == 123) {   // All Sound Off / All Notes Off
        for (uint8_t i = 0; i < NUM_MOTORS; i++)
          if (gVoices[i].active && gVoices[i].channel == ch) voiceOff(i);
      } else if (d0 == 121) {         // Reset All Controllers
        pitchBend(ch, 0);
      }
      break;
    case 0xE0:
      pitchBend(ch, (int16_t)(((uint16_t)d1 << 7) | d0) - 8192);
      break;
    default:
      break;
  }
}

static void midiByte(uint8_t b) {
  if (b >= 0xF8) {                        // 실시간 메시지
    if (b == 0xFA) demoStart();           // Start  → 데모 재생
    else if (b == 0xFC) { demoStop(); allNotesOff(); }  // Stop → 전부 정지
    return;
  }
  if (b & 0x80) {                         // 상태 바이트
    gStatus = (b >= 0xF0) ? 0 : b;        // SysEx/시스템 공통 메시지는 무시
    gDataIdx = 0;
    return;
  }
  if (!gStatus) return;
  gData[gDataIdx++] = b;
  const uint8_t type = gStatus & 0xF0;
  const uint8_t need = (type == 0xC0 || type == 0xD0) ? 1 : 2;
  if (gDataIdx < need) return;
  gDataIdx = 0;
  demoStop();                             // 외부 연주가 시작되면 데모 중단
  handleMessage(type, gStatus & 0x0F, gData[0], gData[1]);
}

// ---------------------------------------------------------------------
void setup() {
  for (uint8_t i = 0; i < NUM_MOTORS; i++) {
    pinMode(STEP_PINS[i], OUTPUT);
    pinMode(DIR_PINS[i], OUTPUT);
    digitalWrite(STEP_PINS[i], LOW);
    digitalWrite(DIR_PINS[i], LOW);
    gStepPinReg[i] = portInputRegister(digitalPinToPort(STEP_PINS[i]));
    gStepMask[i] = digitalPinToBitMask(STEP_PINS[i]);
#if REVERSE_EVERY_STEPS > 0
    gDirPinReg[i] = portInputRegister(digitalPinToPort(DIR_PINS[i]));
    gDirMask[i] = digitalPinToBitMask(DIR_PINS[i]);
#endif
    gInc[i] = 0;
    gVoices[i].active = false;
    gVoices[i].stamp = 0;
  }
#if ENABLE_PIN >= 0
  pinMode(ENABLE_PIN, OUTPUT);
  digitalWrite(ENABLE_PIN, HIGH);   // 시작 시 비활성
#endif
  gDriversOn = false;

  Serial.begin(SERIAL_BAUD);
  setupTimer1();

#if DEMO_ON_BOOT
  delay(500);
  demoStart();
#endif
}

void loop() {
  while (Serial.available() > 0) midiByte((uint8_t)Serial.read());

  demoUpdate();

  // 한동안 소리가 없으면 드라이버를 꺼서 발열·고주파 잡음 줄이기
  if (gDriversOn && millis() - gLastSoundMs > IDLE_DISABLE_MS) {
    bool anyActive = false;
    for (uint8_t i = 0; i < NUM_MOTORS; i++) anyActive |= gVoices[i].active;
    if (!anyActive) driversEnable(false);
  }
}
