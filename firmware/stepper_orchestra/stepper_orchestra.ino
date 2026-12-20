// =====================================================================
//  Stepper Orchestra — 스테퍼모터 진동으로 음악을 연주하는 펌웨어
//
//  원리: 스테퍼모터는 STEP 펄스 하나마다 회전자가 "딱" 하고 한 칸 움직인다.
//        초당 f번 스텝을 주면 모터 몸체가 f Hz로 진동 → f Hz 음이 난다.
//        (A4 = 440Hz 이면 초당 440스텝)
//
//  구조:
//   - Timer1 인터럽트에서 모터별 32비트 위상 누산기(DDS)를 돌려
//     오버플로마다 STEP 핀을 토글 → 평균 주파수가 정확하고 음정 오차가 거의 없음
//   - USB 시리얼로 들어오는 표준 MIDI 바이트(Note On/Off, Pitch Bend, CC)를 해석
//   - 보이스 할당
//       · 유니즌: 벨로시티가 크면 같은 음을 모터 여러 개로 연주 (음량 ↑)
//         겹친 모터들은 STEP 타이밍을 맞춰서 진동이 서로 보강되도록 함
//       · 모터가 모자라면 겹친 모터부터 풀어서 새 음에 배정 (동시 발음 수 유지)
//       · 울림통 나누기: 낮은 음은 베이스 통, 높은 음은 멜로디 통 모터 우선 (Mega)
//   - 입력이 없으면 내장 데모곡 재생
//   - 모터 상태를 USB로 알려서 웹 앱(docs/app)에 실제 연주 상태를 표시
//
//  대상: Arduino Uno/Nano (모터 4개), Mega 2560 (모터 8개). 설정은 config.h 참고.
// =====================================================================
#include <Arduino.h>
#include <util/atomic.h>
#include <avr/pgmspace.h>
#include "config.h"
#include "demo_song.h"

#if (NOTE_MAX - NOTE_MIN) < 11
#error "NOTE_MAX - NOTE_MIN 은 11 이상이어야 합니다 (옥타브 접기)"
#endif
#if UNISON_MAX < 1 || UNISON_MAX > NUM_MOTORS
#error "UNISON_MAX 는 1 이상, NUM_MOTORS 이하여야 합니다"
#endif

// ---------------------------------------------------------------------
// ISR 공유 데이터
// ---------------------------------------------------------------------
static volatile uint32_t gInc[NUM_MOTORS];     // 틱당 위상 증가량 (0 = 정지)
static volatile uint32_t gPhase[NUM_MOTORS];
static volatile uint8_t *gStepPinReg[NUM_MOTORS];   // PINx (쓰면 토글)
static volatile uint8_t *gStepOutReg[NUM_MOTORS];   // PORTx (현재 출력 읽기)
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
// 모터 제어 (저수준)
// ---------------------------------------------------------------------
static uint32_t gLastSoundMs = 0;
static bool gDriversOn = false;

static void driversEnable(bool on) {
  if (on == gDriversOn) return;
#if ENABLE_PIN >= 0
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

// partner 가 0 이상이면 그 모터와 위상·STEP 핀 상태를 맞춰서 시작 (유니즌 동기화)
static void motorStart(uint8_t m, uint32_t inc, int8_t partner) {
  driversEnable(true);
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
    if (partner >= 0 && gInc[partner]) {
      gPhase[m] = gPhase[partner];
      const bool ph = (*gStepOutReg[partner] & gStepMask[partner]) != 0;
      const bool mh = (*gStepOutReg[m] & gStepMask[m]) != 0;
      if (ph != mh) *gStepPinReg[m] = gStepMask[m];
    }
    gInc[m] = inc;
  }
  gLastSoundMs = millis();
}

static void motorSetInc(uint8_t m, uint32_t inc) {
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
//  "음(슬롯)" 하나가 모터를 1 ~ UNISON_MAX 개 가진다.
//  동시에 울릴 수 있는 음은 최대 NUM_MOTORS 개 (각각 모터 1개씩).
// ---------------------------------------------------------------------
struct MotorState {
  int8_t slot;        // 연결된 음 슬롯 (-1 = 쉬는 중)
  uint32_t stamp;     // 마지막으로 상태가 바뀐 순서
};
struct NoteSlot {
  bool active;
  uint8_t ch, note, want, group;
  uint32_t stamp;     // 음이 시작된 순서 (작을수록 오래됨)
};
static MotorState gMotor[NUM_MOTORS];
static NoteSlot gSlot[NUM_MOTORS];
static uint32_t gStamp = 0;

static uint8_t slotMotorCount(int8_t s) {
  uint8_t n = 0;
  for (uint8_t m = 0; m < NUM_MOTORS; m++) n += (gMotor[m].slot == s);
  return n;
}

static int8_t partnerOf(int8_t s, int8_t except) {
  for (uint8_t m = 0; m < NUM_MOTORS; m++)
    if (gMotor[m].slot == s && (int8_t)m != except) return m;
  return -1;
}

// 쉬는 모터 중 가장 오래 쉰 것. anyGroup=false 면 해당 울림통만
static int8_t findFreeMotor(uint8_t group, bool anyGroup) {
  int8_t best = -1;
  for (uint8_t m = 0; m < NUM_MOTORS; m++) {
    if (gMotor[m].slot >= 0) continue;
    if (!anyGroup && MOTOR_GROUP[m] != group) continue;
    if (best < 0 || gMotor[m].stamp < gMotor[best].stamp) best = m;
  }
  return best;
}

// ---------------------------------------------------------------------
// 상태 알림 (웹 앱 표시용)
// ---------------------------------------------------------------------
#if TELEMETRY
static bool gTeleDirty = true;
static uint32_t gTeleLastMs = 0;
#define TELE_DIRTY() (gTeleDirty = true)
#else
#define TELE_DIRTY() ((void)0)
#endif

static void attachMotor(uint8_t m, int8_t s) {
  const int8_t partner = partnerOf(s, m);
  gMotor[m].slot = s;
  gMotor[m].stamp = ++gStamp;
  TELE_DIRTY();
  motorStart(m, freqToInc(noteToHz(gSlot[s].note, gBend[gSlot[s].ch])), partner);
}

static void detachMotor(uint8_t m) {
  gMotor[m].slot = -1;
  gMotor[m].stamp = ++gStamp;
  TELE_DIRTY();
  motorStop(m);
}

// 모터를 2개 이상 가진 음 중 가장 오래된 음에서 모터 하나를 떼어 냄
static int8_t stealUnison(uint8_t group, bool anyGroup) {
  int8_t bestM = -1;
  uint32_t bestStamp = 0xFFFFFFFFUL;
  for (uint8_t m = 0; m < NUM_MOTORS; m++) {
    const int8_t s = gMotor[m].slot;
    if (s < 0) continue;
    if (!anyGroup && MOTOR_GROUP[m] != group) continue;
    if (slotMotorCount(s) < 2) continue;
    if (gSlot[s].stamp < bestStamp) { bestStamp = gSlot[s].stamp; bestM = m; }
  }
  if (bestM >= 0) detachMotor(bestM);
  return bestM;
}

static void releaseSlot(int8_t s) {
  for (uint8_t m = 0; m < NUM_MOTORS; m++)
    if (gMotor[m].slot == s) detachMotor(m);
  gSlot[s].active = false;
}

static int8_t oldestSlot(int8_t except) {
  int8_t best = -1;
  for (uint8_t s = 0; s < NUM_MOTORS; s++) {
    if (!gSlot[s].active || (int8_t)s == except) continue;
    if (best < 0 || gSlot[s].stamp < gSlot[best].stamp) best = s;
  }
  return best;
}

// 쉬는 모터가 있으면 원하는 수(want)까지 겹쳐서 붙임. 다른 음을 뺏지는 않음
static void fillUnison(int8_t s) {
  while (slotMotorCount(s) < gSlot[s].want) {
    int8_t m = findFreeMotor(gSlot[s].group, false);
    if (m < 0) m = findFreeMotor(gSlot[s].group, true);
    if (m < 0) break;
    attachMotor(m, s);
  }
}

// 원하는 수보다 많으면 최근에 붙은 모터부터 뗌
static void trimUnison(int8_t s) {
  while (slotMotorCount(s) > gSlot[s].want) {
    int8_t newest = -1;
    for (uint8_t m = 0; m < NUM_MOTORS; m++)
      if (gMotor[m].slot == s && (newest < 0 || gMotor[m].stamp > gMotor[newest].stamp)) newest = m;
    detachMotor(newest);
  }
}

// 다른 울림통 모터를 빌려 쓰던 음을 제 울림통으로 옮김.
// 옮길 자리: 제 울림통의 빈 모터, 없으면 다른 음이 "겹침용으로 빌려 간" 모터를 돌려받음.
// (새 모터를 기존 모터와 위상을 맞춰 먼저 시작한 뒤 기존 모터를 끄므로 소리가 끊기지 않음)
#if USE_SPLIT
static int8_t borrowedExtra(uint8_t group, int8_t except) {
  for (uint8_t k = 0; k < NUM_MOTORS; k++) {
    const int8_t t = gMotor[k].slot;
    if (t < 0 || t == except || MOTOR_GROUP[k] != group) continue;
    if (gSlot[t].group != group && slotMotorCount(t) >= 2) return k;
  }
  return -1;
}
#endif

static void rehome() {
#if USE_SPLIT
  for (uint8_t m = 0; m < NUM_MOTORS; m++) {
    const int8_t s = gMotor[m].slot;
    if (s < 0 || MOTOR_GROUP[m] == gSlot[s].group) continue;
    int8_t to = findFreeMotor(gSlot[s].group, false);
    if (to < 0) {
      to = borrowedExtra(gSlot[s].group, s);
      if (to < 0) continue;
      detachMotor(to);
    }
    attachMotor(to, s);
    detachMotor(m);
  }
#endif
}

// 음이 끝나서 모터가 비면, 모터가 모자랐던 음들에 다시 나눠 줌 (최근 음부터)
static void redistribute() {
  rehome();
  bool used[NUM_MOTORS] = {false};
  for (;;) {
    int8_t pick = -1;
    for (uint8_t s = 0; s < NUM_MOTORS; s++) {
      if (!gSlot[s].active || used[s]) continue;
      if (pick < 0 || gSlot[s].stamp > gSlot[pick].stamp) pick = s;
    }
    if (pick < 0) return;
    used[pick] = true;
    fillUnison(pick);
  }
}

static uint8_t groupFor(uint8_t ch, uint8_t note) {
#if USE_SPLIT
  if (BASS_CHANNEL_MASK & (1u << ch)) return GROUP_BASS;
  return note < SPLIT_NOTE ? GROUP_BASS : GROUP_MELODY;
#else
  (void)ch; (void)note;
  return GROUP_MELODY;
#endif
}

static uint8_t wantFor(uint8_t velocity) {
#if VELOCITY_UNISON
  uint8_t w = 1 + (uint8_t)(((uint16_t)velocity * UNISON_MAX) / 128);
  return w > UNISON_MAX ? UNISON_MAX : w;
#else
  (void)velocity;
  return UNISON_MAX;
#endif
}

static void noteOn(uint8_t ch, uint8_t note, uint8_t velocity) {
  // 같은 채널·같은 음이 이미 울리는 중이면 세기만 다시 반영
  for (uint8_t s = 0; s < NUM_MOTORS; s++) {
    if (gSlot[s].active && gSlot[s].ch == ch && gSlot[s].note == note) {
      gSlot[s].want = wantFor(velocity);
      gSlot[s].stamp = ++gStamp;
      trimUnison(s);
      redistribute();          // 줄어든 경우 남는 모터를 다른 음에
      return;
    }
  }

  // 빈 슬롯 (없으면 가장 오래된 음을 끝냄)
  int8_t s = -1;
  for (uint8_t i = 0; i < NUM_MOTORS; i++)
    if (!gSlot[i].active) { s = i; break; }
  if (s < 0) { s = oldestSlot(-1); releaseSlot(s); }

  const uint8_t g = groupFor(ch, note);
  gSlot[s].active = true;
  gSlot[s].ch = ch;
  gSlot[s].note = note;
  gSlot[s].want = wantFor(velocity);
  gSlot[s].group = g;
  gSlot[s].stamp = ++gStamp;

  // 첫 모터: 같은 통의 빈 모터 → 같은 통의 겹친 모터 → 다른 통의 빈 모터
  //          → 다른 통의 겹친 모터 → 가장 오래된 음을 뺏음
  int8_t m = findFreeMotor(g, false);
  if (m < 0) m = stealUnison(g, false);
  if (m < 0) m = findFreeMotor(g, true);
  if (m < 0) m = stealUnison(g, true);
  if (m < 0) {
    const int8_t o = oldestSlot(s);
    if (o >= 0) {
      releaseSlot(o);
      m = findFreeMotor(g, false);
      if (m < 0) m = findFreeMotor(g, true);
    }
  }
  if (m < 0) { gSlot[s].active = false; return; }
  attachMotor(m, s);
  redistribute();              // 새 음부터 겹침을 채우고, 뺏긴 음에서 남은 모터도 다시 나눔
}

static void noteOff(uint8_t ch, uint8_t note) {
  bool changed = false;
  for (uint8_t s = 0; s < NUM_MOTORS; s++) {
    if (gSlot[s].active && gSlot[s].ch == ch && gSlot[s].note == note) {
      releaseSlot(s);
      changed = true;
    }
  }
  if (changed) redistribute();
}

static void channelNotesOff(uint8_t ch) {
  for (uint8_t s = 0; s < NUM_MOTORS; s++)
    if (gSlot[s].active && gSlot[s].ch == ch) releaseSlot(s);
  redistribute();
}

static void allNotesOff() {
  for (uint8_t s = 0; s < NUM_MOTORS; s++)
    if (gSlot[s].active) releaseSlot(s);
}

static void pitchBend(uint8_t ch, int16_t value) {
  gBend[ch] = value;
  for (uint8_t m = 0; m < NUM_MOTORS; m++) {
    const int8_t s = gMotor[m].slot;
    if (s >= 0 && gSlot[s].ch == ch)
      motorSetInc(m, freqToInc(noteToHz(gSlot[s].note, value)));
  }
}

// ---------------------------------------------------------------------
// 데모 곡 재생기 (성부 v → MIDI 채널 v)
// ---------------------------------------------------------------------
static bool gDemoActive = false;
static uint16_t gDemoRow = 0;
static uint32_t gDemoRowStart = 0;
static bool gDemoGapDone = false;
static uint8_t gDemoNote[DEMO_VOICES];

static uint8_t demoCell(uint16_t row, uint8_t v) {
  if (row >= DEMO_ROWS) return RE;
  return pgm_read_byte(&DEMO_SCORE[row][v]);
}

static void demoVoiceOff(uint8_t v) {
  if (gDemoNote[v]) noteOff(v, gDemoNote[v]);
  gDemoNote[v] = 0;
}

static void demoStartRow(uint16_t row) {
  gDemoRow = row;
  gDemoRowStart = millis();
  gDemoGapDone = false;
  for (uint8_t v = 0; v < DEMO_VOICES; v++) {
    const uint8_t cell = demoCell(row, v);
    if (cell == HO) continue;
    demoVoiceOff(v);
    if (cell != RE) {
      noteOn(v, cell, DEMO_VELOCITY[v]);
      gDemoNote[v] = cell;
    }
  }
}

static void demoStart() {
  allNotesOff();
  for (uint8_t v = 0; v < DEMO_VOICES; v++) gDemoNote[v] = 0;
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
    for (uint8_t v = 0; v < DEMO_VOICES; v++)
      if (demoCell(gDemoRow + 1, v) != HO) demoVoiceOff(v);
  }
}

#if TELEMETRY
static void sendHello() {
  Serial.print(F("#SO,1,"));
  Serial.print((int)NUM_MOTORS);
  Serial.print(',');
  for (uint8_t m = 0; m < NUM_MOTORS; m++) Serial.print((int)MOTOR_GROUP[m]);
  Serial.print(',');
  Serial.print((int)UNISON_MAX);
  Serial.print(',');
  Serial.print((int)(USE_SPLIT ? SPLIT_NOTE : 0));
  Serial.print(',');
  Serial.print((int)NOTE_MIN);
  Serial.print(',');
  Serial.print((int)NOTE_MAX);
  Serial.print(',');
  Serial.print((int)VELOCITY_UNISON);
  Serial.print('\n');
}

static void sendState() {
  static const char HEXD[] = "0123456789ABCDEF";
  char buf[2 + NUM_MOTORS * 4];
  uint8_t n = 0;
  buf[n++] = '@';
  for (uint8_t m = 0; m < NUM_MOTORS; m++) {
    const int8_t s = gMotor[m].slot;
    if (s < 0) {
      buf[n++] = '-'; buf[n++] = '-'; buf[n++] = '-'; buf[n++] = '-';
    } else {
      buf[n++] = HEXD[gSlot[s].note >> 4];
      buf[n++] = HEXD[gSlot[s].note & 0x0F];
      buf[n++] = HEXD[gSlot[s].ch & 0x0F];
      buf[n++] = HEXD[s & 0x0F];
    }
  }
  buf[n++] = '\n';
  Serial.write(buf, n);
}

static void telemetryUpdate() {
  const uint32_t now = millis();
  if ((gTeleDirty && now - gTeleLastMs >= 20) || now - gTeleLastMs >= 500) {
    sendState();
    gTeleDirty = false;
    gTeleLastMs = now;
  }
}
#endif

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
      else noteOn(ch, d0, d1);
      break;
    case 0x80:
      noteOff(ch, d0);
      break;
    case 0xB0:
      if (d0 == 120 || d0 == 123) channelNotesOff(ch);   // All Sound/Notes Off
      else if (d0 == 121) pitchBend(ch, 0);               // Reset All Controllers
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
#if TELEMETRY
    if (b == 0xF9) { sendHello(); TELE_DIRTY(); return; }   // 정보 요청 (웹 앱)
#endif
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
    gStepOutReg[i] = portOutputRegister(digitalPinToPort(STEP_PINS[i]));
    gStepMask[i] = digitalPinToBitMask(STEP_PINS[i]);
#if REVERSE_EVERY_STEPS > 0
    gDirPinReg[i] = portInputRegister(digitalPinToPort(DIR_PINS[i]));
    gDirMask[i] = digitalPinToBitMask(DIR_PINS[i]);
#endif
    gInc[i] = 0;
    gPhase[i] = 0;
    gMotor[i].slot = -1;
    gMotor[i].stamp = 0;
    gSlot[i].active = false;
  }
#if ENABLE_PIN >= 0
  pinMode(ENABLE_PIN, OUTPUT);
  digitalWrite(ENABLE_PIN, HIGH);   // 시작 시 비활성
#endif
  gDriversOn = false;

  Serial.begin(SERIAL_BAUD);
#if TELEMETRY
  sendHello();
#endif
  setupTimer1();

#if DEMO_ON_BOOT
  delay(500);
  demoStart();
#endif
}

void loop() {
  while (Serial.available() > 0) midiByte((uint8_t)Serial.read());

  demoUpdate();
#if TELEMETRY
  telemetryUpdate();
#endif

  // 한동안 소리가 없으면 드라이버를 꺼서 발열·고주파 잡음 줄이기
  if (gDriversOn && millis() - gLastSoundMs > IDLE_DISABLE_MS) {
    bool anyActive = false;
    for (uint8_t i = 0; i < NUM_MOTORS; i++) anyActive |= (gMotor[i].slot >= 0);
    if (!anyActive) driversEnable(false);
  }
}
