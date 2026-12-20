#!/usr/bin/env python3
"""Stepper Orchestra MIDI 플레이어.

MIDI 파일(또는 실시간 MIDI 키보드 입력)을 USB 시리얼로 아두이노에 보낸다.
아두이노 펌웨어가 표준 MIDI 바이트를 해석해서 모터에 음을 배정한다.

사용 예:
    python play_midi.py --list-ports
    python play_midi.py song.mid --port COM5
    python play_midi.py song.mid --port /dev/ttyACM0 --transpose -12 --speed 0.9
    python play_midi.py song.mid --info              # 음역/최대 동시음 분석만
    python play_midi.py --port COM5 --demo           # 내장 데모곡 재생
    python play_midi.py --port COM5 --live "My Keyboard"   # 실시간 연주
"""
from __future__ import annotations

import argparse
import sys
import time

import mido

DRUM_CHANNEL = 9  # MIDI 10번 채널(0부터 세면 9)
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def note_name(n: int) -> str:
    return f"{NOTE_NAMES[n % 12]}{n // 12 - 1}"


def parse_channels(text: str | None) -> set[int] | None:
    if not text:
        return None
    # 사용자는 1~16으로 입력, 내부는 0~15
    return {int(x) - 1 for x in text.split(",") if x.strip()}


class Filter:
    def __init__(self, transpose: int, keep_drums: bool, channels: set[int] | None):
        self.transpose = transpose
        self.keep_drums = keep_drums
        self.channels = channels

    def __call__(self, msg: mido.Message) -> mido.Message | None:
        if msg.type not in ("note_on", "note_off", "pitchwheel", "control_change"):
            return None
        if msg.channel == DRUM_CHANNEL and not self.keep_drums:
            return None
        if self.channels is not None and msg.channel not in self.channels:
            return None
        if msg.type in ("note_on", "note_off") and self.transpose:
            note = msg.note + self.transpose
            if not 0 <= note <= 127:
                return None
            msg = msg.copy(note=note)
        return msg


def analyze(path: str, flt: Filter) -> None:
    mid = mido.MidiFile(path)
    active: dict[tuple[int, int], int] = {}
    max_poly = 0
    lo, hi = 127, 0
    per_channel: dict[int, int] = {}
    for msg in mid:
        m = flt(msg) if not msg.is_meta else None
        if m is None or m.type not in ("note_on", "note_off"):
            continue
        key = (m.channel, m.note)
        if m.type == "note_on" and m.velocity > 0:
            active[key] = active.get(key, 0) + 1
            lo, hi = min(lo, m.note), max(hi, m.note)
            per_channel[m.channel] = per_channel.get(m.channel, 0) + 1
        elif active.get(key):
            active[key] -= 1
        max_poly = max(max_poly, sum(active.values()))
    print(f"파일: {path}")
    print(f"길이: {mid.length:.1f}초")
    if hi >= lo:
        print(f"음역: {note_name(lo)}({lo}) ~ {note_name(hi)}({hi})")
    print(f"최대 동시 발음 수: {max_poly}  → 이만큼 모터가 있으면 음이 빠지지 않음")
    for ch in sorted(per_channel):
        print(f"  채널 {ch + 1:2d}: 노트 {per_channel[ch]}개")


def open_serial(port: str, baud: int):
    import serial  # pyserial

    ser = serial.Serial(port, baud, timeout=0)
    time.sleep(2.0)  # Uno는 포트를 열면 리셋되므로 부트로더가 끝날 때까지 대기
    ser.reset_input_buffer()
    return ser


def all_notes_off(ser) -> None:
    for ch in range(16):
        ser.write(bytes([0xB0 | ch, 123, 0]))
    ser.write(bytes([0xFC]))
    ser.flush()


def play_file(ser, path: str, flt: Filter, speed: float) -> None:
    mid = mido.MidiFile(path)
    print(f"재생: {path} ({mid.length / speed:.1f}초). Ctrl+C로 정지")
    start = time.perf_counter()
    t = 0.0
    for msg in mid:  # 트랙 병합 + 템포 반영된 초 단위 delta
        t += msg.time / speed
        if msg.is_meta:
            continue
        out = flt(msg)
        if out is None:
            continue
        wait = start + t - time.perf_counter()
        if wait > 0:
            time.sleep(wait)
        ser.write(bytes(out.bytes()))


def play_live(ser, name: str, flt: Filter) -> None:
    print(f"실시간 입력: {name}. Ctrl+C로 정지")
    with mido.open_input(name) as port:
        for msg in port:
            out = flt(msg)
            if out is not None:
                ser.write(bytes(out.bytes()))


def main() -> int:
    ap = argparse.ArgumentParser(description="Stepper Orchestra MIDI 플레이어")
    ap.add_argument("midi", nargs="?", help="재생할 .mid 파일")
    ap.add_argument("--port", help="아두이노 시리얼 포트 (예: COM5, /dev/ttyACM0)")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--transpose", type=int, default=0, help="반음 단위 이조 (예: -12)")
    ap.add_argument("--speed", type=float, default=1.0, help="재생 속도 배율")
    ap.add_argument("--channels", help="재생할 MIDI 채널만 (1~16, 예: 1,2,4)")
    ap.add_argument("--keep-drums", action="store_true", help="10번 드럼 채널도 보냄")
    ap.add_argument("--info", action="store_true", help="파일 분석만 하고 종료")
    ap.add_argument("--demo", action="store_true", help="펌웨어 내장 데모곡 재생")
    ap.add_argument("--live", metavar="INPUT", help="MIDI 입력 장치 이름 (실시간 연주)")
    ap.add_argument("--list-ports", action="store_true", help="시리얼 포트 목록")
    ap.add_argument("--list-inputs", action="store_true", help="MIDI 입력 장치 목록")
    args = ap.parse_args()

    flt = Filter(args.transpose, args.keep_drums, parse_channels(args.channels))

    if args.list_ports:
        from serial.tools import list_ports

        for p in list_ports.comports():
            print(f"{p.device}\t{p.description}")
        return 0
    if args.list_inputs:
        for name in mido.get_input_names():
            print(name)
        return 0
    if args.info:
        if not args.midi:
            ap.error("--info 에는 MIDI 파일이 필요합니다")
        analyze(args.midi, flt)
        return 0
    if not args.port:
        ap.error("--port 를 지정하세요 (--list-ports 로 확인)")
    if args.speed <= 0:
        ap.error("--speed 는 0보다 커야 합니다")

    ser = open_serial(args.port, args.baud)
    try:
        if args.demo:
            ser.write(bytes([0xFA]))
            print("데모 재생 명령을 보냈습니다.")
        elif args.live:
            play_live(ser, args.live, flt)
        elif args.midi:
            play_file(ser, args.midi, flt, args.speed)
            time.sleep(0.3)
        else:
            ap.error("MIDI 파일, --demo, --live 중 하나를 지정하세요")
    except KeyboardInterrupt:
        print("\n정지")
    finally:
        if not args.demo:
            all_notes_off(ser)
        ser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
