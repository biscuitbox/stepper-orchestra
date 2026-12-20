# Stepper Orchestra 🎵

스테퍼모터 여러 개의 **진동**으로 음악을 연주하고, 울림통 구조로 소리를 **최대한 크게** 키우는 장치입니다.

- 펌웨어: **Arduino Mega + 모터 8개(울림통 2개)** 또는 Arduino Uno + CNC Shield V3 + 모터 4개. 보드를 자동으로 구분
- 음량: 건반 세기(벨로시티)가 크면 같은 음을 모터 2개가 같이 연주. 모터가 모자라면 겹친 모터부터 양보해서 음이 빠지지 않음
- 입력: PC에서 MIDI 파일 재생, MIDI 키보드 실시간 연주, 또는 전원만 넣으면 내장 데모곡(「환희의 송가」)
- 증폭: 울림판 + 헬름홀츠 울림통 + (선택) 혼 / 피에조 픽업

![시제품 3D 그림](docs/prototype/images/front.png)

시제품 3D 모델: [정면](docs/prototype/images/front.png) · [위](docs/prototype/images/top.png) · [모터 확대](docs/prototype/images/detail.png) · [뒤(전자부)](docs/prototype/images/rear.png) · [옆](docs/prototype/images/side.png) · 돌려 보기: `docs/prototype/prototype.html` 을 내려받아 브라우저로 열기

**조립 도면 · 재단 목록:** [docs/build/](docs/build/) — 나무만 사용(알루미늄 프로파일·거치대 없음): 합판 재단표, 각재 20 × 20 · 30 × 30, A3 도면 5장([PDF](docs/build/drawings.pdf))

## 웹 연주기 🎹

**https://biscuitbox.github.io/stepper-orchestra/** — 설치 없이 브라우저에서 연주하고, 모터마다 무슨 음을 내는지 실시간으로 봅니다.

![웹 연주기](docs/app/screenshot.png)

- **USB로 장치 연결** (PC의 크롬·엣지): 아두이노에 펌웨어를 올리고 버튼만 누르면 연결. `play_midi.py` 없이 바로 연주
- **연주 상태 표시**: 울림통 배치 그대로 모터를 그려서, 어느 모터가 어떤 음을 내는지, 어떤 모터끼리 겹쳐서(×2) 크게 내는지, 실제 회전 속도까지 보여 줌
  - 장치가 연결돼 있으면 펌웨어가 보내는 **실제 상태**, 없으면 펌웨어와 똑같은 배정 로직으로 **시뮬레이션**
- **MIDI 파일** 열기(끌어다 놓기), 속도·이조·채널 선택, **모터별 연주 기록**(피아노 롤)
- **화면 건반·PC 키보드·MIDI 키보드**로 실시간 연주, 세기에 따라 모터 1~2개
- **컴퓨터 스피커로 미리듣기**: 장치 없이도 소리를 들어 볼 수 있음

깃허브 페이지 설정(Settings → Pages)은 Branch `main` 에 폴더를 `/docs` 나 `/ (root)` 중 아무거나 골라도 열립니다. 루트로 하면 주소가 `…/docs/app/` 로 바뀝니다.

웹 앱 소스는 `docs/app/` 에 있고, 빌드 없이 그대로 동작합니다. 직접 띄우려면 `docs` 폴더에서 `python3 -m http.server` 후 `http://localhost:8000/app/` (USB 연결은 https나 localhost에서만 됨).

## 동작 원리

스테퍼모터는 STEP 신호 펄스 하나마다 회전자가 한 칸씩 "툭" 움직이고, 그 반작용으로 몸체가 진동합니다.
**초당 스텝 수 = 소리의 주파수**이므로, 초당 440번 스텝을 주면 라(A4, 440 Hz) 소리가 납니다.

```
 MIDI 노트 69 (A4) → 440 Hz → 초당 440 스텝 → 모터 몸체가 440 Hz로 진동 → "라~"
```

펌웨어는 타이머 인터럽트(Uno 40 kHz, Mega 25 kHz) 안에서 모터마다 32비트 위상 누산기(DDS)를 돌려 STEP 핀을 토글합니다.
그래서 높은 음에서도 평균 음정이 정확하고, 피치벤드(글리산도)도 매끄럽게 됩니다.

## 폴더 구조

```
firmware/stepper_orchestra/   아두이노 스케치 (Arduino IDE로 열기)
  ├─ stepper_orchestra.ino     메인: 타이머 ISR, MIDI 파서, 보이스 할당, 데모 재생
  ├─ config.h                  보드별 핀·모터 수, 울림통 나누기, 유니즌, 음역 설정
  └─ demo_song.h               내장 데모곡 (트래커 형식)
tools/
  ├─ play_midi.py              PC → 아두이노 MIDI 전송 (파일 / 실시간 키보드)
  └─ acoustic_calc.py          울림통·사운드홀·혼 치수 계산기
docs/
  ├─ app/                      ★ 웹 연주기 (Web Serial · 연주 상태 표시 · 시뮬레이션)
  ├─ hardware.md               부품 목록, 배선, 드라이버 전류 설정, 안전
  ├─ acoustic-design.md        ★ 소리 증폭 구조 설계 (울림판/울림통/혼/픽업)
  ├─ prototype/                시제품 3D 모델 (scene.js 소스, prototype.html, 렌더링 그림)
  └─ build/                    조립 도면 · 재단 목록 (make_drawings.py → drawings.pdf/html)
test/host/                     PC에서 돌리는 보이스 할당 테스트
test/crosscheck.sh             펌웨어(C)와 웹 앱(JS)의 배정 결과 비교
```

## 빠른 시작

### 1. 하드웨어 조립
[docs/hardware.md](docs/hardware.md) 참고. 핵심만:
1. Uno 위에 CNC Shield, 그 위에 드라이버 4개 (방향 주의)
2. **마이크로스텝 점퍼 모두 제거** (풀스텝 = 가장 큰 소리)
3. A축 점퍼: `A.STEP→D12`, `A.DIR→D13`
4. 드라이버 전류(Vref)를 모터 정격의 70~90%로 설정
5. 12~24 V 전원 연결

### 2. 펌웨어 업로드
1. Arduino IDE에서 `firmware/stepper_orchestra/stepper_orchestra.ino` 열기
2. 보드: Arduino Uno 선택 → 업로드
3. 업로드가 끝나면 0.5초 뒤 데모곡이 자동 연주됩니다

> 별도 라이브러리가 필요 없습니다. (Timer1을 직접 쓰므로 Servo 라이브러리와는 함께 쓸 수 없습니다)

### 3. MIDI 파일 연주

```bash
pip install -r tools/requirements.txt
```

```bash
python tools/play_midi.py --list-ports
```

```bash
python tools/play_midi.py song.mid --info
```

```bash
python tools/play_midi.py song.mid --port COM5
```

| 옵션 | 설명 |
|---|---|
| `--transpose -12` | 한 옥타브 내려서 재생 (모터는 C2~C6 음역이 좋음) |
| `--speed 0.8` | 80% 속도 |
| `--channels 1,2` | 특정 MIDI 채널만 재생 (멜로디만 등) |
| `--keep-drums` | 10번 드럼 채널도 보냄 (기본은 제외) |
| `--info` | 음역과 최대 동시 발음 수 분석 → 모터가 몇 개 필요한지 확인 |
| `--demo` | 내장 데모곡 재생 |
| `--live "장치이름"` | MIDI 키보드로 실시간 연주 (`--list-inputs` 로 이름 확인, `pip install python-rtmidi` 필요) |

펌웨어가 표준 MIDI 바이트를 그대로 받으므로 **Hairless MIDI↔Serial Bridge** 같은 프로그램으로 DAW(큐베이스, FL Studio 등)에서 직접 연주해도 됩니다. (보드레이트 115200)

## 소리를 크게 만드는 구조 (요약)

자세한 설계와 치수는 **[docs/acoustic-design.md](docs/acoustic-design.md)** 를 보세요.

```
 모터 ──단단한 금속 브래킷──▶ 얇고 가벼운 상판(4mm 합판) ──▶ 20 L 울림통(공명 ≈100Hz) ──▶ 사운드홀 Ø80
                                                                          └─(선택) 혼 / 피에조 픽업 + 앰프
```

1. **모터 축을 상판과 평행하게 눕혀서** L브래킷으로 고정 — 토크 반작용이 판을 위아래로 밀어 가장 크게 울림
2. **고무 댐퍼 금지**, 볼트로 단단히. 고무발은 울림통 바닥에만
3. 상판은 **가볍고 단단하게**(3~4 mm), 옆판·뒤판은 **무겁고 단단하게**(12 mm)
4. 모터는 상판 중앙이 아닌 **1/3~1/4 지점**에 배치
5. 울림통 450×300×150 mm(내부) + 사운드홀 Ø80 mm → 약 100 Hz 공명으로 약한 저음 보강
6. 더 크게: 중·고음은 **지수 혼**, 공연 음량은 **피에조 픽업 + 기타앰프**

## 설정 (config.h)

| 항목 | 기본값 | 설명 |
|---|---|---|
| `NUM_MOTORS` | Mega 8 / Uno 4 | 보드에 따라 자동 |
| `UNISON_MAX` | 2 | 한 음에 쓸 수 있는 최대 모터 수 |
| `VELOCITY_UNISON` | 1 | 1: 벨로시티로 모터 수 결정 (1~63 → 1개, 64~127 → 2개). 0: 항상 최대 |
| `USE_SPLIT` | Mega 1 / Uno 0 | 음높이로 울림통 나누기 (모터 0~3 멜로디 통, 4~7 베이스 통) |
| `SPLIT_NOTE` | 55 (G3) | 이 음보다 낮으면 베이스 통 |
| `BASS_CHANNEL_MASK` | 0 | 음높이와 상관없이 베이스 통으로 보낼 MIDI 채널 |
| `NOTE_MIN` / `NOTE_MAX` | 36 / 84 | 이 범위를 벗어난 음은 옥타브를 접어서 연주 |
| `TICK_HZ` | Mega 25000 / Uno 40000 | 인터럽트 주파수 |
| `REVERSE_EVERY_STEPS` | 0 | 0이면 계속 회전. 이동 범위가 제한된 장치는 왕복 스텝 수 지정 |
| `IDLE_DISABLE_MS` | 1500 | 무음이 지속되면 드라이버를 꺼서 발열 감소 |
| `DEMO_ON_BOOT` | 1 | 부팅 시 데모곡 재생 |

### 모터 배정 규칙
1. 새 음은 제 울림통(낮은 음은 베이스, 높은 음은 멜로디)의 쉬는 모터를 먼저 씀
2. 쉬는 모터가 없으면 **같은 음을 2개로 겹쳐 내던 음에서 1개를 양보받음** → 동시 발음 수가 줄지 않음
3. 그래도 없으면 다른 통 모터를 빌리고, 마지막으로 가장 오래된 음을 끔
4. 음이 끝나 모터가 비면, 빌려 쓰던 음은 제 통으로 돌아가고 모자랐던 음은 다시 2개로 겹침
5. 같은 음을 내는 모터끼리는 STEP 타이밍을 맞춰서 진동이 서로 보강되게 함

## 테스트

모터 배정 로직은 PC에서 시뮬레이션으로 확인할 수 있습니다 (무작위 노트 20만 개 포함).

```bash
cd test/host && g++ -std=c++17 -I stubs alloc_test.cpp -o test_uno && ./test_uno
```

```bash
cd test/host && g++ -std=c++17 -I stubs -D__AVR_ATmega2560__ alloc_test.cpp -o test_mega && ./test_mega
```

웹 앱의 자바스크립트 배정 로직이 펌웨어와 똑같이 동작하는지 무작위 명령 3만 개로 비교합니다 (g++, node, python3 필요).

```bash
test/crosscheck.sh
```

## 문제 해결

| 증상 | 원인 / 해결 |
|---|---|
| 소리가 너무 작음 | 마이크로스텝 점퍼 제거했는지, 드라이버가 TMC 계열이 아닌지, Vref 확인. 모터를 판에 고정 |
| 높은 음에서 "끼익"하고 음이 안 남 | 모터가 탈조(스텝 놓침). `NOTE_MAX` 낮추기, 전원 24V로, 전류 올리기 |
| 모터가 떨기만 하고 안 돎 | 코일 쌍이 잘못 연결됨. 2번·3번 선을 바꿔 보기 |
| 모터/드라이버가 너무 뜨거움 | Vref 낮추기, 방열판·팬 추가 |
| 일부 음이 빠짐 | 동시 발음 수가 모터 수보다 많음. `--info` 로 확인, `--channels` 로 줄이기 |
| 덜컹거리는 잡음 | [잡음 체크리스트](docs/acoustic-design.md#5-잡음덜컹거림-잡기-체크리스트) |

## 계산기

```bash
python tools/acoustic_calc.py helmholtz --width 450 --depth 300 --height 150 --hole 80 --top 4
```

```bash
python tools/acoustic_calc.py horn --cutoff 250 --throat 60
```

```bash
python tools/acoustic_calc.py notes --low 36 --high 84
```
