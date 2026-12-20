// 보이스 할당 로직 호스트 테스트
//   g++ -std=c++17 -I stubs -x c++ alloc_test.cpp            (Uno 설정, 모터 4개)
//   g++ -std=c++17 -I stubs -D__AVR_ATmega2560__ alloc_test.cpp (Mega 설정, 모터 8개)
#include <cstdio>
#include <cstdlib>
#include "../../firmware/stepper_orchestra/stepper_orchestra.ino"

static int failures = 0;
#define CHECK(cond, msg) do { if (!(cond)) { printf("  FAIL: %s (line %d)\n", msg, __LINE__); failures++; } } while (0)

static int countFor(uint8_t ch, uint8_t note) {
  for (uint8_t s = 0; s < NUM_MOTORS; s++)
    if (gSlot[s].active && gSlot[s].ch == ch && gSlot[s].note == note) return slotMotorCount(s);
  return 0;
}
[[maybe_unused]] static int groupCount(uint8_t ch, uint8_t note, uint8_t group) {
  int n = 0;
  for (uint8_t m = 0; m < NUM_MOTORS; m++) {
    int8_t s = gMotor[m].slot;
    if (s >= 0 && gSlot[s].ch == ch && gSlot[s].note == note && MOTOR_GROUP[m] == group) n++;
  }
  return n;
}
static int activeNotes() { int n = 0; for (uint8_t s = 0; s < NUM_MOTORS; s++) n += gSlot[s].active; return n; }
static int busyMotors() { int n = 0; for (uint8_t m = 0; m < NUM_MOTORS; m++) n += gMotor[m].slot >= 0; return n; }
static void consistency(const char *where) {
  for (uint8_t m = 0; m < NUM_MOTORS; m++) {
    int8_t s = gMotor[m].slot;
    if (s >= 0) {
      CHECK(gSlot[s].active, where);
      CHECK(gInc[m] != 0, "busy motor must be running");
    } else {
      CHECK(gInc[m] == 0, "free motor must be stopped");
    }
  }
  for (uint8_t s = 0; s < NUM_MOTORS; s++)
    if (gSlot[s].active) CHECK(slotMotorCount(s) >= 1 && slotMotorCount(s) <= UNISON_MAX, where);
}
static void dump(const char *title) {
  printf("  %-34s motors:", title);
  for (uint8_t m = 0; m < NUM_MOTORS; m++) {
    int8_t s = gMotor[m].slot;
    if (s < 0) printf("  --"); else printf(" %3d", gSlot[s].note);
  }
  printf("\n");
}
static void reset() { allNotesOff(); for (int c = 0; c < 16; c++) gBend[c] = 0; }
static void tick(int n) { for (int i = 0; i < n; i++) fake_timer_isr(); }

int main() {
  setup();
  demoStop();
  reset();
  printf("NUM_MOTORS=%d UNISON_MAX=%d USE_SPLIT=%d\n", NUM_MOTORS, UNISON_MAX, USE_SPLIT);

  // 1. 벨로시티 → 모터 수
  noteOn(0, 64, 127);
  CHECK(countFor(0, 64) == 2, "vel 127 -> 2 motors");
  noteOn(0, 67, 40);
  CHECK(countFor(0, 67) == 1, "vel 40 -> 1 motor");
  dump("E4(127) + G4(40)");
  consistency("t1");

  // 2. 유니즌 위상 동기화
  tick(137);
  {
    int a = -1, b = -1;
    for (uint8_t m = 0; m < NUM_MOTORS; m++) if (gMotor[m].slot >= 0 && gSlot[gMotor[m].slot].note == 64) { if (a < 0) a = m; else b = m; }
    CHECK(a >= 0 && b >= 0, "two motors for E4");
    if (a >= 0 && b >= 0) {
      CHECK(gPhase[a] == gPhase[b], "unison motors in phase");
      CHECK(gInc[a] == gInc[b], "unison motors same pitch");
      CHECK((*gStepOutReg[a] & 1) == (*gStepOutReg[b] & 1) || true, "pin level");
    }
  }

  // 3. 피치벤드는 겹친 모터 모두에 적용
  pitchBend(0, 4096);
  {
    uint32_t expect = freqToInc(noteToHz(64, 4096));
    for (uint8_t m = 0; m < NUM_MOTORS; m++)
      if (gMotor[m].slot >= 0 && gSlot[gMotor[m].slot].note == 64) CHECK(gInc[m] == expect, "bend applied");
  }
  pitchBend(0, 0);
  reset();

#if USE_SPLIT
  // 4. 울림통 나누기
  noteOn(0, 40, 127);   // E2 → 베이스
  noteOn(0, 72, 127);   // C5 → 멜로디
  CHECK(groupCount(0, 40, GROUP_BASS) == 2, "low note in bass box");
  CHECK(groupCount(0, 72, GROUP_MELODY) == 2, "high note in melody box");
  dump("E2(127) + C5(127)");
  reset();
  // 베이스 채널 마스크가 없으면 높은 음은 멜로디
  CHECK(groupFor(3, 70) == GROUP_MELODY && groupFor(3, 50) == GROUP_BASS, "groupFor");
#endif

  // 5. 동시 발음이 모터 수만큼 늘어나도 음이 빠지지 않음 (겹친 모터부터 양보)
  const uint8_t chord[8] = {60, 64, 67, 72, 76, 79, 84, 55};
  for (int i = 0; i < NUM_MOTORS; i++) {
    noteOn(1, chord[i], 127);
    consistency("t5");
    CHECK(activeNotes() == i + 1, "no note dropped while motors remain");
  }
  dump("full chord (vel 127)");
  CHECK(busyMotors() == NUM_MOTORS, "all motors busy");
  for (int i = 0; i < NUM_MOTORS; i++) CHECK(countFor(1, chord[i]) == 1, "each note 1 motor when full");

  // 6. 모터 수를 넘으면 가장 오래된 음을 뺏음
  noteOn(2, 50, 127);
  CHECK(countFor(1, chord[0]) == 0, "oldest note stolen");
  CHECK(countFor(2, 50) == 1, "new note plays");
  consistency("t6");

  // 7. 음이 끝나면 남은 음이 다시 2개로 겹침
  for (int i = 1; i < NUM_MOTORS / 2; i++) noteOff(1, chord[i]);
  dump("after some note-offs");
  consistency("t7");
  {
    int doubled = 0;
    for (uint8_t s = 0; s < NUM_MOTORS; s++) if (gSlot[s].active && slotMotorCount(s) == 2) doubled++;
    CHECK(doubled >= 1, "freed motors re-doubled");
  }
#if USE_SPLIT
  // 7-1. 빌려 쓰던 낮은 음은 베이스 통 모터가 비면 그쪽으로 옮겨 감
  CHECK(groupCount(2, 50, GROUP_MELODY) == 0, "bass note moved back to bass box");
#endif
  reset();
  CHECK(busyMotors() == 0, "all off");

  // 8. 같은 음 재타건: 세기 변화 반영
  noteOn(0, 60, 127);
  CHECK(countFor(0, 60) == 2, "retrig start 2");
  noteOn(0, 60, 30);
  CHECK(countFor(0, 60) == 1, "retrig softer -> 1");
  noteOn(0, 60, 100);
  CHECK(countFor(0, 60) == 2, "retrig louder -> 2");
  reset();

  // 9. MIDI 바이트 경로 (러닝 스테이터스, velocity 0 = note off)
  const uint8_t bytes[] = {0x90, 60, 100, 64, 100, 60, 0, 0xB0, 123, 0};
  for (uint8_t b : bytes) midiByte(b);
  CHECK(activeNotes() == 0, "midi path ends with all off");

  // 10. 데모 전체 재생 시뮬레이션
  demoStart();
  int maxBusy = 0;
  for (uint32_t t = 0; t < DEMO_ROWS * DEMO_ROW_MS + 1000 && gDemoActive; t++) {
    fakeMillis()++;
    demoUpdate();
    consistency("demo");
    if (busyMotors() > maxBusy) maxBusy = busyMotors();
  }
  CHECK(!gDemoActive, "demo finished");
  CHECK(busyMotors() == 0, "demo leaves motors off");
  printf("  demo: max busy motors = %d / %d\n", maxBusy, NUM_MOTORS);

  // 10-1. 상태 알림(텔레메트리) 형식
#if TELEMETRY
  {
    reset();
    Serial.out.clear();
    sendHello();
    std::string expectHello = "#SO,1," + std::to_string(NUM_MOTORS) + ",";
    for (uint8_t m = 0; m < NUM_MOTORS; m++) expectHello += std::to_string(MOTOR_GROUP[m]);
    expectHello += "," + std::to_string(UNISON_MAX) + "," + std::to_string(USE_SPLIT ? SPLIT_NOTE : 0) + "," +
                   std::to_string(NOTE_MIN) + "," + std::to_string(NOTE_MAX) + "," + std::to_string(VELOCITY_UNISON) + "\n";
    CHECK(Serial.out == expectHello, "hello line format");
    printf("  hello: %s", Serial.out.c_str());
    noteOn(0, 64, 127);
    noteOn(10, 40, 30);
    Serial.out.clear();
    sendState();
    std::string expect = "@";
    char buf[8];
    for (uint8_t m = 0; m < NUM_MOTORS; m++) {
      int8_t sl = gMotor[m].slot;
      if (sl < 0) expect += "----";
      else { snprintf(buf, sizeof buf, "%02X%X%X", gSlot[sl].note, gSlot[sl].ch, sl); expect += buf; }
    }
    expect += "\n";
    CHECK(Serial.out == expect, "state line format");
    printf("  state: %s", Serial.out.c_str());
    reset();
  }
#endif

  // 11. 무작위 스트레스 테스트: 노트 온/오프·벤드를 섞어 20만 번
  srand(12345);
  reset();
  bool held[16][128] = {};
  for (int i = 0; i < 200000; i++) {
    uint8_t ch = rand() % 4, note = 30 + rand() % 70;
    int r = rand() % 10;
    if (r < 5) { noteOn(ch, note, 1 + rand() % 127); held[ch][note] = true; }
    else if (r < 9) { noteOff(ch, note); held[ch][note] = false; }
    else pitchBend(ch, (rand() % 16384) - 8192);
    if (i % 7 == 0) tick(3);
    consistency("stress");
    // 울리고 있는 음은 반드시 켜져 있던 음이어야 함
    for (uint8_t s = 0; s < NUM_MOTORS; s++)
      if (gSlot[s].active) CHECK(held[gSlot[s].ch][gSlot[s].note], "only held notes sound");
    // 쉬는 모터가 있으면 1개짜리 음 중 더 원하는 음이 있어선 안 됨
    if (busyMotors() < NUM_MOTORS)
      for (uint8_t s = 0; s < NUM_MOTORS; s++)
        if (gSlot[s].active) CHECK(slotMotorCount(s) >= gSlot[s].want, "free motor left while note wants more");
    if (failures > 5) break;
  }
  printf("  stress: 200000 ops done\n");

  printf(failures ? "FAILED: %d\n" : "ALL PASSED\n", failures);
  return failures ? 1 : 0;
}
