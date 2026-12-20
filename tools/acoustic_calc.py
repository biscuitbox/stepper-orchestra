#!/usr/bin/env python3
"""울림통 설계 계산기.

    python acoustic_calc.py helmholtz --width 450 --depth 300 --height 150 --hole 80 --top 4
    python acoustic_calc.py hole --volume 20 --target 98 --top 4
    python acoustic_calc.py horn --cutoff 250 --throat 60
    python acoustic_calc.py notes --low 36 --high 84

단위: 길이 mm, 부피 L, 주파수 Hz
"""
from __future__ import annotations

import argparse
import math

C = 343.0  # 음속 (m/s, 20°C)
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def note_name(n: int) -> str:
    return f"{NOTE_NAMES[n % 12]}{n // 12 - 1}"


def hz_to_note(f: float) -> str:
    n = round(69 + 12 * math.log2(f / 440.0))
    return note_name(n)


def note_hz(n: int) -> float:
    return 440.0 * 2 ** ((n - 69) / 12)


def helmholtz_hz(volume_l: float, hole_d_mm: float, plate_mm: float) -> float:
    """원형 사운드홀이 있는 상자의 헬름홀츠 공명 주파수.

    유효 목 길이 = 판 두께 + 1.7 * 반지름 (양쪽 개구 끝 보정)
    """
    v = volume_l / 1000.0
    r = hole_d_mm / 2000.0
    area = math.pi * r * r
    l_eff = plate_mm / 1000.0 + 1.7 * r
    return C / (2 * math.pi) * math.sqrt(area / (v * l_eff))


def hole_for_target(volume_l: float, target_hz: float, plate_mm: float) -> float:
    """목표 공명 주파수를 만드는 사운드홀 지름(mm)을 이분 탐색으로 구함."""
    lo, hi = 5.0, 400.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if helmholtz_hz(volume_l, mid, plate_mm) < target_hz:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def cmd_helmholtz(a) -> None:
    vol = a.width * a.depth * a.height / 1e6
    f = helmholtz_hz(vol, a.hole, a.top)
    print(f"내부 부피: {vol:.1f} L")
    print(f"사운드홀 지름 {a.hole:.0f} mm, 상판 {a.top} mm")
    print(f"헬름홀츠 공명: {f:.1f} Hz (≈ {hz_to_note(f)})")
    print("→ 이 주파수 부근(대략 ±반옥타브)의 저음이 크게 보강됩니다.")


def cmd_hole(a) -> None:
    d = hole_for_target(a.volume, a.target, a.top)
    print(f"부피 {a.volume} L, 목표 {a.target} Hz ({hz_to_note(a.target)}) → 사운드홀 지름 ≈ {d:.0f} mm")


def cmd_horn(a) -> None:
    """지수 혼(exponential horn): S(x) = S0 * exp(m x), m = 4π fc / c"""
    m = 4 * math.pi * a.cutoff / C
    s0 = math.pi * (a.throat / 2000.0) ** 2
    mouth_circ = C / a.cutoff               # 입구 둘레 ≈ 차단 주파수 파장
    mouth_d = mouth_circ / math.pi
    s_mouth = math.pi * (mouth_d / 2) ** 2
    length = math.log(s_mouth / s0) / m
    print(f"차단 주파수 {a.cutoff} Hz ({hz_to_note(a.cutoff)}) 지수 혼")
    print(f"  목(throat) 지름 : {a.throat:.0f} mm")
    print(f"  입(mouth) 지름  : {mouth_d * 1000:.0f} mm")
    print(f"  길이           : {length * 1000:.0f} mm")
    print("  단면 지름 프로파일:")
    steps = 6
    for i in range(steps + 1):
        x = length * i / steps
        d = 2 * math.sqrt(s0 * math.exp(m * x) / math.pi)
        print(f"    x = {x * 1000:5.0f} mm → 지름 {d * 1000:5.0f} mm")


def cmd_notes(a) -> None:
    print(" MIDI  음이름   주파수(Hz)  초당 스텝  (1.8° 모터 풀스텝 기준 RPM)")
    for n in range(a.low, a.high + 1):
        f = note_hz(n)
        rpm = f / 200 * 60
        print(f" {n:4d}  {note_name(n):5s}  {f:9.2f}   {f:8.1f}   {rpm:7.0f}")


def main() -> None:
    ap = argparse.ArgumentParser(description="울림통 설계 계산기")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("helmholtz", help="상자 치수 → 공명 주파수")
    p.add_argument("--width", type=float, required=True, help="내부 가로 mm")
    p.add_argument("--depth", type=float, required=True, help="내부 세로 mm")
    p.add_argument("--height", type=float, required=True, help="내부 높이 mm")
    p.add_argument("--hole", type=float, required=True, help="사운드홀 지름 mm")
    p.add_argument("--top", type=float, default=4.0, help="상판 두께 mm")
    p.set_defaults(func=cmd_helmholtz)

    p = sub.add_parser("hole", help="부피 + 목표 주파수 → 사운드홀 지름")
    p.add_argument("--volume", type=float, required=True, help="내부 부피 L")
    p.add_argument("--target", type=float, required=True, help="목표 공명 Hz")
    p.add_argument("--top", type=float, default=4.0, help="상판 두께 mm")
    p.set_defaults(func=cmd_hole)

    p = sub.add_parser("horn", help="지수 혼 치수")
    p.add_argument("--cutoff", type=float, required=True, help="차단 주파수 Hz")
    p.add_argument("--throat", type=float, required=True, help="목 지름 mm")
    p.set_defaults(func=cmd_horn)

    p = sub.add_parser("notes", help="음 ↔ 스텝 주파수 표")
    p.add_argument("--low", type=int, default=36)
    p.add_argument("--high", type=int, default=84)
    p.set_defaults(func=cmd_notes)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
