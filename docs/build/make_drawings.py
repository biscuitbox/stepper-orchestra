#!/usr/bin/env python3
"""Stepper Orchestra 조립 도면 생성기 (나무 울림통 버전).

합판·각재 재단 목록, 합판/각재 배치, 가공·조립 도면(A3 5장)을 drawings.html
하나로 만들고 README.md 도 함께 고칩니다. 치수는 docs/prototype/scene.js 와 같습니다.

    python3 make_drawings.py           # drawings.html + README.md
    python3 make_drawings.py --list    # 재단 목록만 터미널에 출력
"""
import argparse
import html
import math
import os
import sys

OUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(OUT, "..", "..", "tools"))
from acoustic_calc import helmholtz_hz  # noqa: E402

TODAY = "2026-12-20"

# ---------------------------------------------------------------------------
# 설계 치수 (mm) — docs/prototype/scene.js 와 같은 값
# ---------------------------------------------------------------------------
T = 12                        # 벽판·바닥판 합판 두께
W, D = 500, 360               # 울림통 바깥 크기 (상판·바닥판 크기)
IW, ID = W - 2 * T, D - 2 * T # 안쪽 476 x 336 (옆판 길이 = ID)
LIN = 20                      # 상판 받침 테두리 각재 20 x 20
FREE = T + LIN                # 상판이 자유롭게 진동하는 영역의 시작 (끝에서 32)
FOOT = 15                     # 고무발 높이
GAP = 60                      # 두 울림통 사이
BRIDGE, BB, BS = 120, 50, 30  # 나무 브리지 길이, 나사 위치 ±50, 단면 30 x 30
PLATE = (140, 30, 3)          # 브리지 받침판 (상판 안쪽)
INS_X = [round(22 + i * 456 / 7) for i in range(8)]   # 상판 볼트 = 테두리 각재 중심선(끝에서 22)
INS_D = [round(22 + i * 316 / 5) for i in range(6)]
FEET = [(40, 40), (460, 40), (40, 320), (460, 320)]  # 고무발 (x, 앞에서 d)

# 쐐기 받침 (멜로디 통): 18 mm 합판 300 x 150 을 대각선으로 잘라 2개
WEDGE_L, WEDGE_F, WEDGE_R = 300, 20, 130
TILT = math.atan2(WEDGE_R - WEDGE_F, WEDGE_L)       # ≈ 20.1°
WEDGE_X = [100, 400]                                  # 쐐기 중심 (울림통 x 기준)
K18 = 18
LIP_L, LIP_H = WEDGE_X[1] - WEDGE_X[0] + K18, 40     # 앞 턱 · 뒤 연결대 318 x 40
RUB = 3                                               # 고무 테이프
U0 = 9                                                # 울림통 앞 모서리 ↔ 앞 턱 뒷면

CABS = [
    dict(key="bass", name="베이스 울림통", Hw=180, topT=4, hole=70, hc=(390, 180), target=80,
         motors=[(150, 110), (320, 110), (180, 250), (350, 250)], base=4),
    dict(key="melody", name="멜로디 울림통", Hw=50, topT=3, hole=80, hc=(110, 180), target=170,
         motors=[(350, 110), (180, 110), (320, 250), (150, 250)], base=0),
]
ELEC = (360, 240)             # 전자부 판


def lining(c):
    """테두리 각재: 앞·뒤 IW, 옆 ID - 2*LIN. 모서리 블록: Hw - LIN."""
    return [(IW, 2), (ID - 2 * LIN, 2)], c["Hw"] - LIN


def volume_l(c):
    lin = LIN * LIN * (2 * IW + 2 * (ID - 2 * LIN))
    blocks = 4 * LIN * LIN * (c["Hw"] - LIN)
    return (IW * ID * c["Hw"] - lin - blocks) / 1e6


def res_hz(c):
    return helmholtz_hz(volume_l(c), c["hole"], c["topT"])


def top_holes():
    h = [(x, d) for d in (INS_D[0], INS_D[-1]) for x in INS_X]
    h += [(x, d) for x in (INS_X[0], INS_X[-1]) for d in INS_D[1:-1]]
    return h


def box_world(d, yl, zE, yE):
    """기울어진 울림통 로컬 (앞에서 깊이 d, 바닥에서 높이 yl) → 옆면 (z, y)."""
    co, si = math.cos(TILT), math.sin(TILT)
    return (zE + yl * si - d * co, yE + yl * co + d * si)


Y_EDGE = WEDGE_F + U0 * math.tan(TILT) + RUB / math.cos(TILT)   # 울림통 앞 모서리 높이

PLY = [  # 기호, 가로, 세로, 두께, 수량, 이름, 도면
    ("W1", W, CABS[0]["Hw"], 12, 2, "베이스 앞판·뒤판", "2"),
    ("W2", ID, CABS[0]["Hw"], 12, 2, "베이스 옆판", "2"),
    ("W3", W, CABS[1]["Hw"], 12, 2, "멜로디 앞판·뒤판", "2"),
    ("W4", ID, CABS[1]["Hw"], 12, 2, "멜로디 옆판", "2"),
    ("W5", W, D, 12, 2, "바닥판 (두 통 같음)", "4"),
    ("W6", ELEC[0], ELEC[1], 12, 1, "전자부 판", "5"),
    ("K1", WEDGE_L, 150, 18, 1, "쐐기 (대각선으로 잘라 2개)", "4"),
    ("K2", LIP_L, LIP_H, 18, 2, "쐐기 받침 앞 턱 · 뒤 연결대", "4"),
    ("T1", W, D, 4, 1, "베이스 상판", "3"),
    ("T2", W, D, 3, 1, "멜로디 상판", "3"),
    ("T3", PLATE[0], PLATE[1], 3, 8, "브리지 받침판", "3"),
]
_lin_b, _blk_b = lining(CABS[0])
_lin_m, _blk_m = lining(CABS[1])
STICKS = [  # 기호, 길이, 수량, 단면, 이름
    ("L1", IW, 4, "20×20", "상판 받침 테두리 (앞·뒤)"),
    ("L2", ID - 2 * LIN, 4, "20×20", "상판 받침 테두리 (옆)"),
    ("L3", _blk_b, 4, "20×20", "베이스 모서리 블록"),
    ("L4", _blk_m, 4, "20×20", "멜로디 모서리 블록"),
    ("B", BRIDGE, 8, "30×30", "모터 브리지 (단단한 나무)"),
]
SCOLOR = {"L1": "#f6d9a8", "L2": "#eec88a", "L3": "#e3b673", "L4": "#d9a55f", "B": "#c08a52"}


def hardware():
    ins = 2 * len(top_holes())
    return [
        ("나사 인서트 M5 (목재용)", ins, "테두리 각재에 박음 · 상판 볼트용"),
        ("M5 × 16 볼트 + 큰 와셔", ins, "상판 고정 (떼었다 붙일 수 있음)"),
        ("나무나사 3.5 × 30", 60, "상자 조립, 약 60개 (구멍 Ø2.5 먼저 뚫기)"),
        ("나무나사 4 × 30", 8 * 2, "브리지: 상판 안쪽에서 위로"),
        ("나무나사 4 × 16", 8 * 2, "모터 L브래킷 → 브리지"),
        ("NEMA17 L 마운트 브래킷", 8, "M3 × 8 볼트 32개 (모터 고정)"),
        ("고무발 Ø20 × 15 (나사형)", 8 + 4, "울림통 8 · 전자부 판 4"),
        ("EPDM 고무 테이프 3 mm", 1, "쐐기 받침 경사면 · 앞 턱"),
        ("M3 서포트(스페이서) + 볼트", 12, "Mega · 드라이버 보드"),
        ("접착식 케이블 클립 (펠트 붙은 것)", 20, "상판 위 모터 선 정리"),
        ("목공 본드", 1, "상자 이음매 전부 · 받침판 · 테두리"),
    ]


# ---------------------------------------------------------------------------
# SVG 도우미 (단위: 종이 mm)
# ---------------------------------------------------------------------------
STYLE = """<style>
.l{stroke:#111;stroke-width:.35;fill:none}.m{stroke:#111;stroke-width:.25;fill:none}
.th{stroke:#444;stroke-width:.15;fill:none}.hid{stroke:#555;stroke-width:.2;fill:none;stroke-dasharray:1.6 .9}
.cen{stroke:#b91c1c;stroke-width:.13;fill:none;stroke-dasharray:4 .8 .6 .8}
.dim{stroke:#1d4ed8;stroke-width:.15;fill:none}.dimt{fill:#1d4ed8}
.alu{fill:#e5e7eb;stroke:#111;stroke-width:.3}.alu2{fill:#cbd5e1;stroke:#111;stroke-width:.3}
.wood{fill:#f6e7c8;stroke:#111;stroke-width:.3}.wood2{fill:#ead2a4;stroke:#111;stroke-width:.3}
.rub{fill:#333;stroke:#111;stroke-width:.2}.stl{fill:#9ca3af;stroke:#111;stroke-width:.25}
.hole{fill:#fff;stroke:#111;stroke-width:.25}.red{stroke:#b91c1c;stroke-width:.35;fill:none}
text{font-family:"Noto Sans KR","Malgun Gothic","Apple SD Gothic Neo",sans-serif;fill:#111}
.b{font-weight:700}.mu{fill:#555}
</style>
<defs><marker id="ar" viewBox="0 0 10 10" refX="10" refY="5" markerUnits="userSpaceOnUse"
markerWidth="2.2" markerHeight="2.2" orient="auto-start-reverse"><path d="M0,1.5 L10,5 L0,8.5z" fill="#1d4ed8"/></marker></defs>"""


def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


class Svg:
    def __init__(s, w=420, h=297):
        s.w, s.h, s.el = w, h, []

    def add(s, t):
        s.el.append(t)

    def line(s, x1, y1, x2, y2, cls="l"):
        s.add(f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" class="{cls}"/>')

    def rect(s, x, y, w, h, cls="l", rx=0):
        x, w = (x, w) if w >= 0 else (x + w, -w)
        y, h = (y, h) if h >= 0 else (y + h, -h)
        r = f' rx="{f(rx)}"' if rx else ""
        s.add(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" class="{cls}"{r}/>')

    def circle(s, cx, cy, r, cls="l"):
        s.add(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" class="{cls}"/>')

    def poly(s, pts, cls="l", close=True):
        tag = "polygon" if close else "polyline"
        s.add(f'<{tag} points="{" ".join(f"{f(x)},{f(y)}" for x, y in pts)}" class="{cls}"/>')

    def text(s, x, y, t, size=3.0, anchor="start", cls="", rot=None, bold=False):
        c = (cls + (" b" if bold else "")).strip()
        tr = f' transform="rotate({f(rot)} {f(x)} {f(y)})"' if rot else ""
        s.add(f'<text x="{f(x)}" y="{f(y)}" font-size="{f(size)}" text-anchor="{anchor}"'
              f'{f" class=" + chr(34) + c + chr(34) if c else ""}{tr}>{html.escape(str(t))}</text>')

    def dim(s, p1, p2, off, label=None, size=2.6, ext=True):
        """p1-p2 사이 치수. off = 수직 방향 오프셋 (종이 mm, 부호로 방향)."""
        (x1, y1), (x2, y2) = p1, p2
        L = math.hypot(x2 - x1, y2 - y1)
        if L == 0:
            return
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        nx, ny = -uy, ux
        a1 = (x1 + nx * off, y1 + ny * off)
        a2 = (x2 + nx * off, y2 + ny * off)
        sg = 1 if off >= 0 else -1
        if ext:
            s.line(x1 + nx * sg * .8, y1 + ny * sg * .8, a1[0] + nx * sg * 1.2, a1[1] + ny * sg * 1.2, "th")
            s.line(x2 + nx * sg * .8, y2 + ny * sg * .8, a2[0] + nx * sg * 1.2, a2[1] + ny * sg * 1.2, "th")
        s.add(f'<line x1="{f(a1[0])}" y1="{f(a1[1])}" x2="{f(a2[0])}" y2="{f(a2[1])}" class="dim" '
              f'marker-start="url(#ar)" marker-end="url(#ar)"/>')
        mx, my = (a1[0] + a2[0]) / 2, (a1[1] + a2[1]) / 2
        ang = math.degrees(math.atan2(uy, ux))
        if ang > 90.1 or ang < -89.9:
            ang += 180
        d = sg * (0.7 + size * 0.45)       # 글자는 치수선 바깥쪽(오프셋 방향)
        tx, ty = mx + nx * d, my + ny * d
        lab = label if label is not None else f"{L:g}"
        s.add(f'<text x="{f(tx)}" y="{f(ty)}" font-size="{f(size)}" text-anchor="middle" class="dimt" '
              f'dominant-baseline="central" transform="rotate({f(ang)} {f(tx)} {f(ty)})">{html.escape(str(lab))}</text>')

    def leader(s, x1, y1, x2, y2, t, size=2.8, anchor=None, bold=False):
        s.line(x1, y1, x2, y2, "th")
        s.circle(x1, y1, .45, "rub")
        a = anchor or ("start" if x2 >= x1 else "end")
        s.text(x2 + (0.8 if a == "start" else -0.8), y2 + size * 0.35, t, size, a, bold=bold)

    def tag(s, x, y, k, r=2.6):
        s.circle(x, y, r, "hole")
        s.text(x, y + 1.05, k, 2.8, "middle", bold=True)

    def table(s, x, y, cols, rows, size=2.9, rh=6.2, head=True):
        tw = sum(w for w, _ in cols)
        yy = y
        for i, r in enumerate(([[c for _, c in cols]] if head else []) + rows):
            if i == 0 and head:
                s.rect(x, yy, tw, rh, "alu")
            xx = x
            for (w, _), cell in zip(cols, r):
                anchor = "start"
                tx = xx + 1.5
                if isinstance(cell, (int, float)) or (isinstance(cell, str) and cell[:1].isdigit() and len(cell) < 12):
                    anchor, tx = "end", xx + w - 1.5
                s.text(tx, yy + rh / 2 + size * 0.36, cell, size, anchor, bold=(i == 0 and head))
                xx += w
            yy += rh
            s.line(x, yy, x + tw, yy, "th")
        s.rect(x, y, tw, yy - y, "m")
        xx = x
        for w, _ in cols[:-1]:
            xx += w
            s.line(xx, y, xx, yy, "th")
        return yy

    def frame(s, no, total, title, scale_note):
        s.rect(8, 8, s.w - 16, s.h - 16, "l")
        bx, by = s.w - 8 - 132, s.h - 8 - 22
        s.rect(bx, by, 132, 22, "m")
        s.line(bx, by + 8, bx + 132, by + 8, "th")
        s.line(bx + 96, by + 8, bx + 96, by + 22, "th")
        s.text(bx + 2, by + 5.6, "Stepper Orchestra · 조립 도면", 3.6, bold=True)
        s.text(bx + 130, by + 5.6, TODAY, 2.6, "end", "mu")
        s.text(bx + 2, by + 14, title, 3.6, bold=True)
        s.text(bx + 2, by + 19.5, "단위 mm · " + scale_note, 2.6, cls="mu")
        s.text(bx + 114, by + 17.2, f"{no} / {total}", 5, "middle", bold=True)
        s.text(14, 20, f"{no}. {title}", 6, bold=True)

    def svg(s):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {s.h}" '
                f'width="{s.w}mm" height="{s.h}mm">' + STYLE + "".join(s.el) + "</svg>")


class View:
    """모델 좌표(x 오른쪽, y 위) → 종이 좌표. (ox, oy) = 모델 (x0, y1) 위치."""

    def __init__(v, svg, ox, oy, scale, x0=0, y1=0):
        v.s, v.ox, v.oy, v.k, v.x0, v.y1 = svg, ox, oy, scale, x0, y1

    def p(v, x, y):
        return v.ox + (x - v.x0) * v.k, v.oy + (v.y1 - y) * v.k

    def rect(v, x, y, w, h, cls="l"):
        a = v.p(x, y + h)
        v.s.rect(a[0], a[1], w * v.k, h * v.k, cls)

    def line(v, x1, y1, x2, y2, cls="l"):
        a, b = v.p(x1, y1), v.p(x2, y2)
        v.s.line(*a, *b, cls)

    def circle(v, x, y, r, cls="l"):
        v.s.circle(*v.p(x, y), r * v.k, cls)

    def poly(v, pts, cls="l", close=True):
        v.s.poly([v.p(x, y) for x, y in pts], cls, close)

    def dim(v, a, b, off, label=None, size=2.6):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        v.s.dim(v.p(*a), v.p(*b), off, label if label is not None else f"{L:g}", size)

    def text(v, x, y, t, size=3, anchor="middle", **kw):
        v.s.text(*v.p(x, y), t, size, anchor, **kw)


def ordinate(v, holes_axis, axis, base, side, size=2.3, extra=0):
    """세로선 + 숫자로 위치 표시 (ordinate 치수). axis='x' 면 위쪽/아래쪽에, 'y' 면 왼쪽/오른쪽에."""
    s = v.s
    for val in holes_axis:
        if axis == "x":
            x, y = v.p(val, base)
            y2 = y + side * (4 + extra)
            s.line(x, y + side * 1, x, y2, "dim")
            s.text(x + 0.8, y2 + (side * 0.6 if side > 0 else -0.6), f"{val:g}", size, "start" if side > 0 else "start",
                   cls="dimt", rot=(90 if side > 0 else -90))
        else:
            x, y = v.p(base, val)
            x2 = x + side * (4 + extra)
            s.line(x + side * 1, y, x2, y, "dim")
            s.text(x2 + side * 0.6, y + size * 0.36, f"{val:g}", size, "start" if side > 0 else "end", cls="dimt")


def cut_plan(items, stock, kerf=3, trim=5):
    """items = [(기호, 길이, 수량)] → 막대별 배치 (first-fit decreasing)."""
    pieces = sorted([(L, k) for k, L, q in items for _ in range(q)], reverse=True)
    if pieces[0][0] + trim > stock:
        return None
    bars = []
    for L, k in pieces:
        for b in bars:
            if b["used"] + kerf + L <= stock - trim:
                b["parts"].append((k, L))
                b["used"] += kerf + L
                break
        else:
            bars.append({"parts": [(k, L)], "used": trim + L})
    return bars


def sheet_plan(pieces, sw, sh, kerf=4):
    """단순 선반(shelf) 배치. pieces = [(기호, w, h)], 긴 변을 가로로."""
    items = sorted([(max(w, h), min(w, h), k) for k, w, h in pieces], key=lambda t: (-t[1], -t[0]))
    rows, placed = [], []
    for w, h, k in items:
        for r in rows:
            if r["h"] >= h and r["x"] + w <= sw:
                placed.append((k, r["x"], r["y"], w, h))
                r["x"] += w + kerf
                break
        else:
            y = sum(r["h"] + kerf for r in rows)
            if y + h > sh:
                raise SystemExit("판재가 한 장에 들어가지 않습니다")
            rows.append({"y": y, "h": h, "x": w + kerf})
            placed.append((k, 0, y, w, h))
    return placed, sum(r["h"] + kerf for r in rows)


def notes(s, x, y, lines, w_head=3.0, w_body=2.75):
    for t in lines:
        body = t.startswith("·") or t.startswith(" ")
        s.text(x, y, t, w_body if body else w_head, bold=bool(t) and not body)
        y += 5.2 if t else 2.6
    return y


# ---------------------------------------------------------------------------
# 도면 1: 재단 목록
# ---------------------------------------------------------------------------
def sheet_cuts(n, N):
    s = Svg()
    s.frame(n, N, "재단 목록 (합판 · 각재)", "합판 배치 1:12")
    s.text(14, 30, "합판", 3.6, bold=True)
    rows = [[k, f"{w} × {h}", f"{t}", f"{q}", name, dno] for k, w, h, t, q, name, dno in PLY]
    y = s.table(14, 33, [(13, "기호"), (28, "크기"), (14, "두께"), (13, "수량"), (52, "이름"), (14, "도면")], rows, size=2.8, rh=5.8)
    s.text(14, y + 9, "각재", 3.6, bold=True)
    rows = [[k, f"{L}", f"{q}", sec, name] for k, L, q, sec, name in STICKS]
    y = s.table(14, y + 12, [(13, "기호"), (20, "길이"), (13, "수량"), (18, "단면"), (70, "이름")], rows, size=2.8, rh=5.8)
    y = notes(s, 14, y + 10, [
        "주문할 때",
        "· 합판은 목재상 재단 서비스에 위 표를 그대로 주면 됩니다(공차 ±0.5 mm, 모서리 직각). 직접 자를 것은 없습니다.",
        "· 각재도 대부분 길이대로 잘라 줍니다. 직접 자른다면 직각 톱 가이드(마이터 박스)를 쓰세요.",
        "· K1은 300 × 150 직사각형으로 받은 뒤 도면 4의 선대로 한 번 비스듬히 자르면 쐐기 2개가 됩니다.",
        "",
        "재료",
        "· 12 mm: 자작합판(버치) 추천. 무겁고 단단할수록 옆·뒤로 새는 진동이 적습니다.",
        "· 상판 3·4 mm: 자작합판 또는 가문비(스프루스) 판. 겉결 방향을 가로(500)로.",
        "· 각재: 테두리·모서리 블록은 소나무도 됩니다. 브리지(B)는 참나무·단풍나무처럼 단단한 나무.",
    ])
    # 12 mm 합판 배치
    pieces = [(k, w, h) for k, w, h, t, q, *_ in PLY for _ in range(q) if t == 12]
    SW, SH = 2440, 1220
    placed, used = sheet_plan(pieces, SW, SH)
    k = 1 / 12
    bx, by = 200, 36
    s.text(bx, 30, f"12 mm 합판 배치 — 1220 × 2440 (사용 약 {SW} × {used})", 3.4, bold=True)
    s.rect(bx, by, SW * k, SH * k, "th")
    for key, x, yv, w, h in placed:
        s.rect(bx + x * k, by + yv * k, w * k, h * k, "wood")
        s.text(bx + (x + w / 2) * k, by + (yv + h / 2) * k + 1, key, 2.8 if h * k > 5 else 2.2, "middle", bold=True)
        if h * k > 9:
            s.text(bx + (x + w / 2) * k, by + (yv + h / 2) * k + 4.2, f"{w}×{h}", 2.1, "middle", cls="mu")
    s.text(bx, by + SH * k + 6, "반장(1220 × 1220)이나 900 × 1800 한 장으로도 충분합니다. 18 mm(K1·K2)와 얇은 판은 작은 조각이면 됩니다.", 2.5, cls="mu")
    # 각재 배치
    yb = by + SH * k + 18
    for sec, stock, keys in [("20×20", 1800, ("L1", "L2", "L3", "L4")), ("30×30", 1000, ("B",))]:
        items = [(kk, L, q) for kk, L, q, sc, _ in STICKS if kk in keys]
        plan = cut_plan(items, stock)
        s.text(bx, yb, f"각재 {sec} — {stock} mm {len(plan)}개 (톱날 3 mm)", 3.2, bold=True)
        kk = 190 / 1800
        yb += 4
        for b in plan:
            s.rect(bx, yb, stock * kk, 6, "th")
            x = bx
            for key, L in b["parts"]:
                s.add(f'<rect x="{f(x)}" y="{f(yb)}" width="{f(L * kk)}" height="6" fill="{SCOLOR[key]}" stroke="#111" stroke-width=".25"/>')
                s.text(x + L * kk / 2, yb + 4.1, f"{key} {L}" if L * kk > 12 else key, 2.3, "middle", bold=True)
                x += (L + 3) * kk
            s.text(bx + stock * kk + 1.5, yb + 4.1, f"남음 {stock - b['used']}", 2.3, cls="mu")
            yb += 8.5
        yb += 6
    return s


# ---------------------------------------------------------------------------
# 도면 2: 울림통 조립도
# ---------------------------------------------------------------------------
def sheet_boxes(n, N):
    s = Svg()
    s.frame(n, N, "울림통 조립도", "1:5 · 상세 2:1 · 1.5:1")
    k = 1 / 5
    for row, c in enumerate(CABS):
        oy = 46 + row * 96
        Hw, tt = c["Hw"], c["topT"]
        s.text(14, oy - 12, f"{c['name']} — 바깥 {W} × {D} × {T + Hw + tt} (벽 높이 {Hw})", 3.6, bold=True)
        # 평면 (상판 뗀 모습)
        v = View(s, 24, oy, k, 0, D)
        v.rect(0, 0, W, D, "wood2")
        v.rect(0, 0, W, T, "wood")
        v.rect(0, D - T, W, T, "wood")
        v.rect(0, T, T, ID, "wood")
        v.rect(W - T, T, T, ID, "wood")
        for r in [(T, T, IW, LIN), (T, D - T - LIN, IW, LIN), (T, T + LIN, LIN, ID - 2 * LIN), (W - T - LIN, T + LIN, LIN, ID - 2 * LIN)]:
            v.rect(*r, "alu")
        for x, d in top_holes():
            v.circle(x, d, 2.5, "rub")
        v.text(W / 2, D / 2 + 6, "안쪽 (바닥판)", 2.6, cls="mu")
        v.text(W / 2, -14, "평면 · 상판을 뗀 모습 · 아래가 앞", 2.6, cls="mu")
        v.dim((0, D), (W, D), -5)
        v.dim((0, 0), (0, D), -5)
        # 단면 (앞-뒤, 왼쪽이 앞)
        sx = 24 + W * k + 18
        vs = View(s, sx, oy + (D - (T + Hw + tt + 80)) * k, k, 0, T + Hw + tt + 80)
        vs.rect(0, 0, D, T, "wood")                                  # 바닥판
        vs.rect(0, T, T, Hw, "wood")                                 # 앞판
        vs.rect(D - T, T, T, Hw, "wood")                             # 뒤판
        vs.rect(T, T + Hw - LIN, LIN, LIN, "alu")                    # 테두리
        vs.rect(D - T - LIN, T + Hw - LIN, LIN, LIN, "alu")
        vs.rect(0, T + Hw, D, tt, "wood2")                           # 상판
        for md in sorted({d for _, d in c["motors"]}):
            vs.rect(md - BS / 2, T + Hw + tt, BS, BS, "wood2")       # 브리지
            vs.rect(md - PLATE[1] / 2, T + Hw - PLATE[2], PLATE[1], PLATE[2], "wood")
            vs.rect(md - 22, T + Hw + tt + BS + 4, 44, 42, "hid")     # 모터
        for d in (40, 320):
            vs.rect(d - 10, -FOOT, 20, FOOT, "rub")
        vs.dim((D, T), (D, T + Hw), 6, f"{Hw}")
        vs.dim((D + 14, 0), (D + 14, T + Hw + tt), 0, f"{T + Hw + tt}", 2.3)
        vs.text(D / 2, -FOOT - 8, "단면 (옆에서) · 왼쪽이 앞", 2.6, cls="mu")
        # 정보
        ix = sx + D * k + 24
        lin, blk = lining(c)
        info = [f"W{1 + 2 * row} 앞판·뒤판 {W} × {Hw} · 2장",
                f"W{2 + 2 * row} 옆판 {ID} × {Hw} · 2장 (앞·뒤판 사이)",
                f"W5 바닥판 {W} × {D} (모든 벽 아래)",
                f"테두리 L1 {IW} × 2 + L2 {ID - 2 * LIN} × 2",
                f"모서리 블록 {'L3' if row == 0 else 'L4'} {blk} × 4",
                f"내부 ≈ {volume_l(c):.1f} L · 사운드홀 Ø{c['hole']} → ≈ {res_hz(c):.0f} Hz"]
        for i, t in enumerate(info):
            s.text(ix, oy + 6 + i * 5.6, t, 2.8, bold=(i == 5))
    # 상세 A: 위 모서리 단면 (2:1)
    q = 2
    dx, dy = 30, 240
    s.text(22, 227, "상세 A: 상판 가장자리 (단면 2:1)", 3.2, bold=True)
    s.rect(dx, dy, T * q, 22 * q, "wood")                            # 벽 (위쪽만)
    s.rect(dx + T * q, dy, LIN * q, LIN * q, "alu")                  # 테두리 각재
    s.rect(dx, dy - 4 * q, 48 * q, 4 * q, "wood2")                   # 상판
    ix = dx + (T + 10) * q
    s.rect(ix - 4 * q, dy, 8 * q, 12 * q, "stl")                     # 인서트
    s.rect(ix - 2.5 * q, dy - 4 * q - 1.5, 5 * q, 14 * q, "stl")    # 볼트
    s.rect(ix - 5 * q, dy - 4 * q - 3, 10 * q, 1.6, "stl")           # 와셔
    lx = dx + 48 * q + 8
    s.leader(ix + 4 * q, dy - 4 * q - 2.5, lx, dy - 16, "M5 × 16 + 큰 와셔", 2.5)
    s.leader(dx + 44 * q, dy - 2 * q, lx, dy - 6, "상판 3·4 mm (벽 바깥까지 덮음)", 2.5)
    s.leader(ix + 3 * q, dy + 8 * q, lx, dy + 8, "나사 인서트 M5 (끝에서 22)", 2.5)
    s.leader(dx + (T + 17) * q, dy + 17 * q, lx, dy + 22, "테두리 각재 20 × 20 (본드)", 2.5)
    s.leader(dx + T * q / 2, dy + 20 * q, lx, dy + 40, "벽판 12 mm", 2.5)
    # 상세 B: 모서리 이음 (위에서 1.5:1)
    q = 1.5
    ex, ey = 196, 235
    s.text(190, 227, "상세 B: 벽 모서리 (위에서 1.5:1)", 3.2, bold=True)
    s.rect(ex, ey, 40 * q, T * q, "wood")                             # 앞판
    s.rect(ex, ey + T * q, T * q, 22 * q, "wood")                     # 옆판
    s.rect(ex + T * q, ey + T * q, LIN * q, LIN * q, "alu")           # 모서리 블록
    s.line(ex + 6 * q, ey - 2, ex + 6 * q, ey + T * q + 16 * q, "red")
    lx = ex + 40 * q + 6
    s.leader(ex + 6 * q, ey - 2, lx, ey - 2, "나무나사 3.5 × 30", 2.5)
    s.text(lx + 1, ey + 2.5, "(앞판 → 옆판 끝면)", 2.4, anchor="start", cls="mu")
    s.leader(ex + 30 * q, ey + T * q / 2, lx, ey + 10, "앞판·뒤판이 옆판 끝면을 덮음", 2.5)
    s.leader(ex + (T + 10) * q, ey + (T + 10) * q, lx, ey + 22, "모서리 블록 20 × 20 (본드)", 2.5)
    notes(s, 306, 44, [
        "조립 순서",
        "· 1. 바닥판 위에 앞판·옆판·뒤판을 세우고 본드 + 나사.",
        "· 2. 네 모서리 안쪽에 모서리 블록을 본드로 붙임.",
        "· 3. 위쪽 안둘레에 테두리 각재를 벽 윗면과",
        "     높이를 맞춰 본드로 붙임 (클램프 1시간).",
        "· 4. 굳으면 인서트 자리 Ø7 뚫고 인서트를 박음.",
        "· 5. 상판을 올리고 M5 볼트로 고정.",
        "     (상판 가공·브리지는 도면 3)",
        "· 이음매는 모두 본드 → 공기가 새지 않아야",
        "  사운드홀 공명(저음 보강)이 제대로 납니다.",
        "· 상판과 테두리 사이에도 틈이 없게",
        "  볼트를 대각선 순서로 고르게 조입니다.",
    ], 3.0, 2.6)
    return s


# ---------------------------------------------------------------------------
# 도면 3: 상판 가공도 + 브리지 상세
# ---------------------------------------------------------------------------
def sheet_tops(n, N):
    s = Svg()
    s.frame(n, N, "상판 가공도 · 나무 브리지", "1:3 · 상세 1:2")
    k = 1 / 3
    for i, c in enumerate(CABS):
        ox, oy = 26 + i * 196, 42
        v = View(s, ox, oy, k, 0, D)
        s.text(ox, oy - 12, f"{'T1' if i == 0 else 'T2'} {c['name']} 상판 {W} × {D} × {c['topT']}", 3.6, bold=True)
        v.rect(0, 0, W, D, "wood" if i else "wood2")
        v.rect(T, T, IW, ID, "hid")
        v.rect(FREE, FREE, W - 2 * FREE, D - 2 * FREE, "hid")
        for x, d in top_holes():
            v.circle(x, d, 2.75, "hole")
        hx, hd = c["hc"]
        v.circle(hx, hd, c["hole"] / 2, "hole")
        v.line(hx - c["hole"] / 2 - 6, hd, hx + c["hole"] / 2 + 6, hd, "cen")
        v.line(hx, hd - c["hole"] / 2 - 6, hx, hd + c["hole"] / 2 + 6, "cen")
        v.text(hx, hd - 2, f"Ø{c['hole']}", 2.8, bold=True)
        for j, (mx, md) in enumerate(c["motors"]):
            v.rect(mx - PLATE[0] / 2, md - PLATE[1] / 2, PLATE[0], PLATE[1], "hid")
            v.rect(mx - BRIDGE / 2, md - BS / 2, BRIDGE, BS, "th")
            for sx in (-1, 1):
                v.circle(mx + sx * BB, md, 2.25, "hole")
            v.line(mx - BRIDGE / 2 - 5, md, mx + BRIDGE / 2 + 5, md, "cen")
            v.line(mx, md - 22, mx, md + 22, "cen")
            a, b = v.p(mx, md - 2), v.p(mx, md - 16)
            s.add(f'<line x1="{f(a[0])}" y1="{f(a[1])}" x2="{f(b[0])}" y2="{f(b[1])}" stroke="#b91c1c" stroke-width=".35" marker-end="url(#ar)"/>')
            v.text(mx + 9, md + 5, f"M{j + 1}", 2.6, bold=True)
        ordinate(v, INS_X, "x", D, -1)
        ordinate(v, INS_D, "y", 0, -1)
        v.text(W / 2, -14, "앞 (청중 쪽)  ▼", 2.8, bold=True)
        v.dim((0, 0), (W, 0), 12)
        v.dim((W, 0), (W, D), -5)
        rows = [["사운드홀", f"{hx}", f"{hd}", f"Ø{c['hole']}"]]
        rows += [[f"브리지 M{j + 1} (모터 {c['base'] + j})", f"{mx}", f"{md}", f"나사 {mx - BB} · {mx + BB}"]
                 for j, (mx, md) in enumerate(c["motors"])]
        s.table(ox, oy + D * k + 20, [(36, "위치"), (16, "x"), (16, "d"), (40, "구멍")], rows, size=2.6, rh=5.2)
    s.text(26, 222, "x = 왼쪽 끝에서, d = 앞 끝에서. 바깥 24개 Ø5.5 = 테두리 각재 중심(끝에서 22)의 인서트 · 브리지 나사 구멍 Ø4.5.", 2.6, cls="mu")
    s.text(26, 227, "점선 = 벽(끝에서 12)과 테두리(32)까지, 그 안쪽이 진동하는 부분. 브리지·받침판·사운드홀은 모두 그 안에 있습니다. 빨간 화살표 = 모터 축 방향.", 2.6, cls="mu")
    s.text(26, 232, "(모터 n) = 펌웨어 모터 번호 = Mega 배선표의 번호 (docs/hardware.md 5절). 베이스 통 = 모터 4~7, 멜로디 통 = 모터 0~3.", 2.6, cls="mu")
    # 브리지 단면 상세 (1:2)
    q = 0.5
    dx, dy = 72, 268
    s.text(26, 246, "브리지 고정 상세 (단면 1:2)", 3.2, bold=True)
    t = 4
    s.rect(dx - 75 * q, dy, 150 * q, t * q, "wood2")                  # 상판
    s.rect(dx - 70 * q, dy + t * q, 140 * q, 3 * q, "wood")           # 받침판
    s.rect(dx - 60 * q, dy - 30 * q, 120 * q, 30 * q, "wood2")        # 브리지
    s.rect(dx - 25 * q, dy - 33 * q, 50 * q, 3 * q, "stl")            # L브래킷 바닥
    for sx in (-1, 1):
        bx = dx + sx * BB * q
        s.rect(bx - 2 * q, dy - 23 * q, 4 * q, (30 + t) * q, "stl")   # 나사 4×30
        s.rect(bx - 4 * q, dy + (t + 3) * q, 8 * q, 2 * q, "stl")     # 머리
        s.rect(dx + sx * 15 * q - 1.5 * q, dy - 33 * q, 3 * q, 16 * q, "stl")  # 4×16
    lx = dx + 48
    s.leader(dx + 15 * q, dy - 33 * q, lx, dy - 18, "NEMA17 L브래킷 · 나무나사 4 × 16 두 개", 2.5)
    s.leader(dx + 40 * q, dy - 22 * q, lx, dy - 10, "B 브리지 30 × 30 × 120 (단단한 나무)", 2.5)
    s.leader(dx + 72 * q, dy + t * q / 2, lx, dy - 2, "상판", 2.5)
    s.leader(dx + 66 * q, dy + (t + 1.5) * q, lx, dy + 6, "받침판 T3 140 × 30 × 3 (본드)", 2.5)
    s.leader(dx + BB * q + 2, dy + (t + 4) * q, lx, dy + 14, "나무나사 4 × 30, 안쪽에서 위로 (브리지에 Ø2.5 먼저)", 2.5)
    return s


# ---------------------------------------------------------------------------
# 도면 4: 바닥판 · 쐐기 받침
# ---------------------------------------------------------------------------
def sheet_cradle(n, N):
    s = Svg()
    s.frame(n, N, "바닥판 · 쐐기 받침", "1:5 · 쐐기 1:4 · 옆면 1:3")
    # 바닥판
    k = 1 / 5
    v = View(s, 26, 42, k, 0, D)
    s.text(22, 32, f"W5 바닥판 {W} × {D} (2장)", 3.4, bold=True)
    v.rect(0, 0, W, D, "wood")
    v.rect(0, 0, W, T, "hid")
    v.rect(0, D - T, W, T, "hid")
    v.rect(0, T, T, ID, "hid")
    v.rect(W - T, T, T, ID, "hid")
    for x, d in FEET:
        v.circle(x, d, 10, "rub")
    for x in WEDGE_X:
        v.rect(x - K18 / 2, 9, K18, WEDGE_L * 1.0 / math.cos(TILT), "hid")
    ordinate(v, sorted({x for x, _ in FEET}), "x", D, -1, 2.2)
    ordinate(v, sorted({d for _, d in FEET}), "y", 0, -1, 2.2)
    v.dim((0, 0), (W, 0), 5)
    v.text(W / 2, -14, "앞 ▼ (위에서 본 그림)", 2.4, cls="mu")
    notes(s, 26, 136, [
        "· 점선 = 벽이 올라오는 자리(본드 + 나사 3.5 × 30, 약 100 mm 간격).",
        "· 고무발 4개는 벽 바로 아래 모서리 근처에 나사로.",
        "· 긴 점선 = 쐐기 받침에 얹을 때 쐐기가 닿는 자리(x 100 · 400).",
        "  고무발은 쐐기 바깥쪽이라 서로 닿지 않습니다.",
    ], 2.7, 2.6)
    # 쐐기 원판
    q = 1 / 4
    wx, wy = 160, 46
    s.text(wx, 32, f"K1 쐐기 — 18 mm 합판 {WEDGE_L} × 150, 한 번 비스듬히 잘라 2개", 3.4, bold=True)
    vw = View(s, wx, wy, q, 0, 150)
    vw.rect(0, 0, WEDGE_L, 150, "wood")
    vw.poly([(0, 0), (WEDGE_L, 0), (WEDGE_L, WEDGE_R), (0, WEDGE_F)], "wood2")
    vw.line(0, WEDGE_F, WEDGE_L, WEDGE_R, "red")
    vw.dim((0, 0), (WEDGE_L, 0), 5)
    vw.dim((0, 0), (0, WEDGE_F), -5, f"{WEDGE_F}")
    vw.dim((WEDGE_L, 0), (WEDGE_L, WEDGE_R), 5, f"{WEDGE_R}")
    vw.dim((0, 150), (0, 150 - (150 - WEDGE_R)), -5, f"{150 - WEDGE_R}")
    vw.text(WEDGE_L * 0.62, 36, "쐐기 ①", 2.8, bold=True)
    vw.text(WEDGE_L * 0.38, 118, "쐐기 ② (뒤집어 씀)", 2.8, bold=True)
    s.text(wx, wy + 150 * q + 14, f"빨간 선을 따라 자르면 같은 모양 2개: 앞 높이 {WEDGE_F}, 뒤 높이 {WEDGE_R}, 길이 {WEDGE_L} → 경사 {math.degrees(TILT):.0f}°.", 2.6)
    s.text(wx, wy + 150 * q + 19, "목재상에 '왼쪽 위 20 mm 지점에서 오른쪽 위 130 mm 지점까지 한 번'이라고 부탁해도 됩니다.", 2.6, cls="mu")
    # 받침 조립 (정면) — 1:5
    c = CABS[1]
    h = T + c["Hw"] + c["topT"]
    ytop = Y_EDGE + h * math.cos(TILT) + D * math.sin(TILT)
    q5 = 1 / 5
    fx, fy = 300, 46
    s.text(fx, 32, "쐐기 받침 정면 (앞에서, 1:5)", 3.4, bold=True)
    vf = View(s, fx, fy, q5, 0, 215)
    vf.line(-10, 0, W + 10, 0, "th")
    vf.rect(0, Y_EDGE, W, ytop - Y_EDGE, "wood2")                   # 울림통 실루엣
    vf.text(W / 2, ytop - 40, "멜로디 울림통", 2.6, cls="mu")
    for x in WEDGE_X:
        vf.rect(x - K18 / 2, 0, K18, WEDGE_R, "hid")                # 쐐기 (가려짐)
    vf.rect(WEDGE_X[0] - K18 / 2, 0, LIP_L, LIP_H, "wood")          # 앞 턱
    vf.text(W / 2, LIP_H / 2 - 4, "K2 앞 턱", 2.4, bold=True)
    vf.dim((WEDGE_X[0] - K18 / 2, 0), (WEDGE_X[1] + K18 / 2, 0), 5, f"{LIP_L}")
    vf.dim((0, ytop), (W, ytop), -4, f"{W}", 2.3)
    s.text(fx, fy + 215 * q5 + 16, f"점선 = 쐐기 2개 (중심 x {WEDGE_X[0]} · {WEDGE_X[1]}, 간격 {WEDGE_X[1] - WEDGE_X[0]}).", 2.5, cls="mu")
    s.text(fx, fy + 215 * q5 + 21, "고무발(x 40 · 460)은 쐐기 바깥이라 닿지 않습니다.", 2.5, cls="mu")
    # 옆면 (1:3)
    k3 = 1 / 3
    zmin, zmax = -400, 40
    ox, oy = 160, 140
    s.text(ox, oy - 13, f"옆면 (1:3) · 오른쪽이 앞 · 멜로디 통을 얹은 모습 · {math.degrees(TILT):.1f}°", 3.4, bold=True)
    vs = View(s, ox, oy, k3, zmin, 230)
    vs.line(zmin, 0, zmax, 0, "th")
    vs.poly([(0, 0), (-WEDGE_L, 0), (-WEDGE_L, WEDGE_R), (0, WEDGE_F)], "wood2")
    vs.rect(0, 0, K18, LIP_H, "wood")                                 # 앞 턱 (앞쪽에 붙임)
    vs.rect(-WEDGE_L - K18, 0, K18, LIP_H, "wood")                     # 뒤 연결대
    vs.poly([(0, 0), (-WEDGE_L, 0), (-WEDGE_L, WEDGE_R), (0, WEDGE_F)], "l")
    a, b = (0, WEDGE_F), (-WEDGE_L, WEDGE_R)
    nx, ny = math.sin(TILT), math.cos(TILT)
    vs.poly([a, b, (b[0] + nx * 0 + 0, b[1] + RUB / math.cos(TILT)), (a[0], a[1] + RUB / math.cos(TILT))], "rub")
    vs.rect(-RUB, WEDGE_F + 5, RUB, LIP_H - WEDGE_F - 5, "rub")       # 앞 턱 고무
    zE, yE = -U0, Y_EDGE
    box = [box_world(0, 0, zE, yE), box_world(D, 0, zE, yE), box_world(D, h, zE, yE), box_world(0, h, zE, yE)]
    vs.poly(box, "hid")
    vs.poly([box_world(0, T, zE, yE), box_world(D, T, zE, yE)], "hid", close=False)
    vs.poly([box_world(0, T + c["Hw"], zE, yE), box_world(D, T + c["Hw"], zE, yE)], "hid", close=False)
    for md in sorted({d for _, d in c["motors"]}):
        pts = [box_world(md - 22, h, zE, yE), box_world(md + 22, h, zE, yE), box_world(md + 22, h + 76, zE, yE), box_world(md - 22, h + 76, zE, yE)]
        vs.poly(pts, "hid")
    for d in (40, 320):
        vs.poly([box_world(d - 10, 0, zE, yE), box_world(d + 10, 0, zE, yE), box_world(d + 10, -FOOT, zE, yE), box_world(d - 10, -FOOT, zE, yE)], "rub")
    vs.dim((-WEDGE_L, 0), (0, 0), 5, f"{WEDGE_L}")
    s.leader(*vs.p(K18 / 2, LIP_H * 0.6), *vs.p(60, 110), "K2 앞 턱: 울림통 앞판이 기대는 곳 (뒷면에 고무 테이프)", 2.5)
    s.leader(*vs.p(-150, (WEDGE_F + WEDGE_R) / 2 - 10), *vs.p(-200, -55), "쐐기 ①② (경사면에 고무 테이프 3 mm)", 2.5, anchor="start")
    s.leader(*vs.p(-WEDGE_L - K18 / 2, LIP_H * 0.6), *vs.p(-380, 70), "K2 뒤 연결대", 2.5)
    s.leader(*vs.p(*box_world(40, -FOOT / 2, zE, yE)), *vs.p(30, 70), "고무발은 공중에 뜸 (쐐기 바깥쪽)", 2.5)
    notes(s, 26, 196, [
        "쐐기 받침 만들기",
        "· 쐐기 2개를 x 100 · 400 (중심 간격 300)에 세우고,",
        "  앞 턱과 뒤 연결대(K2)를 본드 + 나사로 붙입니다.",
        "· 경사면과 앞 턱 뒷면에 고무 테이프 3 mm.",
        "· 울림통은 얹기만 합니다. 앞으로 미끄러지면",
        "  앞판이 앞 턱 위 모서리에 기댑니다.",
        "· 베이스 통도 기울이고 싶으면 하나 더 만드세요.",
    ], 3.0, 2.6)
    return s


# ---------------------------------------------------------------------------
# 도면 5: 전자부 판 · 전체 배치
# ---------------------------------------------------------------------------
def sheet_layout(n, N):
    s = Svg()
    s.frame(n, N, "전체 배치 · 전자부 판", "배치 1:10 · 전자부 1:3")
    k = 1 / 10
    ox, oy = 34, 46
    s.text(22, 32, "책상 위 배치 (위에서, 1:10) · 아래가 앞", 3.4, bold=True)
    v = View(s, ox, oy, k, -20, 690)                # 모델 y = 앞에서 깊이 (0 = 울림통 앞)
    co = math.cos(TILT)
    v.rect(0, 0, W, D, "wood2")
    v.text(W / 2, 30, "베이스 울림통 (평평하게)", 2.6)
    x1 = W + GAP
    v.rect(x1 + WEDGE_X[0] - K18 / 2, -U0 - K18, LIP_L, WEDGE_L + U0 + 2 * K18, "hid")
    v.rect(x1, 0, W, D * co, "wood")
    v.text(x1 + W / 2, 30, f"멜로디 울림통 (쐐기 위 {math.degrees(TILT):.0f}°)", 2.6)
    ex, ed = 350, 420
    v.rect(ex, ed, ELEC[0], ELEC[1], "alu")
    v.text(ex + ELEC[0] / 2, ed + ELEC[1] / 2 - 10, "전자부 판", 2.8, bold=True)
    for c, x0 in zip(CABS, (0, x1)):
        for mx, md in c["motors"]:
            d = md if c["key"] == "bass" else md * co
            a = v.p(x0 + mx, d)
            b = v.p(x0 + mx + (1 if mx < 250 else -1) * 25, D + 25)
            c2 = v.p(ex + ELEC[0] / 2 + (x0 + mx - 530) * 0.3, ed)
            s.add(f'<polyline points="{f(a[0])},{f(a[1])} {f(b[0])},{f(b[1])} {f(c2[0])},{f(c2[1])}" fill="none" stroke="#b91c1c" stroke-width=".25" stroke-dasharray="1.2 .8"/>')
            s.circle(*a, 1.1, "rub")
    v.dim((0, -U0 - K18), (x1 + W, -U0 - K18), 6, f"{x1 + W}")
    v.dim((x1 + W, -U0 - K18), (x1 + W, ed + ELEC[1]), 6, f"약 {round(ed + ELEC[1] + U0 + K18, -1):.0f}")
    notes(s, 22, oy + 92, [
        "· 빨간 점선 = 모터 선. 모터는 상판 바깥에 있으므로 선은 상판 위를 지나 뒤쪽으로 내려옵니다.",
        "  상판에 닿아 떨리지 않게 펠트 붙은 케이블 클립으로 2~3군데 고정하고, 울림통과 전자부 사이는 여유 있게.",
        "· 전자부 판은 울림통에 붙이지 말고 따로 둡니다(뒤나 옆 어디든). 책상 깊이 약 70 cm가 필요합니다.",
        "· 울림통 사이 60 mm는 손이 들어갈 정도면 됩니다. 붙여 놓아도 소리에는 문제없습니다.",
    ], 2.7, 2.6)
    # 전자부 판 (1:3)
    q = 1 / 3
    bx, by = 250, 44
    s.text(bx, 32, f"W6 전자부 판 {ELEC[0]} × {ELEC[1]} (1:3) · 아래가 앞", 3.4, bold=True)
    ve = View(s, bx, by, q, 0, ELEC[1])
    ve.rect(0, 0, ELEC[0], ELEC[1], "wood")
    for x, y in [(30, 30), (330, 30), (30, 210), (330, 210)]:
        ve.circle(x, y, 10, "hid")
    parts = [((10, 10, 215, 115), "alu2", "24 V 5 A 전원"), ((240, 10, 101, 53), "alu", "Arduino Mega"),
             ((10, 135, 240, 95), "alu", "드라이버 8개 (A4988/DRV8825)"), ((265, 145, 60, 60), "rub", "")]
    for (x, y, w, h), cls, lab in parts:
        ve.rect(x, y, w, h, cls)
        if lab:
            ve.text(x + w / 2, y + h / 2 - 1, lab, 2.6, bold=True)
    s.add(f'<text x="{f(ve.p(295, 175)[0])}" y="{f(ve.p(295, 175)[1] + 1)}" font-size="2.6" text-anchor="middle" fill="#fff">팬 60</text>')
    ve.dim((0, 0), (ELEC[0], 0), 5)
    ve.dim((ELEC[0], 0), (ELEC[0], ELEC[1]), -5)
    notes(s, bx, by + ELEC[1] * q + 14, [
        "· 팬은 드라이버 방열판 쪽으로 바람이 가게.",
        "· 전원(AC 쪽)은 덮개가 있는 제품을 쓰고, 판 앞쪽 가장자리에.",
        "· Mega·드라이버 보드는 M3 서포트로 띄워서 고정.",
        "· 바닥에 고무발 4개(점선 원, 부품 아래).",
        "· 배선·전류 설정은 docs/hardware.md.",
    ], 2.7, 2.6)
    return s


# ---------------------------------------------------------------------------
def build():
    sheets = [sheet_cuts, sheet_boxes, sheet_tops, sheet_cradle, sheet_layout]
    return [fn(i, len(sheets)) for i, fn in enumerate(sheets, 1)]


def readme():
    L = ["# 조립 도면 · 재단 목록", "",
         "나무 울림통 2개(모터 4개씩) + 고무발 + 멜로디 통용 쐐기 받침 + 전자부 판 구성입니다. 알루미늄 프로파일과 거치대는 쓰지 않습니다.",
         "3D 모델: [../prototype/](../prototype/). 이 파일과 도면은 `make_drawings.py` 가 만듭니다(치수를 바꾸면 다시 실행).", "",
         "- **도면 (A3 5장):** [drawings.pdf](drawings.pdf) · 브라우저로 보기 [drawings.html](drawings.html)", "",
         "| 1. 재단 목록 | 2. 울림통 | 3. 상판 · 브리지 |", "|---|---|---|",
         "| ![](images/sheet-1.png) | ![](images/sheet-2.png) | ![](images/sheet-3.png) |",
         "| **4. 바닥판 · 쐐기 받침** | **5. 배치 · 전자부** | |",
         "| ![](images/sheet-4.png) | ![](images/sheet-5.png) | |", "",
         "## 1. 합판", "", "| 기호 | 크기 (mm) | 두께 | 수량 | 이름 |", "|---|---|--:|--:|---|"]
    L += [f"| {k} | {w} × {h} | {t} | {q} | {nm} |" for k, w, h, t, q, nm, _ in PLY]
    L += ["", "목재상 재단 서비스에 이 표를 그대로 주면 됩니다. 12 mm는 반장(1220 × 1220) 한 장이면 충분합니다.", "",
          "## 2. 각재", "", "| 기호 | 길이 (mm) | 수량 | 단면 | 이름 |", "|---|--:|--:|---|---|"]
    L += [f"| {k} | {Lg} | {q} | {sec} | {nm} |" for k, Lg, q, sec, nm in STICKS]
    L += ["", "20 × 20은 1.8 m 세 개, 30 × 30(단단한 나무)은 1 m 한 개면 됩니다.", "",
          "## 3. 하드웨어", "", "| 부품 | 수량 | 비고 |", "|---|--:|---|"]
    L += [f"| {nm} | {q} | {m} |" for nm, q, m in hardware()]
    b, m = CABS
    L += ["", "## 4. 설계 요약", "",
          f"- 울림통 바깥 {W} × {D} mm, 12 mm 합판 상자. 이음매는 모두 본드 + 나사라서 공기가 새지 않습니다.",
          f"- 상판은 안쪽 위 둘레의 테두리 각재(20 × 20)에 나사 인서트 + M5 볼트 24개로 고정합니다. 떼었다 붙일 수 있어서 상판 두께·사운드홀 실험이 쉽습니다.",
          f"- 베이스 통: 벽 높이 {b['Hw']}, 내부 ≈ {volume_l(b):.0f} L, 상판 {b['topT']} mm, 사운드홀 Ø{b['hole']} → ≈ {res_hz(b):.0f} Hz. 책상 위에 평평하게.",
          f"- 멜로디 통: 벽 높이 {m['Hw']}, 내부 ≈ {volume_l(m):.1f} L, 상판 {m['topT']} mm, 사운드홀 Ø{m['hole']} → ≈ {res_hz(m):.0f} Hz. 쐐기 받침 위에 {math.degrees(TILT):.0f}°로.",
          "- 모터 브리지는 단단한 나무 30 × 30 × 120. 상판 안쪽(받침판 3 mm)에서 나무나사 2개로 고정하고, 진동하는 영역(끝에서 32 mm 안쪽)에만 놓입니다.",
          "- 모터는 상판 바깥에 있으므로 모터 선은 상판 위를 지나 뒤쪽으로 내려 전자부 판으로 갑니다. 펠트 클립으로 고정해 떨리지 않게 합니다.",
          "", "## 5. 조립 순서", "",
          "1. 합판·각재를 재단해서 받습니다(도면 1).",
          "2. 울림통: 바닥판 위에 벽 4장을 본드 + 나사로 세우고, 모서리 블록과 테두리 각재를 붙입니다(도면 2). 하루 굳힙니다.",
          "3. 상판을 올려 볼트 자리를 표시하고, 테두리 각재에 인서트를 박습니다.",
          "4. 상판에 사운드홀과 구멍을 뚫고, 안쪽에 받침판을 붙입니다. 브리지를 안쪽에서 나사로 고정하고 모터를 답니다(도면 3).",
          "5. 상판을 올려 24개 볼트를 대각선 순서로 고르게 조입니다. 상판과 테두리 사이에 고무·스펀지는 넣지 않습니다.",
          "6. 바닥에 고무발 4개(도면 4). 멜로디 통용 쐐기 받침을 만듭니다.",
          "7. 전자부 판에 전원·Mega·드라이버·팬을 올리고 배선합니다(도면 5, [../hardware.md](../hardware.md)).",
          "8. 데모곡을 틀고 덜컹거리는 곳(볼트 풀림, 선이 상판에 닿음)을 찾아 잡습니다([../acoustic-design.md](../acoustic-design.md)의 점검 목록).", ""]
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as fp:
        fp.write("\n".join(L))


PAGE = """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><title>Stepper Orchestra 조립 도면</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<!--FONT-->
<style>
@page {{ size: 420mm 297mm; margin: 0 }}
html, body {{ margin: 0; background: #d6d3ce }}
.sheet {{ width: 420mm; height: 297mm; margin: 10mm auto; background: #fff; box-shadow: 0 2px 8px rgba(0,0,0,.2) }}
.sheet svg {{ display: block; width: 100%; height: 100% }}
@media print {{ html, body {{ background: #fff }} .sheet {{ margin: 0; box-shadow: none; page-break-after: always }} }}
@media screen and (max-width: 1700px) {{ .sheet {{ width: 96vw; height: calc(96vw * 297 / 420) }} }}
</style></head><body>
{body}
</body></html>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="재단 목록과 하드웨어만 출력")
    a = ap.parse_args()
    if a.list:
        print("합판")
        for k, w, h, t, q, nm, _ in PLY:
            print(f"  {k}  {w} × {h} × {t} mm × {q}   {nm}")
        print("\n각재")
        for k, L, q, sec, nm in STICKS:
            print(f"  {k}  {L} mm × {q}  ({sec})  {nm}")
        print("\n울림통")
        for c in CABS:
            print(f"  {c['name']}: 벽 {c['Hw']}, 내부 {volume_l(c):.2f} L, 사운드홀 Ø{c['hole']} → {res_hz(c):.1f} Hz")
        print("\n하드웨어")
        for nm, q, m in hardware():
            print(f"  {q:4d}  {nm}  — {m}")
        return
    sheets = build()
    body = "\n".join(f'<div class="sheet">{s.svg()}</div>' for s in sheets)
    with open(os.path.join(OUT, "drawings.html"), "w", encoding="utf-8") as fp:
        fp.write(PAGE.format(body=body))
    readme()
    print(f"drawings.html, README.md 생성 ({len(sheets)}장)")


if __name__ == "__main__":
    main()
