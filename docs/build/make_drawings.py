#!/usr/bin/env python3
"""Stepper Orchestra 조립 도면 생성기.

3030 프로파일·판재 재단 목록, 막대/합판 배치, 가공·조립 도면(A3 6장)을
drawings.html 하나로 만듭니다. 치수는 docs/prototype/scene.js 와 같습니다.

    python3 make_drawings.py                 # 2000 mm 막대 기준
    python3 make_drawings.py --stock 1000    # 가진 막대 길이가 다를 때
    python3 make_drawings.py --list          # 재단 목록만 터미널에 출력
"""
import argparse
import html
import math
import os

OUT = os.path.dirname(os.path.abspath(__file__))
TODAY = "2026-12-20"

# ---------------------------------------------------------------------------
# 설계 치수 (mm) — docs/prototype/scene.js 와 같은 값
# ---------------------------------------------------------------------------
P = 30                       # 3030 프로파일
T = 12                       # 벽판·바닥판 합판 두께
W, D = 500, 360              # 울림통 바깥 크기
FW, FD = W - 2 * T, D - 2 * T          # 프레임 바깥 476 x 336
RING_W, RING_D = FW, FD - 2 * P        # 링 가로 476, 링 세로 276
TILT = math.radians(25)
Y0 = 130                     # 울림통 앞-아래 모서리 높이
PAD = 15                     # 울림통 바닥 고무발 높이
FEET = 15                    # 거치대 고무발 높이
GAP = 60                     # 두 울림통 사이
BRIDGE, BB = 120, 50         # 브리지 길이, 볼트 위치 ±50
PLATE = (140, 30, 3)         # 브리지 받침판
TOP_X = [round(27 + i * 446 / 7) for i in range(8)]    # 상판·바닥판 볼트 (가로)
TOP_D = [round(27 + i * 306 / 5) for i in range(6)]    # 상판·바닥판 볼트 (깊이)
FRONT_X = [round(27 + i * 446 / 6) for i in range(7)]  # 앞판·뒤판 볼트 (가로)
SIDE_D = [60, 132, 204, 276]                            # 옆판 볼트 (깊이)
PADS = [(60, 50), (440, 50), (60, 320), (440, 320)]     # 고무발 (x, 앞에서 d)
LUG_X, LUG_D, LUG = [110, 390], 59, 40                  # 걸림 브래킷

CABS = [
    dict(key="bass", name="베이스 울림통", Hf=180, topT=4, hole=65, hc=(390, 180), f=80,
         motors=[(150, 110), (320, 110), (180, 250), (350, 250)]),
    dict(key="melody", name="멜로디 울림통", Hf=60, topT=3, hole=80, hc=(110, 180), f=170,
         motors=[(350, 110), (180, 110), (320, 250), (150, 250)]),
]


def post_len(c):
    return c["Hf"] - 2 * P


def wall_rows(c):
    return [15, c["Hf"] - 15]


def post_ys(c):
    return [65, 115] if post_len(c) > 0 else []


def volume_l(c):
    prof = 2 * (2 * RING_W + 2 * RING_D) + 4 * max(0, post_len(c))
    return (FW * FD * c["Hf"] - 700 * prof) / 1e6


def front_holes(c):
    h = [(x, y) for y in wall_rows(c) for x in FRONT_X]
    h += [(x, y) for x in (27, W - 27) for y in post_ys(c)]
    return h


def side_holes(c):
    h = [(d, y) for y in wall_rows(c) for d in SIDE_D]
    h += [(d, y) for d in (15, FD - 15) for y in post_ys(c)]
    return h


def plate_holes():
    h = [(x, d) for d in (TOP_D[0], TOP_D[-1]) for x in TOP_X]
    h += [(x, d) for x in (TOP_X[0], TOP_X[-1]) for d in TOP_D[1:-1]]
    return h


# 거치대
TAN = math.tan(TILT)
XL, XM, XR = -45, W + GAP / 2, 2 * W + GAP + 45
XMIN, XMAX = XL - P / 2, XR + P / 2
ZF, ZR, ZB = -45, -290, -335      # 앞 가로대, 뒤 가로대, 바닥 뒤 가로대 (중심 z)
RAIL_Z = (-320, 20)               # 바닥 레일 z 범위


def bottom_at(z):
    return Y0 - z * TAN


Y_FRONT = bottom_at(ZF) - PAD - P / 2
Y_REAR = bottom_at(ZR) - PAD - P / 2
FLOOR_Y = FEET + P / 2
FPOST = round(Y_FRONT - P / 2 - (FLOOR_Y + P / 2))
RPOST = round(Y_REAR - P / 2 - (FLOOR_Y + P / 2))
CROSS = round(XMAX - XMIN)
RAIL = RAIL_Z[1] - RAIL_Z[0]
SHELF = (CROSS - 40, 180)

PROFILES = [
    ("A", RING_W, 8, "울림통 링 가로", "베이스 4 · 멜로디 4"),
    ("B", RING_D, 8, "울림통 링 세로", "베이스 4 · 멜로디 4"),
    ("C", post_len(CABS[0]), 4, "베이스 통 기둥", ""),
    ("D", BRIDGE, 8, "모터 브리지", "통마다 4"),
    ("E", CROSS, 3, "거치대 가로대", "앞 위 · 뒤 위 · 뒤 바닥"),
    ("F", RAIL, 3, "거치대 바닥 레일", ""),
    ("G", RPOST, 3, "거치대 뒤 기둥", ""),
    ("H", FPOST, 3, "거치대 앞 기둥", ""),
]
PCOLOR = {"A": "#93c5fd", "B": "#a5b4fc", "C": "#c4b5fd", "D": "#fca5a5",
          "E": "#86efac", "F": "#fde68a", "G": "#fdba74", "H": "#f9a8d4"}

WOOD = [  # 기호, 가로, 세로, 두께, 수량, 이름, 도면
    ("W1", W, CABS[0]["Hf"], 12, 2, "베이스 앞판·뒤판", "5"),
    ("W2", FD, CABS[0]["Hf"], 12, 2, "베이스 옆판", "5"),
    ("W3", W, CABS[1]["Hf"], 12, 2, "멜로디 앞판·뒤판", "5"),
    ("W4", FD, CABS[1]["Hf"], 12, 2, "멜로디 옆판", "5"),
    ("W5", W, D, 12, 2, "바닥판 (두 통 같음)", "5"),
    ("W6", SHELF[0], SHELF[1], 12, 1, "전자부 선반", "6"),
    ("T1", W, D, 4, 1, "베이스 상판", "4"),
    ("T2", W, D, 3, 1, "멜로디 상판", "4"),
    ("T3", PLATE[0], PLATE[1], 3, 8, "브리지 받침판", "4"),
]


# ---------------------------------------------------------------------------
# 하드웨어 수량
# ---------------------------------------------------------------------------
def hardware():
    br_bass = 8 + 2 * 4                 # 링 모서리 8 + 기둥 위·아래 8
    br_mel = 8                          # 링 모서리 8 (+ 연결 플레이트 4)
    br_stand = 15 * 2                   # 접합부 15곳 x 2
    plates = 4
    brackets = br_bass + br_mel + br_stand
    wall = sum(2 * len(front_holes(c)) + 2 * len(side_holes(c)) for c in CABS)
    topb = 2 * len(plate_holes())       # 상판 두 장
    botb = 2 * len(plate_holes())       # 바닥판 두 장
    bridge = 8 * 4                      # 아래 2 (상판 고정) + 위 2 (모터 브래킷)
    feet = 6
    tnut = brackets * 2 + plates * 2 + wall + topb + botb + bridge + feet
    return [
        ("3030 코너 브래킷 (L, 28×28 전후)", brackets, f"울림통 베이스 {br_bass} · 멜로디 {br_mel} · 거치대 {br_stand}"),
        ("3030 일자 연결 플레이트 (2홀)", plates, "멜로디 통 위·아래 링 연결"),
        ("M6 T너트 (3030용, 롤인 또는 드롭인)", tnut, "여유 포함 약 %d개 준비" % (math.ceil(tnut * 1.1 / 50) * 50)),
        ("M6 × 12 볼트", brackets * 2 + plates * 2 + topb + 8 * 2, "브래킷 · 상판 · 모터 브래킷"),
        ("M6 × 20 볼트 + 와셔", wall + botb, "12 mm 벽판 · 바닥판"),
        ("M6 × 16 볼트", 8 * 2, "브리지 (상판 안쪽에서 위로)"),
        ("M6 큰 와셔 (Ø18 전후)", topb + 8 * 2, "얇은 상판용"),
        ("고무발 Ø20 × 15, M6 볼트형", 8 + 6, "울림통 바닥 8 (+ 너트) · 거치대 6"),
        ("L앵글 40 × 40 × 20 (두께 2~3)", 4, "걸림 브래킷 + 나무나사 4×10 8개 + 고무 테이프"),
        ("NEMA17 L 마운트 브래킷", 8, "M3 × 8 볼트 32개 (모터 고정)"),
        ("목공 본드 · 실리콘 실란트", 1, "받침판 접착 · 홈 끝/틈 막기"),
    ]


# ---------------------------------------------------------------------------
# 재단 배치
# ---------------------------------------------------------------------------
def profile_list(stock):
    """막대가 E보다 짧으면 E를 가운데 기둥 위에서 둘로 나눕니다 (일자 플레이트로 이음)."""
    if CROSS + 5 <= stock:
        return PROFILES
    half = CROSS // 2
    return [(("E", half, 6, "거치대 가로대 반쪽", "가운데 기둥 위에서 이음") if k == "E" else (k, L, q, n, m))
            for k, L, q, n, m in PROFILES]


def cut_plan(stock, kerf=3, trim=5):
    pieces = sorted([(L, k) for k, L, n, *_ in profile_list(stock) for _ in range(n)], reverse=True)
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


# ---------------------------------------------------------------------------
# 도면 1: 3030 재단 목록
# ---------------------------------------------------------------------------
def sheet_profiles(stock, n, N):
    s = Svg()
    s.frame(n, N, "3030 프로파일 재단 목록", "막대 배치 축척 약 1:9")
    plist = profile_list(stock)
    total = sum(L * q for _, L, q, *_ in plist)
    rows = [[k, f"{L}", f"{q}", name, note] for k, L, q, name, note in plist]
    y = s.table(14, 28, [(14, "기호"), (22, "길이"), (14, "수량"), (40, "용도"), (46, "비고")], rows)
    s.text(14, y + 6, f"합계 {sum(q for _, _, q, *_ in plist)}개 · 총 길이 {total / 1000:.2f} m (톱날 손실 제외)", 3.2, bold=True)
    for i, (k, *_r) in enumerate(plist):
        s.add(f'<rect x="21.5" y="{f(28 + 6.2 * (i + 1) + 1.4)}" width="3.6" height="3.4" fill="{PCOLOR[k]}" stroke="#111" stroke-width=".2"/>')
    notes = [
        "자르는 법",
        "· 길이 공차 ±0.5 mm, 끝면은 직각(±0.5°). 같은 기호는 스톱을 한 번 맞춰서 연달아 자르면 길이가 똑같습니다.",
        "· A·B는 링의 마주 보는 변이라 길이가 같아야 틀이 직사각형이 됩니다. 조립 후 대각선 길이가 같은지 확인하세요.",
        "· 자른 끝면의 버(거스러미)는 줄로 제거. 홈 끝은 나중에 실리콘이나 엔드캡으로 막습니다(울림통 공기 누설 방지).",
        "· 쇼핑몰 '주문 재단'을 쓰면 표 그대로 주문하면 됩니다(대부분 ±0.5 mm).",
        "",
        "길이를 정한 근거",
        f"· A {RING_W} = 울림통 가로 {W} − 합판 2 × {T}.  B {RING_D} = 깊이 {D} − 2 × {T} − 2 × {P} (A 사이에 끼움).",
        f"· C {post_len(CABS[0])} = 베이스 프레임 높이 {CABS[0]['Hf']} − 2 × {P}. 멜로디 통(프레임 60)은 위·아래 링을 바로 포개서 기둥이 없습니다.",
        f"· E {CROSS} = 울림통 {W} × 2 + 사이 {GAP} + 양쪽 기둥 바깥까지 2 × 60.",
        f"· G {RPOST}, H {FPOST}: 25° 경사 + 고무발 {PAD} mm 기준 계산값. 가로대는 기둥 위에 얹습니다.",
    ]
    yy = y + 16
    for t in notes:
        s.text(14, yy, t, 3.0 if not t.startswith("·") else 2.75, bold=(t and not t.startswith("·")))
        yy += 5.4 if t else 3
    # 막대 배치
    bx, by = 210, 28
    plan = cut_plan(stock)
    s.text(bx, by + 2, f"막대 배치 — {stock} mm 막대, 톱날 3 mm, 끝 정리 5 mm", 3.4, bold=True)
    if plan is None:
        s.text(bx, by + 10, f"{stock} mm 막대는 너무 짧습니다.", 3)
        return s
    k = 190 / stock
    y = by + 9
    for i, b in enumerate(plan):
        s.text(bx - 1.5, y + 4.6, f"{i + 1}", 3, "end", bold=True)
        s.rect(bx, y, stock * k, 7, "th")
        x = bx
        for key, L in b["parts"]:
            s.add(f'<rect x="{f(x)}" y="{f(y)}" width="{f(L * k)}" height="7" fill="{PCOLOR[key]}" stroke="#111" stroke-width=".25"/>')
            lab = f"{key} {L}" if L * k > 13 else key
            s.text(x + L * k / 2, y + 4.7, lab, 2.5 if L * k > 13 else 2.3, "middle", bold=True)
            x += (L + 3) * k
        left = stock - b["used"]
        s.text(bx + stock * k + 1.5, y + 4.6, f"남음 {left}", 2.4, cls="mu")
        y += 10
    s.text(bx, y + 3, f"막대 {len(plan)}개 필요. 다른 길이 막대: python3 docs/build/make_drawings.py --stock 1000", 2.7, cls="mu")
    if plist is not PROFILES:
        y += 5
        s.text(bx, y + 3, f"E는 {CROSS // 2} × 2로 나눠 가운데 기둥 위에서 맞대고 일자 플레이트 2개로 잇습니다(가로대 3줄 → 플레이트 6개).", 2.7, cls="mu")
    # 3030 단면 + 기호 설명
    cx, cy = bx + 32, y + 52
    s.text(bx, y + 16, "3030 단면 (2:1)", 3.2, bold=True)
    q = 2
    s.rect(cx - 15 * q, cy - 15 * q, 30 * q, 30 * q, "alu")
    for ang in range(4):
        rot = f'transform="rotate({ang * 90} {f(cx)} {f(cy)})"'
        s.add(f'<path d="M{f(cx - 4 * q)},{f(cy - 15 * q)} v{f(3 * q)} h{f(-3 * q)} l{f(2 * q)},{f(4 * q)} h{f(10 * q)} '
              f'l{f(2 * q)},{f(-4 * q)} h{f(-3 * q)} v{f(-3 * q)}z" fill="#fff" stroke="#111" stroke-width=".3" {rot}/>')
    s.circle(cx, cy, 3.4 * q, "hole")
    s.dim((cx - 15 * q, cy + 15 * q), (cx + 15 * q, cy + 15 * q), -5, "30")
    s.dim((cx - 4 * q, cy - 15 * q), (cx + 4 * q, cy - 15 * q), 5, "홈 8")
    s.text(cx + 40, cy - 12, "· 홈 폭 8 mm → M6 T너트 사용", 2.8)
    s.text(cx + 40, cy - 6, "· 가운데 구멍 Ø6.8 (M8 탭 가능)", 2.8)
    s.text(cx + 40, cy, "· 조립은 모두 안쪽 코너 브래킷 + T너트", 2.8)
    s.text(cx + 40, cy + 6, "  (끝면 탭/관통 가공 없음)", 2.8)
    return s


# ---------------------------------------------------------------------------
# 도면 2: 판재 재단 목록
# ---------------------------------------------------------------------------
def sheet_wood(n, N):
    s = Svg()
    s.frame(n, N, "판재 재단 목록", "합판 배치 1:12")
    rows = [[k, f"{w} × {h}", f"{t}", f"{q}", name, dno] for k, w, h, t, q, name, dno in WOOD]
    y = s.table(14, 28, [(14, "기호"), (30, "크기"), (16, "두께"), (14, "수량"), (44, "이름"), (16, "도면")], rows)
    notes = [
        "재료",
        "· 12 mm: 자작합판(버치)이나 일반 합판. 무겁고 단단할수록 좋습니다(옆·뒤로 새는 진동이 적음).",
        "· 상판 3·4 mm: 자작합판 또는 가문비(스프루스) 판. 가볍고 단단한 것. 겉결 방향을 가로(500)로.",
        "· 브리지 받침판(T3)은 멜로디 상판 남는 부분에서 잘라도 됩니다.",
        "",
        "재단할 때",
        "· 목재상 재단 서비스에 표를 그대로 주면 됩니다. 크기 공차 ±0.5 mm, 모서리 직각.",
        "· 구멍은 직접 뚫는 것을 추천: 판을 프레임에 대고 홈 위치를 표시한 뒤 Ø6.5로 뚫으면 오차가 없습니다.",
        "· 사운드홀: 홀쏘 Ø65(베이스), Ø80(멜로디). 3 mm 판은 양쪽에서 반씩 뚫어야 뜯어지지 않습니다.",
        "· 상판·바닥판 크기(500 × 360)는 벽판 바깥까지 덮는 크기입니다.",
    ]
    yy = y + 9
    for t in notes:
        s.text(14, yy, t, 3.0 if not t.startswith("·") else 2.75, bold=(t and not t.startswith("·")))
        yy += 5.4 if t else 3
    # 12 mm 판 배치
    pieces = [(k, w, h) for k, w, h, t, q, *_ in WOOD for _ in range(q) if t == 12]
    SW, SH = 2440, 1220
    placed, used = sheet_plan(pieces, SW, SH)
    k = 1 / 12
    bx, by = 196, 36
    s.text(bx, 30, f"12 mm 합판 배치 — 1220 × 2440 한 장 (실제 사용 약 {SW} × {used})", 3.4, bold=True)
    s.rect(bx, by, SW * k, SH * k, "th")
    for key, x, yv, w, h in placed:
        s.rect(bx + x * k, by + yv * k, w * k, h * k, "wood")
        s.text(bx + (x + w / 2) * k, by + (yv + h / 2) * k + 1, key, 2.8 if h * k > 5 else 2.2, "middle", bold=True)
        if h * k > 9:
            s.text(bx + (x + w / 2) * k, by + (yv + h / 2) * k + 4.2, f"{w}×{h}", 2.1, "middle", cls="mu")
    s.text(bx + SW * k / 2, by + SH * k + 5, "회색 테두리 = 원판 1220 × 2440. 반장(1220 × 1220) 두 장으로도 됩니다.", 2.6, "middle", cls="mu")
    # 얇은 판
    ty = by + SH * k + 16
    s.text(bx, ty, "얇은 판", 3.4, bold=True)
    k2 = 1 / 8
    s.rect(bx, ty + 4, 500 * k2, 360 * k2, "wood2")
    s.text(bx + 250 * k2, ty + 4 + 180 * k2, "T1 4 mm", 2.8, "middle", bold=True)
    s.rect(bx + 70, ty + 4, 500 * k2, 360 * k2, "wood")
    s.text(bx + 70 + 250 * k2, ty + 4 + 180 * k2, "T2 3 mm", 2.8, "middle", bold=True)
    for i in range(8):
        s.rect(bx + 140 + (i % 2) * (PLATE[0] * k2 + 2), ty + 4 + (i // 2) * (PLATE[1] * k2 + 2), PLATE[0] * k2, PLATE[1] * k2, "wood")
    s.text(bx + 140, ty + 4 + 4 * (PLATE[1] * k2 + 2) + 4, "T3 140 × 30 × 3, 8장", 2.6)
    s.text(bx, ty + 4 + 360 * k2 + 6, "축척 1:8", 2.4, cls="mu")
    return s


# ---------------------------------------------------------------------------
# 도면 3: 울림통 프레임 조립도
# ---------------------------------------------------------------------------
def draw_profile_rect(v, x, y, w, h, key=None, cls="alu"):
    v.rect(x, y, w, h, cls)
    if key:
        cx, cy = v.p(x + w / 2, y + h / 2)
        v.s.tag(cx, cy, key, 2.2)


def sheet_frames(n, N):
    s = Svg()
    s.frame(n, N, "울림통 프레임 조립도", "1:5 · 상세 1:1")
    k = 1 / 5
    for row, c in enumerate(CABS):
        oy = 38 + row * 96
        s.text(14, oy - 7, f"{c['name']} — 프레임 {FW} × {FD} × {c['Hf']}", 3.6, bold=True)
        # 평면 (위에서 본 링)
        vp = View(s, 24, oy + 6, k, 0, FD)
        draw_profile_rect(vp, 0, 0, FW, P, "A")
        draw_profile_rect(vp, 0, FD - P, FW, P, "A")
        draw_profile_rect(vp, 0, P, P, RING_D, "B")
        draw_profile_rect(vp, FW - P, P, P, RING_D, "B")
        for (x, yv, sx, sy) in [(P, P, 1, 1), (FW - P, P, -1, 1), (P, FD - P, 1, -1), (FW - P, FD - P, -1, -1)]:
            vp.poly([(x + sx * 7, yv), (x, yv), (x, yv + sy * 7)], "red", close=False)
            if post_len(c) > 0:
                vp.rect(x - (P if sx > 0 else 0), yv - (P if sy > 0 else 0), P, P, "alu2")
        vp.text(FW / 2, -16, "평면 (위에서) · 아래가 앞", 2.6, cls="mu")
        vp.dim((0, FD), (FW, FD), -5)
        vp.dim((0, 0), (0, FD), -5)
        vp.dim((P, FD / 2), (FW - P, FD / 2), 0, f"안쪽 {FW - 2 * P}", 2.3)
        a, b = vp.p(0, 0), vp.p(FW, FD)
        s.line(*a, *b, "cen")
        s.text((a[0] + b[0]) / 2 + 9, (a[1] + b[1]) / 2 + 5, f"대각선 {math.hypot(FW, FD):.0f} (양쪽 같게)", 2.3, cls="mu")
        # 정면
        fx = 24 + FW * k + 22
        vf = View(s, fx, oy + 6 + (FD - c["Hf"]) * k, k, 0, c["Hf"])
        draw_profile_rect(vf, 0, 0, FW, P, "A")
        draw_profile_rect(vf, 0, c["Hf"] - P, FW, P, "A")
        if post_len(c) > 0:
            draw_profile_rect(vf, 0, P, P, post_len(c), "C")
            draw_profile_rect(vf, FW - P, P, P, post_len(c), "C")
            for x, sx in [(P, 1), (FW - P, -1)]:
                for yv, sy in [(P, 1), (c["Hf"] - P, -1)]:
                    vf.poly([(x + sx * 7, yv), (x, yv), (x, yv + sy * 7)], "red", close=False)
        else:
            for x in (120, FW - 120):
                vf.rect(x - 6, 8, 12, 44, "stl")
            vf.text(FW / 2, P + 2, "위·아래 링을 바로 포갬 (일자 플레이트 4개로 연결)", 2.2, cls="mu")
        vf.text(FW / 2, c["Hf"] + 9, "정면 (앞에서)", 2.6, cls="mu")
        vf.dim((FW, 0), (FW, c["Hf"]), 5)
        if post_len(c) > 0:
            vf.dim((0, P), (0, c["Hf"] - P), -5, f"C {post_len(c)}")
        # 옆면
        sx0 = fx + FW * k + 20
        vs = View(s, sx0, oy + 6 + (FD - c["Hf"]) * k, k, 0, c["Hf"])
        vs.rect(0, 0, P, P, "alu2")
        vs.rect(FD - P, 0, P, P, "alu2")
        vs.rect(0, c["Hf"] - P, P, P, "alu2")
        vs.rect(FD - P, c["Hf"] - P, P, P, "alu2")
        draw_profile_rect(vs, P, 0, RING_D, P, "B")
        draw_profile_rect(vs, P, c["Hf"] - P, RING_D, P, "B")
        if post_len(c) > 0:
            draw_profile_rect(vs, 0, P, P, post_len(c))
            draw_profile_rect(vs, FD - P, P, P, post_len(c))
        vs.text(FD / 2, c["Hf"] + 9, "옆면 · 왼쪽이 앞", 2.6, cls="mu")
        vs.dim((0, 0), (FD, 0), 5)
        # 부품 수
        info = [f"A {RING_W} × 4", f"B {RING_D} × 4"] + ([f"C {post_len(c)} × 4"] if post_len(c) > 0 else [])
        br = 16 if post_len(c) > 0 else 8
        info += [f"코너 브래킷 {br}개" + (" + 일자 플레이트 4개" if post_len(c) <= 0 else "")]
        info += [f"내부 ≈ {volume_l(c):.1f} L → 사운드홀 Ø{c['hole']} 로 ≈ {c['f']} Hz"]
        for i, t in enumerate(info):
            s.text(sx0 + FD * k + 12, oy + 10 + i * 5.2, t, 2.8, bold=(i < 3))
    # 상세: 코너 브래킷 (위에서 본 안쪽 모서리)
    dx, dy = 40, 232
    s.text(22, 226, "상세: 링 안쪽 모서리 (위에서, 1:1)", 3.2, bold=True)
    s.rect(dx, dy, 90, 30, "alu")                    # A
    s.rect(dx, dy + 30, 30, 26, "alu")               # B (A 사이에 끼움)
    s.tag(dx + 60, dy + 15, "A")
    s.tag(dx + 15, dy + 44, "B")
    s.rect(dx + 30, dy + 30, 28, 2, "stl")           # 브래킷 다리 1 (A 안쪽 면)
    s.rect(dx + 30, dy + 30, 2, 26, "stl")           # 브래킷 다리 2 (B 옆면)
    s.leader(dx + 45, dy + 31, dx + 104, dy + 34, "코너 브래킷: 다리마다 M6 × 12 + T너트 1개", 2.6)
    s.text(dx + 104, dy + 41, "B 끝면을 A 옆면에 맞대고, 브래킷은 링 안쪽에.", 2.5, cls="mu")
    s.text(dx + 104, dy + 46, "바깥 면 홈은 판재 볼트용으로 비워 둡니다.", 2.5, cls="mu")
    s.text(dx + 104, dy + 51, "평평한 바닥 위에서 링을 짜고 대각선 길이를 맞춘 뒤 조입니다.", 2.5, cls="mu")
    return s


# ---------------------------------------------------------------------------
# 도면 4: 상판 가공도 + 브리지 상세
# ---------------------------------------------------------------------------
def sheet_tops(n, N):
    s = Svg()
    s.frame(n, N, "상판 가공도 · 모터 브리지", "1:3 · 상세 3:4")
    k = 1 / 3
    for i, c in enumerate(CABS):
        ox = 26 + i * 196
        oy = 42
        v = View(s, ox, oy, k, 0, D)
        s.text(ox, oy - 12, f"{'T1' if i == 0 else 'T2'} {c['name']} 상판 {W} × {D} × {c['topT']}", 3.6, bold=True)
        v.rect(0, 0, W, D, "wood" if i else "wood2")
        # 프레임이 받치는 띠 (숨은선)
        v.rect(T, T, FW, FD, "hid")
        v.rect(T + P, T + P, FW - 2 * P, FD - 2 * P, "hid")
        for x, d in plate_holes():
            v.circle(x, d, 3.25, "hole")
        hx, hd = c["hc"]
        v.circle(hx, hd, c["hole"] / 2, "hole")
        v.line(hx - c["hole"] / 2 - 6, hd, hx + c["hole"] / 2 + 6, hd, "cen")
        v.line(hx, hd - c["hole"] / 2 - 6, hx, hd + c["hole"] / 2 + 6, "cen")
        v.text(hx, hd - 2, f"Ø{c['hole']}", 2.8, bold=True)
        for j, (mx, md) in enumerate(c["motors"]):
            v.rect(mx - PLATE[0] / 2, md - PLATE[1] / 2, PLATE[0], PLATE[1], "hid")      # 받침판 (안쪽)
            v.rect(mx - BRIDGE / 2, md - P / 2, BRIDGE, P, "th")                          # 브리지 (바깥)
            for sx in (-1, 1):
                v.circle(mx + sx * BB, md, 3.25, "hole")
            v.line(mx - BRIDGE / 2 - 5, md, mx + BRIDGE / 2 + 5, md, "cen")
            v.line(mx, md - 22, mx, md + 22, "cen")
            # 모터 축 방향 (앞쪽)
            a = v.p(mx, md - 2)
            b = v.p(mx, md - 16)
            s.add(f'<line x1="{f(a[0])}" y1="{f(a[1])}" x2="{f(b[0])}" y2="{f(b[1])}" stroke="#b91c1c" stroke-width=".35" marker-end="url(#ar)"/>')
            v.text(mx + 9, md + 5, f"M{j + 1}", 2.6, bold=True)
        # ordinate 치수
        ordinate(v, TOP_X, "x", D, -1)
        ordinate(v, TOP_D, "y", 0, -1)
        v.text(W / 2, -14, "앞 (청중 쪽)  ▼", 2.8, bold=True)
        v.dim((0, 0), (W, 0), 12)
        v.dim((W, 0), (W, D), -5)
        # 좌표표
        rows = [["사운드홀", f"{hx}", f"{hd}", f"Ø{c['hole']}"]]
        base = 4 if c["key"] == "bass" else 0
        rows += [[f"브리지 M{j + 1} (모터 {base + j})", f"{mx}", f"{md}", f"볼트 {mx - BB} · {mx + BB}"]
                 for j, (mx, md) in enumerate(c["motors"])]
        s.table(ox, oy + D * k + 20, [(36, "위치"), (16, "x"), (16, "d"), (40, "구멍")], rows, size=2.6, rh=5.2)
    s.text(26, 222, "x = 왼쪽 끝에서, d = 앞 끝에서. 바깥 24개 Ø6.5 = 프레임 윗면 홈(끝에서 27) · 브리지 볼트 Ø6.5.", 2.6, cls="mu")
    s.text(26, 232, "(모터 n) = 펌웨어 모터 번호 = Mega 배선표의 번호 (docs/hardware.md 5절). 베이스 통 = 모터 4~7, 멜로디 통 = 모터 0~3.", 2.6, cls="mu")
    s.text(26, 227, "점선 = 프레임이 받치는 띠와 안쪽 브리지 받침판. 빨간 화살표 = 모터 축 방향(앞쪽). 브리지 · 받침판 · 구멍이 프레임 띠에 걸리지 않습니다.", 2.6, cls="mu")
    # 브리지 단면 상세
    dx, dy = 140, 272
    s.text(26, 242, "브리지 고정 상세 (단면, 3:4)", 3.2, bold=True)
    q = 0.75
    t = 4
    s.rect(dx - 70 * q, dy, 140 * q, t * q, "wood2")                           # 상판
    s.rect(dx - 70 * q, dy + t * q, 140 * q, 3 * q, "wood")                    # 받침판
    s.rect(dx - 60 * q, dy - 30 * q, 120 * q, 30 * q, "alu")                   # 브리지
    s.rect(dx - 25 * q, dy - 34 * q, 50 * q, 4 * q, "stl")                     # 모터 L브래킷
    for sx in (-1, 1):
        bx = dx + sx * BB * q
        s.rect(bx - 3 * q, dy - 6 * q, 6 * q, 13 * q + t * q, "stl")
        s.rect(bx - 5 * q, dy + (t + 3) * q, 10 * q, 4 * q, "stl")
        s.rect(bx - 6 * q, dy - 8 * q, 12 * q, 3 * q, "rub")
    s.leader(dx - 60 * q + 4, dy - 26 * q, dx - 70, dy - 26, "D 3030 브리지 120", 2.5)
    s.leader(dx + 10, dy - 32 * q, dx + 64, dy - 30, "NEMA17 L브래킷 (M6 × 12, T너트 2)", 2.5)
    s.leader(dx + BB * q + 5, dy - 7 * q, dx + 64, dy - 18, "T너트 (브리지 아랫면 홈)", 2.5)
    s.leader(dx - 60 * q, dy + 2 * q, dx - 70, dy + 4, "상판 3·4 mm", 2.5)
    s.leader(dx - 64 * q, dy + 6 * q, dx - 70, dy + 10, "받침판 T3 (목공 본드)", 2.5)
    s.leader(dx + BB * q + 2, dy + 10 * q, dx + 64, dy + 10, "M6 × 16 + 큰 와셔, 안쪽에서 위로", 2.5)
    return s


# ---------------------------------------------------------------------------
# 도면 5: 벽판 · 바닥판 가공도
# ---------------------------------------------------------------------------
def panel(s, ox, oy, k, w, h, holes, title, cls="wood", note=None, ord_x=True, ord_y=True):
    v = View(s, ox, oy, k, 0, h)
    v.rect(0, 0, w, h, cls)
    for x, y in holes:
        v.circle(x, y, 3.25, "hole")
    s.text(ox, oy - 9 if ord_x else oy - 3, title, 3.0, bold=True)
    xs = sorted({x for x, _ in holes})
    ys = sorted({y for _, y in holes})
    if ord_x:
        ordinate(v, xs, "x", h, -1, 2.1)
    if ord_y:
        ordinate(v, ys, "y", w, 1, 2.1)
    v.dim((0, 0), (w, 0), 5)
    if note:
        s.text(ox, oy + h * k + 12, note, 2.4, cls="mu")
    return v


def sheet_walls(n, N):
    s = Svg()
    s.frame(n, N, "벽판 · 바닥판 가공도", "1:4")
    k = 1 / 4
    b, m = CABS
    x1, x2 = 22, 182
    v = panel(s, x1, 40, k, W, b["Hf"], front_holes(b), f"W1 베이스 앞판·뒤판 {W} × {b['Hf']} (2장)")
    v.dim((0, 0), (0, b["Hf"]), 5)
    v = panel(s, x2, 40, k, FD, b["Hf"], side_holes(b), f"W2 베이스 옆판 {FD} × {b['Hf']} (2장)")
    v.dim((0, 0), (0, b["Hf"]), 5)
    v = panel(s, x1, 112, k, W, m["Hf"], front_holes(m), f"W3 멜로디 앞판·뒤판 {W} × {m['Hf']} (2장)")
    v.dim((0, 0), (0, m["Hf"]), 5)
    v = panel(s, x2, 112, k, FD, m["Hf"], side_holes(m), f"W4 멜로디 옆판 {FD} × {m['Hf']} (2장)")
    v.dim((0, 0), (0, m["Hf"]), 5)
    s.text(x1, 150, "구멍은 모두 Ø6.5 (M6 × 20 + 와셔 → 프레임 바깥 홈의 T너트). x = 왼쪽 끝에서, 높이 = 아래 끝에서.", 2.6, cls="mu")
    s.text(x1, 155, "앞판·뒤판이 옆판 끝면을 덮습니다(앞판 500 = 프레임 476 + 옆판 2 × 12). 옆판 그림은 왼쪽이 앞.", 2.6, cls="mu")
    s.text(x1, 160, "벽판은 맞닿는 면에 실리콘을 얇게 바르고 조이면 공기가 새지 않습니다(울림통 공명이 약해지지 않게).", 2.6, cls="mu")
    # 바닥판
    bx, by = 304, 46
    k = 1 / 5
    v = View(s, bx, by, k, 0, D)
    s.text(bx, by - 9, f"W5 바닥판 {W} × {D} (2장, 같음)", 3.0, bold=True)
    v.rect(0, 0, W, D, "wood")
    for x, d in plate_holes():
        v.circle(x, d, 3.25, "hole")
    for x, d in PADS:
        v.circle(x, d, 10, "rub")
        v.circle(x, d, 3.5, "hole")
    for x in LUG_X:
        v.rect(x - 10, LUG_D, 20, LUG, "stl")
        v.circle(x, LUG_D + 12, 1.2, "hole")
        v.circle(x, LUG_D + 30, 1.2, "hole")
    ordinate(v, TOP_X, "x", D, -1, 2.1)
    ordinate(v, TOP_D, "y", 0, -1, 2.1)
    v.dim((0, 0), (W, 0), 5)
    v.text(W / 2, -15, "앞 ▼ (위에서 본 그림, 1:5)", 2.4, cls="mu")
    rows = [["바깥 볼트 24개", "Ø6.5", "상판과 같은 위치"],
            ["고무발 4개", "Ø7", f"x {PADS[0][0]} · {PADS[1][0]} / d {PADS[0][1]} · {PADS[2][1]}"],
            ["걸림 L앵글 2개", "나무나사", f"x {LUG_X[0]} · {LUG_X[1]}, 세운 면 d = {LUG_D}"]]
    bx -= 16
    s.table(bx, by + D * k + 22, [(28, "항목"), (14, "구멍"), (70, "위치")], rows, size=2.5, rh=5.2)
    s.text(bx, by + D * k + 47, "걸림 L앵글: 세운 면이 아래로, 앞쪽을 향하게. 앞면에 2 mm 고무 테이프.", 2.4, cls="mu")
    s.text(bx, by + D * k + 52, "위치는 거치대에 올려 앞 가로대 뒷면에 닿도록 맞춘 뒤 고정해도 됩니다.", 2.4, cls="mu")
    s.text(bx, by + D * k + 57, "고무발은 M6 볼트형: 바닥판을 관통해 안쪽에서 너트로 고정.", 2.4, cls="mu")
    # 단면: 벽판 고정 방식
    dx, dy = 40, 190
    s.text(22, 171, "울림통 모서리 단면 (위에서, 1:1) — 판재는 프레임 바깥에", 3.2, bold=True)
    s.rect(dx, dy, 30, 30, "alu")
    s.rect(dx - 12, dy - 12, 12, 70, "wood")          # 옆판 (왼쪽)
    s.rect(dx - 12, dy - 12, 90, 12, "wood")          # 앞판 (위쪽)
    s.text(dx + 15, dy + 16, "A", 3, "middle", bold=True)
    s.rect(dx + 12, dy - 15, 6, 3, "stl")             # 볼트 머리
    s.rect(dx + 13.5, dy - 12, 3, 20, "stl")          # 볼트
    s.rect(dx + 10, dy + 2, 10, 4, "stl")             # T너트
    s.leader(dx + 15, dy - 15, dx + 92, dy - 14, "M6 × 20 + 와셔 → T너트 (프레임 바깥 홈)", 2.5)
    s.leader(dx + 60, dy - 6, dx + 92, dy - 4, "앞판 W1/W3: 옆판 끝면까지 덮음", 2.5)
    s.leader(dx - 6, dy + 50, dx + 30, dy + 62, "옆판 W2/W4", 2.5)
    s.text(dx + 52, dy + 30, "안쪽 = 공기", 2.6, cls="mu")
    # 조립 순서
    steps = [
        "울림통 조립 순서",
        "1. 프레임(도면 3)을 짜고, 바깥 홈에 T너트를 넣어 둡니다.",
        "2. 바닥판을 프레임 아래에, 옆판 → 앞판·뒤판 순서로 볼트 고정.",
        "3. 상판에 받침판(T3)을 본드로 붙이고, 브리지를 M6 × 16으로 고정 (도면 4).",
        "4. 브리지에 모터와 L브래킷을 달고, 모터 선을 사운드홀이나 작은 구멍으로 빼냅니다.",
        "5. 상판을 프레임 위에 올려 24개 볼트를 대각선 순서로 고르게 조입니다.",
        "6. 바닥에 고무발 4개, 걸림 L앵글 2개를 붙이고 거치대에 올립니다(도면 6).",
    ]
    for i, t in enumerate(steps):
        s.text(150, 196 + i * 6.2, t, 3.0 if i == 0 else 2.75, bold=(i == 0))
    return s


# ---------------------------------------------------------------------------
# 도면 6: 거치대 조립도
# ---------------------------------------------------------------------------
def cab_world(c, d, yl):
    """울림통 로컬 (앞에서 깊이 d, 바닥에서 높이 yl) → 옆면 (z, y)."""
    co, si = math.cos(TILT), math.sin(TILT)
    return (yl * si - d * co, Y0 + yl * co + d * si)


def sheet_stand(n, N):
    s = Svg()
    s.frame(n, N, "거치대 조립도", "정면·평면 1:8 · 옆면 1:5 · 상세 1:2")
    # 정면 (x: XMIN..XMAX)
    k = 1 / 8
    vf = View(s, 22, 40, k, XMIN, 330)
    s.text(22, 34, "정면 (앞에서)", 3.4, bold=True)
    for x in (XL, XM, XR):
        vf.rect(x - P / 2, FLOOR_Y - P / 2, P, P, "alu2")                                  # 바닥 레일 단면
        vf.rect(x - P / 2, FLOOR_Y + P / 2, P, Y_FRONT - P / 2 - FLOOR_Y - P / 2, "alu")      # 앞 기둥 H
        vf.rect(x - 10, 0, 20, FEET, "rub")
    vf.rect(XMIN, Y_FRONT - P / 2, CROSS, P, "alu")
    s.tag(*vf.p((XMIN + XMAX) / 2, Y_FRONT), "E", 2.2)
    s.tag(*vf.p(XL, (Y_FRONT + FLOOR_Y) / 2 + 3), "H", 2.2)
    for c, x0 in zip(CABS, (0, W + GAP)):
        h = T + c["Hf"] + c["topT"]
        top = cab_world(c, 0, h)
        vf.poly([(x0, Y0), (x0 + W, Y0), (x0 + W, top[1]), (x0, top[1])], "hid")
        vf.text(x0 + W / 2, (Y0 + top[1]) / 2, c["name"], 2.6, cls="mu")
    vf.dim((XMIN, 0), (XMAX, 0), 4, f"E {CROSS}")
    vf.dim((XL, FLOOR_Y + P / 2 + 2), (XM, FLOOR_Y + P / 2 + 2), 0, f"{XM - XL:g}", 2.2)
    vf.dim((XM, FLOOR_Y + P / 2 + 2), (XR, FLOOR_Y + P / 2 + 2), 0, f"{XR - XM:g}", 2.2)
    s.text(22, 97, "기둥 중심 간격: 왼쪽 끝에서 15 · 590 · 1165 (가운데 기둥은 두 울림통 사이)", 2.5, cls="mu")
    # 평면
    vp = View(s, 22, 112, k, XMIN, 20)
    s.text(22, 107, "평면 (위에서, 울림통 뺌) · 아래가 앞", 2.8, bold=True)
    for x in (XL, XM, XR):
        vp.rect(x - P / 2, RAIL_Z[0], P, RAIL, "alu")
        vp.rect(x - P / 2, ZF - P / 2, P, P, "alu2")
        vp.rect(x - P / 2, ZR - P / 2, P, P, "alu2")
    vp.rect(XMIN, ZB - P / 2, CROSS, P, "alu")
    vp.rect(XMIN + 20, -168 - 90, SHELF[0], SHELF[1], "hid")
    s.tag(*vp.p(XL, -150), "F", 2.2)
    s.tag(*vp.p((XMIN + XMAX) / 2, ZB), "E", 2.2)
    vp.text((XMIN + XMAX) / 2, -168 + 4, f"W6 선반 {SHELF[0]} × {SHELF[1]} (바닥 레일 위)", 2.4, cls="mu")
    vp.dim((XR + P / 2, RAIL_Z[0]), (XR + P / 2, RAIL_Z[1]), -5, f"F {RAIL}")
    # 옆면
    k2 = 1 / 5
    zmin, zmax = -360, 140
    ox = 22 + 1180 * k + 30
    vs = View(s, ox, 40, k2, zmin, 520)
    s.text(ox, 34, "옆면 (왼쪽에서) · 오른쪽이 앞 · 25°", 3.4, bold=True)
    for z, (zz0, zz1) in [(0, RAIL_Z)]:
        vs.rect(zz0, FLOOR_Y - P / 2, zz1 - zz0, P, "alu")
    vs.rect(ZB - P / 2, FLOOR_Y - P / 2, P, P, "alu2")
    vs.rect(ZF - P / 2, FLOOR_Y + P / 2, P, FPOST, "alu")
    vs.rect(ZR - P / 2, FLOOR_Y + P / 2, P, RPOST, "alu")
    vs.rect(ZF - P / 2, Y_FRONT - P / 2, P, P, "alu2")
    vs.rect(ZR - P / 2, Y_REAR - P / 2, P, P, "alu2")
    for z in (5, -335):
        vs.rect(z - 10, 0, 20, FEET, "rub")
    vs.rect(-258, FLOOR_Y + P / 2, 180, 12, "wood")
    s.tag(*vs.p(ZF, FLOOR_Y + P / 2 + FPOST / 2), "H", 2.2)
    s.tag(*vs.p(ZR, FLOOR_Y + P / 2 + RPOST / 2), "G", 2.2)
    s.tag(*vs.p(-150, FLOOR_Y), "F", 2.2)
    # 베이스 울림통 (옆면)
    c = CABS[0]
    h = T + c["Hf"]
    outline = [cab_world(c, 0, 0), cab_world(c, D, 0), cab_world(c, D, h + c["topT"]), cab_world(c, 0, h + c["topT"])]
    vs.poly(outline, "hid")
    vs.poly([cab_world(c, 0, h), cab_world(c, D, h)], "hid", close=False)
    for mx, md in c["motors"][:2]:
        pts = [cab_world(c, md - 22, h + c["topT"]), cab_world(c, md + 22, h + c["topT"]),
               cab_world(c, md + 22, h + c["topT"] + 80), cab_world(c, md - 22, h + c["topT"] + 80)]
        vs.poly(pts, "hid")
    mid = cab_world(c, D / 2, h / 2)
    vs.text(mid[0], mid[1], "베이스 울림통", 2.6, cls="mu")
    for d in (PADS[0][1], PADS[2][1]):
        a, b2 = cab_world(c, d - 10, 0), cab_world(c, d + 10, 0)
        a2, b3 = cab_world(c, d - 10, -PAD), cab_world(c, d + 10, -PAD)
        vs.poly([a, b2, b3, a2], "rub")
    lug = [cab_world(c, LUG_D, 0), cab_world(c, LUG_D + 3, 0), cab_world(c, LUG_D + 3, -LUG), cab_world(c, LUG_D, -LUG)]
    vs.poly(lug, "stl")
    vs.dim((ZR, 0), (ZF, 0), 5, f"{ZF - ZR:g}")
    vs.dim((zmin + 5, FLOOR_Y + P / 2), (zmin + 5, Y_FRONT + P / 2), 0, f"{Y_FRONT + P / 2 - FLOOR_Y - P / 2:.0f}", 2.2)
    vs.dim((zmin + 25, FLOOR_Y + P / 2), (zmin + 25, Y_REAR + P / 2), 0, f"{Y_REAR + P / 2 - FLOOR_Y - P / 2:.0f}", 2.2)
    s.leader(*vs.p(ZF, Y_FRONT + P / 2), *vs.p(110, Y_FRONT - 40), "앞 가로대 E (기둥 H 위)", 2.5)
    s.leader(*vs.p(ZR - P / 2, Y_REAR), *vs.p(-420, Y_REAR + 40), "뒤 가로대 E (기둥 G 위)", 2.5)
    # 상세: 걸림 브래킷
    dx0, dy0 = 22, 172
    q = 1 / 2
    s.text(dx0, dy0 - 2, "상세: 고무발 · 걸림 L앵글 (옆면 1:2)", 3.2, bold=True)
    vd = View(s, dx0 + 6, dy0 + 6, q, -110, 200)
    vd.rect(ZF - P / 2, Y_FRONT - P / 2, P, P, "alu2")
    vd.rect(ZF - P / 2, Y_FRONT - P / 2 - 40, P, 40 - 0.01, "alu")
    pts = [cab_world(c, 0, 0), cab_world(c, 150, 0), cab_world(c, 150, T), cab_world(c, 0, T)]
    vd.poly(pts, "wood")
    a, b2 = cab_world(c, PADS[0][1] - 10, 0), cab_world(c, PADS[0][1] + 10, 0)
    a2, b3 = cab_world(c, PADS[0][1] - 10, -PAD), cab_world(c, PADS[0][1] + 10, -PAD)
    vd.poly([a, b2, b3, a2], "rub")
    vd.poly([cab_world(c, LUG_D, 0), cab_world(c, LUG_D + LUG, 0), cab_world(c, LUG_D + LUG, -3), cab_world(c, LUG_D + 3, -3),
             cab_world(c, LUG_D + 3, -LUG), cab_world(c, LUG_D, -LUG)], "stl")
    vd.poly([cab_world(c, LUG_D - 2, -6), cab_world(c, LUG_D, -6), cab_world(c, LUG_D, -LUG + 2), cab_world(c, LUG_D - 2, -LUG + 2)], "rub")
    s.leader(*vd.p(*cab_world(c, PADS[0][1], -PAD / 2)), dx0 + 112, dy0 + 14, f"고무발 Ø20 × {PAD} (M6 볼트형)", 2.5)
    s.leader(*vd.p(*cab_world(c, LUG_D + 1.5, -LUG + 6)), dx0 + 112, dy0 + 34, "L앵글 40 × 40 + 고무 테이프 2 mm", 2.5)
    s.leader(*vd.p(ZF, Y_FRONT), dx0 + 112, dy0 + 52, "앞 가로대 E", 2.5)
    s.leader(*vd.p(*cab_world(c, 120, T / 2)), dx0 + 112, dy0 + 4, "바닥판 W5 (12 mm)", 2.5)
    s.text(dx0, dy0 + 78, "울림통은 고무발 위에 얹히기만 하고, 앞으로 미끄러지면 L앵글이 앞 가로대 뒷면에 걸립니다.", 2.5, cls="mu")
    s.text(dx0, dy0 + 83, "가로대와 바닥판 사이 최소 간격 ≈ 8 mm (가로대 앞 모서리). 고무발이 낮으면 바닥판이 닿습니다.", 2.5, cls="mu")
    # 부품표
    rows = [["E", f"{CROSS}", "3", "앞 위 · 뒤 위 · 뒤 바닥"], ["F", f"{RAIL}", "3", "바닥 레일 (뒤 가로대에 맞닿음)"],
            ["G", f"{RPOST}", "3", "뒤 기둥 (F 위)"], ["H", f"{FPOST}", "3", "앞 기둥 (F 위)"],
            ["", "", "30", "코너 브래킷 (접합부 15곳 × 2)"], ["", "", "6", "고무발 (레일·가로대 아래 T너트)"]]
    s.table(270, 172, [(12, "기호"), (18, "길이"), (12, "수량"), (66, "")], rows, size=2.6, rh=5.4)
    s.text(270, 214, "접합: 기둥-레일은 앞뒤 두 면, 가로대-기둥은 좌우 두 면에 브래킷.", 2.5, cls="mu")
    s.text(270, 219, "뒤 바닥 가로대는 레일 끝을 받치고, 레일 옆면 두 곳에 브래킷.", 2.5, cls="mu")
    s.text(270, 224, "가로대 높이 = 고무발이 바닥판에 닿는 높이(계산값). 조립 후 흔들림 없는지 확인.", 2.5, cls="mu")
    return s


# ---------------------------------------------------------------------------
def build(stock):
    sheets = [sheet_profiles, sheet_wood, sheet_frames, sheet_tops, sheet_walls, sheet_stand]
    N = len(sheets)
    out = []
    for i, fn in enumerate(sheets, 1):
        out.append(fn(stock, i, N) if fn is sheet_profiles else fn(i, N))
    return out


def readme(stock):
    plist = profile_list(stock)
    plan = cut_plan(stock)
    L = ["# 조립 도면 · 재단 목록", "",
         "NEMA17 8개 · 울림통 2개 · 3030 거치대 시제품([../prototype/](../prototype/))을 만들기 위한 재단 목록과 도면입니다.",
         "이 파일과 도면은 `make_drawings.py` 가 만듭니다. 치수를 바꾸려면 스크립트 위쪽 값을 고친 뒤 다시 실행하세요.", "",
         "- **도면 (A3 6장):** [drawings.pdf](drawings.pdf) · 브라우저로 보기 [drawings.html](drawings.html)",
         "- 막대 길이가 다르면: `python3 docs/build/make_drawings.py --list --stock 1000`", "",
         "| 1. 프로파일 재단 | 2. 판재 재단 | 3. 프레임 |", "|---|---|---|",
         "| ![](images/sheet-1.png) | ![](images/sheet-2.png) | ![](images/sheet-3.png) |",
         "| **4. 상판 · 브리지** | **5. 벽판 · 바닥판** | **6. 거치대** |",
         "| ![](images/sheet-4.png) | ![](images/sheet-5.png) | ![](images/sheet-6.png) |", "",
         "## 1. 3030 프로파일", "",
         "| 기호 | 길이 (mm) | 수량 | 용도 |", "|---|--:|--:|---|"]
    L += [f"| {k} | {Lg} | {q} | {n}{' (' + m + ')' if m else ''} |" for k, Lg, q, n, m in plist]
    L += ["", f"합계 {sum(q for _, _, q, *_ in plist)}개, 총 {sum(a * b for _, a, b, *_ in plist) / 1000:.2f} m. "
          f"{stock} mm 막대 **{len(plan)}개**로 자를 때(톱날 3 mm, 끝 정리 5 mm):", "", "```"]
    L += [f"막대 {i}: " + " + ".join(f"{k}{Lg}" for k, Lg in b["parts"]) + f"   (남음 {stock - b['used']})" for i, b in enumerate(plan, 1)]
    L += ["```", "", "## 2. 판재", "", "| 기호 | 크기 (mm) | 두께 | 수량 | 이름 |", "|---|---|--:|--:|---|"]
    L += [f"| {k} | {w} × {h} | {t} | {q} | {n} |" for k, w, h, t, q, n, _ in WOOD]
    L += ["", "12 mm 판은 1220 × 2440 한 장의 절반 정도면 됩니다. 목재상 재단 서비스에 위 표를 그대로 주면 됩니다.", "",
          "## 3. 하드웨어", "", "| 부품 | 수량 | 비고 |", "|---|--:|---|"]
    L += [f"| {n} | {q} | {m} |" for n, q, m in hardware()]
    L += ["", "## 4. 설계 요약", "",
          f"- 울림통 바깥 {W} × {D} mm. 3030 프레임({FW} × {FD})을 짜고 **12 mm 합판을 프레임 바깥에 볼트로** 붙입니다.",
          "  3030 홈은 폭 8 mm라 12 mm 판을 끼울 수 없어서, 판이 프레임을 바깥에서 덮는 방식입니다. 판을 떼었다 붙이며 실험하기도 쉽습니다.",
          f"- 베이스 통: 프레임 높이 {CABS[0]['Hf']}, 내부 ≈ {volume_l(CABS[0]):.0f} L, 상판 {CABS[0]['topT']} mm, 사운드홀 Ø{CABS[0]['hole']} → ≈ {CABS[0]['f']} Hz.",
          f"- 멜로디 통: 프레임 높이 {CABS[1]['Hf']}(위·아래 링을 바로 포갬), 내부 ≈ {volume_l(CABS[1]):.1f} L, 상판 {CABS[1]['topT']} mm, 사운드홀 Ø{CABS[1]['hole']} → ≈ {CABS[1]['f']} Hz.",
          "  (높이를 키우면 170 Hz를 맞추는 사운드홀이 Ø150 이상으로 커져서 낮게 만들었습니다.)",
          f"- 모터 브리지(3030 × {BRIDGE})는 상판의 **진동하는 부분 안쪽**에만 놓이고(프레임 띠에 걸치지 않음), 상판 안쪽에서 M6 볼트 2개로 고정합니다. 안쪽에 3 mm 받침판을 붙여 얇은 상판이 갈라지지 않게 합니다.",
          f"- 거치대는 25° 경사. 울림통은 바닥의 고무발(Ø20 × {PAD})로 가로대에 얹히고, 바닥의 L앵글이 앞 가로대 뒷면에 걸려 앞으로 미끄러지지 않습니다.",
          "", "## 5. 조립 순서", "",
          "1. 프로파일과 판재를 재단합니다(도면 1, 2).",
          "2. 울림통 프레임: 링 2개를 평평한 바닥에서 짜고, 대각선 길이(583 mm)가 같은지 확인한 뒤 조입니다. 베이스 통은 기둥 C로 두 링을 잇고, 멜로디 통은 두 링을 바로 포개 일자 플레이트로 잇습니다(도면 3).",
          "3. 판재에 볼트 구멍을 뚫습니다. 판을 프레임에 대고 홈 위치를 표시해서 뚫으면 정확합니다(도면 4, 5).",
          "4. 바닥판 → 옆판 → 앞판·뒤판 순서로 프레임 바깥에 볼트 고정. 맞닿는 면에는 실리콘을 얇게 발라 공기가 새지 않게 합니다.",
          "5. 상판에 받침판을 본드로 붙이고, 브리지를 고정한 다음 모터를 답니다. 모터 선은 사운드홀로 빼냅니다.",
          "6. 상판을 프레임 위에 올려 24개 볼트를 대각선 순서로 고르게 조입니다. 상판과 프레임 사이에는 고무나 스펀지를 넣지 않습니다.",
          "7. 거치대를 조립하고 선반(W6)에 전자부를 올립니다(도면 6).",
          "8. 울림통 바닥에 고무발과 걸림 L앵글을 달고 거치대에 올립니다. L앵글은 앞 가로대 뒷면에 닿는 위치에서 고정합니다.",
          "9. 데모곡을 틀고 덜컹거리는 곳(볼트 풀림, 선이 판에 닿음)을 찾아 잡습니다([../acoustic-design.md](../acoustic-design.md)의 점검 목록).", ""]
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
    ap.add_argument("--stock", type=int, default=2000, help="프로파일 막대 길이 mm (기본 2000)")
    ap.add_argument("--list", action="store_true", help="재단 목록과 막대 배치만 출력")
    a = ap.parse_args()
    if a.list:
        print("3030 재단 목록")
        plist = profile_list(a.stock)
        for k, L, q, name, note in plist:
            print(f"  {k}  {L:5d} mm × {q:2d}   {name} {note}")
        print(f"  총 {sum(L * q for _, L, q, *_ in plist) / 1000:.2f} m")
        plan = cut_plan(a.stock)
        if plan is None:
            print(f"{a.stock} mm 막대로는 {CROSS} mm를 자를 수 없습니다.")
        else:
            print(f"\n{a.stock} mm 막대 {len(plan)}개:")
            for i, b in enumerate(plan, 1):
                print(f"  {i}: " + " + ".join(f"{k}{L}" for k, L in b["parts"]) + f"  (남음 {a.stock - b['used']})")
        print("\n판재")
        for k, w, h, t, q, name, _ in WOOD:
            print(f"  {k}  {w} × {h} × {t} mm × {q}   {name}")
        print("\n하드웨어")
        for name, q, note in hardware():
            print(f"  {q:4d}  {name}  — {note}")
        return
    sheets = build(a.stock)
    body = "\n".join(f'<div class="sheet">{s.svg()}</div>' for s in sheets)
    with open(os.path.join(OUT, "drawings.html"), "w", encoding="utf-8") as fp:
        fp.write(PAGE.format(body=body))
    readme(a.stock)
    print(f"drawings.html, README.md 생성 ({len(sheets)}장, 막대 {a.stock} mm 기준)")
    print("PDF: drawings.html 을 브라우저로 열어 A3 가로로 인쇄하거나 PDF로 저장")


if __name__ == "__main__":
    main()
