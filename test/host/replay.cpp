// 표준입력의 명령을 펌웨어 보이스 할당에 넣고, 매번 모터 상태를 출력.
// 웹 앱의 자바스크립트 포팅(docs/app/js/allocator.js)과 결과를 비교하는 데 사용.
//   명령: on <ch> <note> <vel> | off <ch> <note> | bend <ch> <value> | cc <ch> <num> | all
#include <cstdio>
#include <cstring>
#include "../../firmware/stepper_orchestra/stepper_orchestra.ino"

int main() {
  setup();
  demoStop();
  allNotesOff();
  // 부팅 데모가 남긴 순서값을 지워 처음 상태로 (자바스크립트 쪽과 같은 출발점)
  for (uint8_t m = 0; m < NUM_MOTORS; m++) gMotor[m].stamp = 0;
  for (uint8_t s = 0; s < NUM_MOTORS; s++) gSlot[s].stamp = 0;
  gStamp = 0;
  char cmd[16];
  int a, b, c;
  while (scanf("%15s", cmd) == 1) {
    if (!strcmp(cmd, "on")) { if (scanf("%d %d %d", &a, &b, &c) != 3) break; handleMessage(0x90, a, b, c); }
    else if (!strcmp(cmd, "off")) { if (scanf("%d %d", &a, &b) != 2) break; handleMessage(0x80, a, b, 0); }
    else if (!strcmp(cmd, "bend")) { if (scanf("%d %d", &a, &b) != 2) break; pitchBend(a, b); }
    else if (!strcmp(cmd, "cc")) { if (scanf("%d %d", &a, &b) != 2) break; handleMessage(0xB0, a, b, 0); }
    else if (!strcmp(cmd, "all")) { allNotesOff(); }
    for (uint8_t m = 0; m < NUM_MOTORS; m++) {
      const int8_t s = gMotor[m].slot;
      if (s < 0) printf(m ? " -" : "-");
      else printf(m ? " %d:%d:%d" : "%d:%d:%d", gSlot[s].note, gSlot[s].ch, s);
    }
    printf("\n");
  }
  return 0;
}
