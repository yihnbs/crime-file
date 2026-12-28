"""브릿지페이 사무실, 밤 (상장 D-3). 320x180, 화면에서는 4배.
아늑한 노란 스탠드 + 차가운 모니터/도시 불빛 대비.
python3 office.py  ->  out/office_bg.png, out/office_fg.png, out/preview_office.png
"""
import os, sys, random
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'art_scripts'))
from px import Canvas, hx  # noqa: E402

random.seed(11)
W, H = 320, 180
OUT = os.path.join(os.path.dirname(__file__), 'out')
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- palette
O = '#14111c'                     # outline
CARPET = ('#39405a', '#424a66', '#2e3449', '#343b53')
WALL = ('#4a4b63', '#5a5b75', '#3a3a52')
WOOD = ('#9a6b4b', '#b9865f', '#6e4636')      # desk top
WOODF = ('#6e4a3a', '#875c47', '#4f3329')     # desk front
METAL = ('#7b8196', '#9aa0b4', '#565a6e')
DARK = ('#262636', '#34344a', '#1a1a26')
CHAIR = ('#2f3a55', '#41507a', '#1f2740')
LEAF = ('#4f8a5a', '#74ad6b', '#2c5550')
POT = ('#b0654a', '#cd8460', '#7d4235')
GOLD = ('#e7b64c', '#ffe08a', '#a8742c')
PAPER = ('#ece6d8', '#fbf7ee', '#c3b8a2')
SCREEN = ('#3f9fd0', '#8fe0ff', '#2a6d9a')

bg = Canvas(W, H)
fg = Canvas(W, H)


def box(c, x0, y0, x1, y1, ramp, outline=True, sw=1):
    base, light, shade = ramp
    c.shaded(c.rect(x0, y0, x1, y1), base, light, shade, shade_w=sw)
    if outline:
        for x in range(x0 - 1, x1 + 2):
            c.px(x, y0 - 1, O); c.px(x, y1 + 1, O)
        for y in range(y0, y1 + 1):
            c.px(x0 - 1, y, O); c.px(x1 + 1, y, O)


FONT = {  # 3x5
    'D': ['110', '101', '101', '101', '110'], '-': ['000', '000', '111', '000', '000'],
    '3': ['111', '001', '011', '001', '111'], 'I': ['111', '010', '010', '010', '111'],
    'P': ['110', '101', '110', '100', '100'], 'O': ['010', '101', '101', '101', '010'],
    '!': ['010', '010', '010', '000', '010'], 'B': ['110', '101', '110', '101', '110'],
    'R': ['110', '101', '110', '101', '101'], 'G': ['011', '100', '101', '101', '011'],
    'E': ['111', '100', '110', '100', '111'], 'Y': ['101', '101', '010', '010', '010'],
    'A': ['010', '101', '111', '101', '101'], ' ': ['000'] * 5,
}


def text(c, s, x, y, col):
    for ch in s:
        for j, row in enumerate(FONT[ch]):
            for i, b in enumerate(row):
                if b == '1':
                    c.px(x + i, y + j, col)
        x += 4


# ================================================================ FLOOR: carpet tiles
FY = 56
for y in range(FY, H):
    for x in range(W):
        tx, ty = x // 16, (y - FY) // 16
        base = CARPET[0] if (tx + ty) % 2 == 0 else CARPET[3]
        c = hx(base)
        if (y - FY) % 16 == 0 or x % 16 == 0:
            c = hx(CARPET[2])
        elif (x * 7 + y * 13) % 29 == 0:
            c = hx(CARPET[1])
        bg.a[y, x] = c

# ================================================================ BACK WALL
for y in range(0, FY):
    for x in range(W):
        bg.a[y, x] = hx(WALL[0])
bg.fill(bg.rect(0, 50, W - 1, 55), WALL[2])          # baseboard
bg.fill(bg.rect(0, 50, W - 1, 50), WALL[1])
bg.fill(bg.rect(0, 56, W - 1, 57), '#262a3b')        # contact shadow

# ---------------- big windows: night city
WX0, WX1, WY0, WY1 = 4, 125, 4, 44
for y in range(WY0, WY1 + 1):
    t = (y - WY0) / (WY1 - WY0)
    col = [int(a + (b - a) * t) for a, b in zip((0x12, 0x15, 0x2e), (0x3b, 0x2c, 0x5c))]
    bg.a[y, WX0:WX1 + 1] = (*col, 255)
for _ in range(18):                                    # stars
    bg.px(random.randint(WX0, WX1), random.randint(WY0, WY0 + 14), '#c9d3ff')
# far skyline
x = WX0
while x <= WX1:
    w = random.randint(5, 10); h = random.randint(8, 18)
    bg.fill(bg.rect(x, WY1 - h, min(WX1, x + w), WY1), '#232543')
    x += w + 1
# tower
bg.fill(bg.rect(96, 14, 97, 44), '#2b2c4e'); bg.fill(bg.rect(94, 20, 99, 22), '#2b2c4e')
bg.px(96, 12, '#ff5a5a'); bg.px(96, 13, '#ff5a5a'); bg.px(97, 13, '#a83a4a')
# near buildings with lit windows
x = WX0
while x <= WX1:
    w = random.randint(9, 16); h = random.randint(10, 26)
    top = WY1 - h
    bg.fill(bg.rect(x, top, min(WX1, x + w), WY1), '#1a1b33')
    bg.fill(bg.rect(x, top, min(WX1, x + w), top), '#2e2f55')
    for yy in range(top + 3, WY1 - 1, 3):
        for xx in range(x + 2, min(WX1, x + w) - 1, 3):
            r = random.random()
            if r < 0.22:
                bg.px(xx, yy, '#f3c86f')
            elif r < 0.30:
                bg.px(xx, yy, '#8fd4ff')
    x += w + 2
# mullions + frame
for mx in range(WX0, WX1 + 2, 30):
    bg.fill(bg.rect(mx - 1, WY0 - 1, mx, WY1 + 1), '#23233a')
bg.fill(bg.rect(WX0 - 1, WY0 - 2, WX1 + 1, WY0 - 1), '#23233a')
bg.fill(bg.rect(WX0 - 2, WY1 + 1, WX1 + 2, WY1 + 3), '#6c6f88')  # sill
bg.fill(bg.rect(WX0 - 2, WY1 + 4, WX1 + 2, WY1 + 4), O)
# glass sheen
for k in range(0, 8):
    for mx in (12, 42, 72, 102):
        bg.px(mx + k, WY0 + 2 + k, '#5b5d8f') if k % 2 == 0 else None

# ---------------- whiteboard with chart + D-3
box(bg, 135, 7, 189, 38, ('#e7e8ee', '#f7f8fb', '#b9bccb'))
bg.fill(bg.rect(135, 39, 189, 40), METAL[2])
chart = [(139, 33), (144, 31), (149, 32), (154, 27), (159, 28), (164, 22), (169, 23), (174, 15), (180, 11)]
for (x0, y0), (x1, y1) in zip(chart, chart[1:]):
    n = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(n + 1):
        bg.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), '#d9474d')
bg.pxs([(178, 10), (179, 10), (180, 10), (180, 11), (180, 12)], '#d9474d')
text(bg, 'D-3', 139, 10, '#2c5fb0')
text(bg, 'IPO!', 139, 17, '#d9474d')
for sx, sy, col in [(181, 28, '#ffd76e'), (176, 31, '#8fe39a'), (184, 33, '#ff9fb7')]:
    bg.fill(bg.rect(sx, sy, sx + 3, sy + 3), col)

# ---------------- wall clock 23:40
cx, cy = 199, 15
bg.shaded(bg.ell(cx - 6, cy - 6, cx + 6, cy + 6), '#f1efe8', None, '#c3c0b5')
ring = bg.ell(cx - 7, cy - 7, cx + 7, cy + 7) & ~bg.ell(cx - 6, cy - 6, cx + 6, cy + 6)
bg.fill(ring, O)
bg.pxs([(cx, cy), (cx - 1, cy), (cx - 2, cy - 1), (cx - 3, cy - 1)], O)          # hour ~11
bg.pxs([(cx, cy), (cx - 1, cy + 1), (cx - 2, cy + 2), (cx - 3, cy + 3), (cx - 3, cy + 4)], '#d9474d')  # minute 40
for tx, ty in [(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)]:
    bg.px(tx, ty, '#6b6a72')

# ---------------- CFO glass office (top-right)
RX0, RX1, RY1 = 210, 319, 92
# its back wall: window with half-closed blinds
for y in range(4, 45):
    t = (y - 4) / 40
    col = [int(a + (b - a) * t) for a, b in zip((0x12, 0x15, 0x2e), (0x33, 0x28, 0x54))]
    bg.a[y, 216:316] = (*col, 255)
for xx in range(216, 316, 7):
    hh = random.randint(6, 18)
    bg.fill(bg.rect(xx, 44 - hh, xx + 5, 44), '#1a1b33')
    for yy in range(44 - hh + 2, 44, 3):
        if random.random() < 0.3:
            bg.px(xx + 2, yy, '#f3c86f')
for yy in range(4, 27, 2):                              # blinds
    bg.fill(bg.rect(216, yy, 315, yy), '#8d8fa6' if yy % 4 == 0 else '#6e7089')
bg.fill(bg.rect(216, 27, 315, 28), '#55576e')
bg.fill(bg.rect(214, 45, 317, 47), '#6c6f88'); bg.fill(bg.rect(214, 48, 317, 48), O)
# room floor: darker wood
for y in range(FY, RY1 - 10):
    for x in range(RX0 + 2, RX1):
        c = (0x4a, 0x35, 0x33) if ((x // 24 + (y - FY) // 6) % 2) else (0x43, 0x30, 0x30)
        if (y - FY) % 6 == 0:
            c = (0x33, 0x25, 0x27)
        bg.a[y, x] = (*c, 255)
# executive desk + chair (tipped) + crystal trophy on floor
box(bg, 238, 60, 296, 68, ('#5a3a2e', '#74503f', '#3f271f'))
box(bg, 240, 69, 294, 74, ('#3f271f', '#4f3328', '#2c1b16'))
box(bg, 262, 56, 272, 59, DARK)                         # closed laptop
bg.fill(bg.rect(263, 56, 271, 56), '#55576e')
bg.shaded(bg.rect(282, 55, 286, 59), PAPER[0], PAPER[1], PAPER[2])  # papers
# chair knocked over, lying on its side
box(bg, 299, 62, 309, 66, CHAIR)
box(bg, 305, 67, 307, 75, METAL)
bg.pxs([(302, 76), (304, 76), (308, 76), (310, 76)], METAL[2])
# trophy on the floor
tr = bg.poly([(250, 78), (256, 76), (257, 79), (251, 81)])
bg.fill(tr, '#a9d6ee'); bg.pxs([(252, 78), (253, 77)], '#ffffff'); bg.pxs([(251, 80), (256, 78)], '#6d9fbf')
bg.pxs([(258, 74), (258, 76), (257, 75), (259, 75)], '#ffffff')  # glint
# glass front wall + side wall
for y in range(FY, RY1 + 1):
    for x in range(RX0, RX1 + 1):
        if y >= RY1 - 14 or x <= RX0 + 1:
            r, g, b, _ = bg.a[y, x].astype(int)
            bg.a[y, x] = (min(255, r // 2 + 45), min(255, g // 2 + 60), min(255, b // 2 + 85), 255)
bg.fill(bg.rect(RX0, RY1 - 15, RX1, RY1 - 15), '#9fb3d1')  # top rail
bg.fill(bg.rect(RX0, RY1, RX1, RY1), '#55657e')
bg.fill(bg.rect(RX0, RY1 + 1, RX1, RY1 + 1), O)
for gx in range(RX0, RX1 + 1, 22):
    bg.fill(bg.rect(gx, RY1 - 15, gx, RY1), '#55657e')
bg.fill(bg.rect(RX0, FY - 2, RX0 + 1, RY1), '#55657e')
for k in range(5):                                       # sheen
    for gx in (RX0 + 6, RX0 + 50, RX0 + 72):
        bg.px(gx + k + 3, RY1 - 13 + k * 2, '#d6e4f5'); bg.px(gx + k + 4, RY1 - 13 + k * 2, '#b8cbe4')
# door ajar (dark gap)
DX = 254
bg.fill(bg.rect(DX, RY1 - 15, DX + 16, RY1), '#12121c')
bg.fill(bg.rect(DX + 17, RY1 - 15, DX + 18, RY1), '#9fb3d1')
bg.fill(bg.rect(DX - 1, RY1 - 15, DX - 1, RY1), '#55657e')
bg.fill(bg.rect(DX + 13, RY1 - 8, DX + 14, RY1 - 7), GOLD[0])  # handle
# name plate
bg.fill(bg.rect(DX + 21, RY1 - 8, DX + 31, RY1 - 5), GOLD[0]); bg.fill(bg.rect(DX + 22, RY1 - 7, DX + 30, RY1 - 6), GOLD[2])
# police tape across the door
for i in range(0, 26):
    x = DX - 4 + i; y = RY1 - 12 + (i * 8) // 26
    col = '#f2cf3a' if (i // 3) % 2 == 0 else '#1e1a14'
    bg.px(x, y, col); bg.px(x, y + 1, col)

# ---------------- IPO balloons (one sagging)
def balloon(c, x, y, ramp, r=4):
    c.shaded(c.ell(x - r, y - r - 1, x + r, y + r), ramp[0], ramp[1], ramp[2])
    c.px(x - 2, y - 3, '#ffffff')
    c.px(x, y + r + 1, ramp[2])


for (bx, by, ramp, sag) in [(206, 42, GOLD, 0), (198, 50, ('#f0ecf6', '#ffffff', '#b9b2c9'), 0), (213, 60, GOLD, 1)]:
    sx = 206
    for yy in range(by + 5, 68):                             # strings into the plant
        bg.px(int(bx + (sx - bx) * (yy - by) / (68 - by)), yy, '#c8c4d2')
    balloon(bg, bx, by, ramp, 4 if not sag else 3)

# ================================================================ FURNITURE
def chair(c, x, y, facing='up'):
    box(c, x, y, x + 9, y + 4, CHAIR)                     # back
    box(c, x + 1, y + 5, x + 8, y + 9, (CHAIR[2], CHAIR[0], '#161c30'))
    c.pxs([(x + 1, y + 11), (x + 4, y + 12), (x + 8, y + 11)], METAL[2])


def monitor_front(c, x, y, kind):
    box(c, x, y, x + 15, y + 9, DARK)
    c.fill(c.rect(x + 1, y + 1, x + 14, y + 8), SCREEN[2])
    if kind == 'chart':
        c.fill(c.rect(x + 1, y + 1, x + 14, y + 8), '#132235')
        heights = [3, 4, 2, 5, 4, 6, 5, 3]
        for i, hgt in enumerate(heights):
            col = '#5fd17a' if i % 3 else '#e0565b'
            c.fill(c.rect(x + 2 + i * 2 - (i // 7), y + 8 - hgt, x + 2 + i * 2 - (i // 7), y + 7), col)
    elif kind == 'code':
        c.fill(c.rect(x + 1, y + 1, x + 14, y + 8), '#141826')
        for j in range(4):
            ln = random.randint(4, 11)
            c.fill(c.rect(x + 2 + (j % 2) * 2, y + 2 + j * 2, x + 2 + ln, y + 2 + j * 2), ['#8fe0ff', '#ffd76e', '#c79bff', '#8fe39a'][j])
    elif kind == 'sheet':
        c.fill(c.rect(x + 1, y + 1, x + 14, y + 8), '#e8f2f0')
        for j in range(1, 8, 2):
            c.fill(c.rect(x + 1, y + j, x + 14, y + j), '#9cc7bd')
        for i in range(4, 14, 4):
            c.fill(c.rect(x + i, y + 1, x + i, y + 8), '#9cc7bd')
        c.fill(c.rect(x + 5, y + 4, x + 7, y + 4), '#e0565b')
    elif kind == 'off':
        c.fill(c.rect(x + 1, y + 1, x + 14, y + 8), '#151622')
        c.px(x + 3, y + 2, '#2c2e44')
    c.fill(c.rect(x + 6, y + 10, x + 9, y + 11), METAL[2])


def monitor_back(c, x, y):
    box(c, x, y, x + 15, y + 6, DARK)
    c.fill(c.rect(x + 6, y + 7, x + 9, y + 8), METAL[2])


def mug(c, x, y, col):
    c.shaded(c.rect(x, y, x + 2, y + 3), col, None, '#00000000' if False else col)
    c.px(x + 3, y + 1, col); c.px(x + 1, y, '#3a2418')


# ---- desk island: back row (monitors face us) + front row (monitors face away)
IX0, IX1 = 52, 180
# back row chairs (behind desks)
for i, x in enumerate(range(IX0 + 9, IX1, 32)):
    chair(bg, x, 70)
box(bg, IX0, 82, IX1, 97, WOOD)                       # back row desk top
box(bg, IX0, 98, IX1, 117, WOOD)                      # front row desk top
bg.fill(bg.rect(IX0, 97, IX1, 98), WOOD[2])           # seam
bg.fill(bg.rect(IX0 + 2, 99, IX1 - 2, 99), '#8a5d41')
for x in range(IX0 + 32, IX1, 32):                    # partitions
    bg.fill(bg.rect(x, 82, x, 117), WOOD[2])
# back row monitors (we see screens)
for i, (x, kind) in enumerate(zip(range(IX0 + 8, IX1, 32), ['sheet', 'chart', 'code', 'off'])):
    monitor_front(bg, x, 84, kind)
    bg.fill(bg.rect(x + 1, 95, x + 13, 96), '#d8d4cc')   # keyboard
    bg.fill(bg.rect(x + 1, 95, x + 13, 95), '#efece6')
# front row monitors (backs) + desk clutter
for x in range(IX0 + 8, IX1, 32):
    monitor_back(bg, x, 101)
    bg.fill(bg.rect(x + 1, 111, x + 13, 112), '#d8d4cc')
# paper stacks, mugs, sticky notes
for (px_, py_) in [(IX0 + 3, 86), (IX0 + 100, 87), (IX0 + 118, 104), (IX0 + 3, 104)]:
    for k in range(3):
        bg.shaded(bg.rect(px_, py_ - k, px_ + 5, py_ + 3 - k), PAPER[0], PAPER[1], PAPER[2])
mug(bg, IX0 + 27, 92, '#e8e4dc'); mug(bg, IX0 + 90, 112, '#d9474d'); mug(bg, IX0 + 58, 108, '#3f9fd0')
bg.fill(bg.rect(IX0 + 21, 84, IX0 + 23, 86), '#ffd76e')   # sticky on monitor
bg.fill(bg.rect(IX0 + 53, 85, IX0 + 55, 87), '#ff9fb7')
# cup ramen + desk lamp on Sua's desk (front-left)
LAMP = (IX0 + 26, 103)
bg.shaded(bg.rect(IX0 + 18, 110, IX0 + 22, 114), '#f4efe4', None, '#cbbfa6'); bg.fill(bg.rect(IX0 + 18, 110, IX0 + 22, 110), '#d9474d')
bg.fill(bg.rect(LAMP[0], LAMP[1], LAMP[0], LAMP[1] + 9), '#3a3046')
bg.shaded(bg.poly([(LAMP[0] - 4, LAMP[1] - 3), (LAMP[0] + 3, LAMP[1] - 3), (LAMP[0] + 4, LAMP[1] + 1), (LAMP[0] - 5, LAMP[1] + 1)]),
          '#f2c46d', '#ffe6a6', '#c38f3e')
bg.fill(bg.rect(LAMP[0] - 2, LAMP[1] + 10, LAMP[0] + 2, LAMP[1] + 10), '#3a3046')
# front row chairs (pushed out, one rotated)
for i, x in enumerate(range(IX0 + 9, IX1, 32)):
    chair(bg, x + (3 if i == 2 else 0), 121 + (2 if i == 1 else 0))

# ---------------- left wall: copier + coffee corner + water cooler
box(bg, 6, 60, 32, 80, ('#cfd2dc', '#eceef4', '#9a9eb0'))
bg.fill(bg.rect(8, 60, 30, 63), '#5b5f73'); bg.fill(bg.rect(9, 61, 29, 62), '#3a3d4f')
bg.fill(bg.rect(26, 66, 29, 67), '#1e2230'); bg.px(27, 66, '#5cff9e')
bg.fill(bg.rect(9, 72, 29, 72), '#9a9eb0'); bg.fill(bg.rect(9, 76, 29, 76), '#9a9eb0')
box(bg, 38, 64, 46, 80, ('#e8ecf3', '#ffffff', '#b3bacb'))            # water cooler
bg.shaded(bg.ell(37, 54, 47, 65), '#8fd0f0', '#c9f0ff', '#4f9cc8'); bg.px(40, 57, '#ffffff')
bg.px(41, 70, '#e0565b'); bg.px(43, 70, '#3f9fd0')

# ---------------- lounge bottom-left: sofa + monstera + coffee table
box(bg, 10, 144, 56, 150, ('#b4744f', '#cf9068', '#86513a'))   # sofa back
box(bg, 10, 151, 56, 163, ('#c9845a', '#e2a177', '#975a3e'))
box(bg, 6, 146, 11, 165, ('#a8684a', '#c4825f', '#7a4734'))
box(bg, 55, 146, 60, 165, ('#a8684a', '#c4825f', '#7a4734'))
bg.fill(bg.rect(33, 151, 33, 162), '#975a3e')
box(bg, 18, 168, 48, 174, WOOD)                                  # table
bg.fill(bg.rect(22, 169, 26, 171), '#e8e4dc')                    # magazine
text(bg, 'BRIDGE', 22, 175, '#00000000') if False else None


def plant(c, x, y, big=False):
    c.shaded(c.rect(x + 2, y + 15, x + 12, y + 24), POT[0], POT[1], POT[2])
    c.fill(c.rect(x + 1, y + 14, x + 13, y + 15), POT[2])
    leaves = [(x + 7, y + 5, 6), (x + 2, y + 9, 5), (x + 12, y + 9, 5), (x + 7, y + 11, 5)]
    if big:
        leaves += [(x - 1, y + 3, 4), (x + 15, y + 3, 4), (x + 7, y - 1, 5)]
    for (lx, ly, r) in leaves:
        c.shaded(c.ell(lx - r, ly - r, lx + r, ly + r), LEAF[0], LEAF[1], LEAF[2])
        c.px(lx, ly - r + 1, LEAF[2]); c.px(lx, ly - r + 2, LEAF[2])   # monstera split


plant(bg, 62, 138, big=True)
plant(bg, 190, 56)

# ---------------- right side: filing cabinets + IPO boxes
for k, x in enumerate((214, 228)):
    box(bg, x, 106, x + 11, 132, METAL)
    for yy in (113, 121, 129):
        bg.fill(bg.rect(x + 1, yy, x + 10, yy), METAL[2])
        bg.fill(bg.rect(x + 4, yy - 4, x + 7, yy - 4), '#3a3d4f')
for (bx, by) in [(248, 120), (262, 122), (255, 112)]:
    box(bg, bx, by, bx + 12, by + 9, ('#c99a62', '#e0b47c', '#94683d'))
    bg.fill(bg.rect(bx + 5, by, bx + 7, by + 9), '#e7d6b0')
# server-room door on the right edge with blinking LED panel
box(bg, 286, 104, 312, 140, ('#4b4f66', '#5d6280', '#363a4e'))
bg.fill(bg.rect(306, 120, 308, 124), '#2b2f40')
for i, yy in enumerate(range(108, 118, 3)):
    bg.px(290 + i * 2, yy, ['#5cff9e', '#ff5a5a', '#5cff9e', '#ffd76e'][i])
box(bg, 288, 98, 310, 102, ('#2a2f3e', '#343a4c', '#1e2230'), outline=False)
text(bg, 'IP', 292, 98, '#2a2f3e')  # placeholder ink, overwritten below
bg.fill(bg.rect(289, 99, 309, 101), '#1b6a4a'); bg.fill(bg.rect(291, 100, 307, 100), '#5cff9e')   # green EXIT-like sign

# ---------------- entrance gate (bottom center) with card reader
for gx in (132, 176):
    box(bg, gx, 160, gx + 5, 176, METAL)
    bg.fill(bg.rect(gx + 1, 161, gx + 4, 162), '#1e2230')
    bg.px(gx + 2, 161, '#ff5a5a')
bg.fill(bg.rect(138, 165, 175, 166), '#7fb6d9')       # glass flap
bg.fill(bg.rect(150, 176, 160, 179), '#5a5f78')

# ================================================================ FOREGROUND (over sprites)
# front edge of the desk island and plant pots, so characters can stand behind
box(fg, IX0, 118, IX1, 120, WOODF, outline=True)
for x in range(IX0 + 32, IX1, 32):
    fg.fill(fg.rect(x, 118, x, 120), WOODF[2])
# glass wall rail in front of CFO room
fg.fill(fg.rect(RX0, RY1 - 15, RX1, RY1 - 15), '#9fb3d1')

# ================================================================ LIGHTING
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def blob(cx, cy, r, sx=1.0, sy=1.0):
    return np.exp(-(((xx - cx) * sx) ** 2 + ((yy - cy) * sy) ** 2) / (2 * r ** 2))


warm = 1.05 * blob(LAMP[0], LAMP[1] + 6, 20, 1.0, 1.3)
screens = sum(0.5 * blob(x + 8, 98, 11, 1.0, 1.4) for x, k in zip(range(IX0 + 8, IX1, 32), ['sheet', 'chart', 'code', 'off']) if k != 'off')
screens = screens + 0.25 * blob(28, 66, 9)           # copier LED
city = 0.35 * blob(64, 30, 55, 0.7, 1.4) * (yy < 56)
# moonlight shafts: window panes projected onto the floor (with mullion shadows)
shaft = np.zeros((H, W), np.float32)
for i, cx_ in enumerate(range(WX0 + 15, WX1, 30)):   # soft pools of city light under each pane
    shaft += 0.42 * blob(cx_ + 14, 66, 13, 0.75, 1.5)
shaft *= (yy >= FY)
exit_g = 0.35 * blob(299, 100, 12)
room_dark = ((xx >= RX0) & (yy < RY1 - 14) & (yy >= FY)).astype(np.float32)
vig = 1 - 0.55 * (((xx - W / 2) / (W / 2)) ** 2 * 0.6 + ((yy - H / 2) / (H / 2)) ** 2 * 0.9) / 1.5


def light(c):
    a = c.a[:, :, :3].astype(np.float32) / 255.0
    # night ambient (cool, dim)
    amb = np.array([0.50, 0.55, 0.78], np.float32)
    out = a * amb
    out *= (1 - 0.35 * room_dark)[..., None]
    # add lights (multiplicative tint on surface albedo + small additive glow)
    for L, tint, glow in [(warm, (1.25, 0.95, 0.55), (0.20, 0.13, 0.03)),
                          (screens, (0.45, 0.85, 1.15), (0.02, 0.07, 0.10)),
                          (shaft, (0.55, 0.65, 1.0), (0.04, 0.05, 0.09)),
                          (city, (0.35, 0.30, 0.55), (0.0, 0.0, 0.03)),
                          (exit_g, (0.2, 0.9, 0.5), (0.0, 0.05, 0.02))]:
        out += a * L[..., None] * np.array(tint, np.float32) + L[..., None] * np.array(glow, np.float32)
    out *= vig[..., None]
    c.a[:, :, :3] = np.clip(out * 255, 0, 255).astype(np.uint8)


light(bg); light(fg)
# emissive pixels stay bright after lighting (screens, LEDs, city windows, lamp shade)
def emissive(c, src, cond):
    m = cond(src)
    c.a[m] = src[m]


raw = bg.a.copy()
bg_pre = Canvas(W, H)  # nothing; emissives re-drawn below for clarity
for x, kind in zip(range(IX0 + 8, IX1, 32), ['sheet', 'chart', 'code', 'off']):
    if kind != 'off':
        tmp = Canvas(W, H); monitor_front(tmp, x, 84, kind)
        m = tmp.a[:, :, 3] > 0
        inner = np.zeros_like(m); inner[85:93, x + 1:x + 15] = True
        bg.a[m & inner] = tmp.a[m & inner]
lamp_tmp = Canvas(W, H)
lamp_tmp.shaded(lamp_tmp.poly([(LAMP[0] - 4, LAMP[1] - 3), (LAMP[0] + 3, LAMP[1] - 3), (LAMP[0] + 4, LAMP[1] + 1), (LAMP[0] - 5, LAMP[1] + 1)]),
                '#f2c46d', '#ffe6a6', '#c38f3e')
m = lamp_tmp.a[:, :, 3] > 0; bg.a[m] = lamp_tmp.a[m]
for (x, y, col) in [(27, 66, '#5cff9e'), (96, 12, '#ff5a5a'), (96, 13, '#ff5a5a'), (133 + 1, 161, '#ff5a5a'), (178, 161, '#ff5a5a')]:
    bg.px(x, y, col)
for i, y in enumerate(range(108, 118, 3)):
    bg.px(290 + i * 2, y, ['#5cff9e', '#ff5a5a', '#5cff9e', '#ffd76e'][i])
bg.fill(bg.rect(291, 100, 307, 100), '#7dffb8')
bg.pxs([(258, 74), (258, 76), (257, 75), (259, 75)], '#ffffff')  # trophy glint keeps glowing

bg.save(f'{OUT}/office_bg.png'); fg.save(f'{OUT}/office_fg.png')


# ================================================================ detective sprite (16x24) for scale
def detective():
    c = Canvas(16, 24)
    COAT = ('#b8925e', '#d4ad76', '#8a6a42')
    HAIR = ('#2b2430', '#40364a', '#1a1520')
    SK = ('#f3c7a1', '#fbdcbd', '#d79c80')
    c.shaded(c.rect(4, 12, 11, 20), COAT[0], COAT[1], COAT[2])         # coat body
    c.fill(c.rect(7, 12, 8, 20), COAT[2])                              # coat opening
    c.fill(c.rect(7, 12, 8, 13), '#eeeae0')                            # shirt
    c.fill(c.rect(3, 13, 4, 19), COAT[2]); c.fill(c.rect(11, 13, 12, 19), COAT[2])  # arms
    c.fill(c.rect(3, 19, 4, 19), SK[2]); c.fill(c.rect(11, 19, 12, 19), SK[2])
    c.fill(c.rect(4, 17, 11, 17), '#6e5232')                           # belt
    c.fill(c.rect(5, 21, 6, 22), '#2a2a3a'); c.fill(c.rect(9, 21, 10, 22), '#2a2a3a')
    c.shaded(c.ell(3, 1, 12, 11), SK[0], SK[1], SK[2])                 # head
    cap = c.ell(2, 0, 13, 9) & c.rect(0, 0, 15, 5)
    c.shaded(cap, HAIR[0], HAIR[1], HAIR[2])
    c.fill(c.rect(3, 4, 4, 8), HAIR[0]); c.fill(c.rect(11, 4, 12, 7), HAIR[2])
    c.pxs([(6, 5), (9, 4), (10, 5)], HAIR[0])
    c.pxs([(5, 7), (5, 8), (10, 7), (10, 8)], '#2a1e24')               # eyes
    c.pxs([(4, 9), (11, 9)], '#ef9d93')
    c.outline(O)
    return c


det = detective()
det.save(f'{OUT}/spr_det.png')

# ================================================================ preview (with detective at the entrance)
comp = Image.open(f'{OUT}/office_bg.png').convert('RGBA')
sp = Image.open(f'{OUT}/spr_det.png')
# dim the sprite to match night light a bit
spa = np.array(sp).astype(np.float32); spa[:, :, :3] *= np.array([0.78, 0.80, 0.95]); sp = Image.fromarray(spa.clip(0, 255).astype(np.uint8))
comp.paste(sp, (148, 136), sp)
comp = Image.alpha_composite(comp, Image.open(f'{OUT}/office_fg.png'))
comp.resize((W * 4, H * 4), Image.NEAREST).save(f'{OUT}/preview_office.png')
print('ok')
