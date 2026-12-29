"""시안 B: 302호 병실을 2D 도트로 새로 그린다. 960×540 (맵 한 칸 = 도트 3개) → 인물 도트와 크기가 같다.
python ward_b.py [저장 폴더] -> ward_b_bg.png, ward_b_fg.png, ward_b_food.png

그리는 법: 픽셀마다 색이 아니라 (재질, 밝기 단계) 를 적는다. 빛과 그림자는 그 단계를 한두 칸 올리고 내리는 것뿐이라서
색은 늘 아래 표 안에 있고, 빛의 가장자리는 저절로 딱 끊긴다. 좌표는 전부 도트 단위(맵 칸 × 3)다.
가구 자리는 js/witness/places.js, 빛나는 테두리는 js/glow2d.js 와 맞췄다.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 960, 540
FY = 174                      # 벽과 바닥이 만나는 줄
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / 'game/frontend/assets'
FONT = Path(__file__).resolve().parent / 'fonts/Galmuri11.ttf'
RAMP = {                      # 재질마다 어두운 색 → 밝은 색. office3d/ward_a.js 와 같은 색표
    'wall': '2c3f4b 3f5a62 587a7c 7a9c97 a2bfb2 cfd0a0', 'floor': '2b3950 3d506a 546b82 70899b 93aab4 b9cbcc',
    'white': '4a5670 6b7a92 93a3b4 bccad0 e4ebe6 fffbea', 'teal': '1d2233 1d4250 2b6068 3f8580 6bac9c a2bfb2',
    'wood': '3f3040 6a4c4a 98735a c49d74 e8cb9a fffbea', 'rose': '3f3040 4f3350 81506c b6788a dfa8a6 fffbea',
    'red': '3f3040 6b2538 a83c44 dc6a52 e8cb9a fffbea', 'gold': '6a4c4a 98735a b8742f eaa943 ffe08a fffbea',
    'leaf': '1d2233 1f4a3c 38734a 6ea858 a2bfb2 cfd0a0', 'navy': '12141f 1d2233 26324e 38507a 546b82 70899b',
    'sky': '546b82 70899b 93a3b4 8fb4cc c4dde4 fffbea', 'beam': '1f4a3c 1f4a3c 38734a 63e6a0 63e6a0 fffbea', 'warm': '3f5a62 6a4c4a 98735a a5946c cfd0a0 ffe08a',
}
NAMES = list(RAMP)
TABLE = np.array([[[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in RAMP[n].split()] for n in NAMES], np.uint8)
yy, xx = np.mgrid[0:H, 0:W]


class Art:
    def __init__(self):
        self.r = np.full((H, W), -1, np.int8)      # 재질 (-1 = 빈칸)
        self.l = np.zeros((H, W), np.int8)         # 밝기 단계 0~5
        self.lit = np.zeros((H, W), bool)          # 스스로 빛나는 곳: 빛 단계를 안 건드린다

    def put(self, m, ramp, lv, lit=False):
        self.r[m] = NAMES.index(ramp); self.l[m] = lv; self.lit[m] = lit

    def b(self, x, y, w, h, ramp, lv, lit=False):
        """네모 (왼쪽 위, 폭, 높이)"""
        x, y, w, h = map(int, (x, y, w, h)); s = (slice(max(0, y), max(0, y + h)), slice(max(0, x), max(0, x + w)))
        self.r[s] = NAMES.index(ramp); self.l[s] = lv; self.lit[s] = lit

    def poly(self, pts, ramp, lv, lit=False):
        im = Image.new('L', (W, H)); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1); self.put(np.array(im) > 0, ramp, lv, lit)

    def line(self, pts, ramp, lv, w=1, lit=False):
        im = Image.new('L', (W, H)); ImageDraw.Draw(im).line([tuple(p) for p in pts], fill=1, width=w); self.put(np.array(im) > 0, ramp, lv, lit)

    def ell(self, cx, cy, rx, ry, ramp, lv, lit=False):
        self.put(((xx - cx) / (rx + .3)) ** 2 + ((yy - cy) / (ry + .3)) ** 2 <= 1, ramp, lv, lit)

    def box(self, x, y, w, h, ramp, lv, edge=0):
        """판 하나: 1도트 외곽선(같은 재질의 어두운 색), 위와 왼쪽은 밝게, 아래와 오른쪽은 어둡게"""
        self.b(x, y, w, h, ramp, edge); self.b(x + 1, y + 1, w - 2, h - 2, ramp, lv)
        self.b(x + 1, y + 1, w - 2, 1, ramp, min(5, lv + 1)); self.b(x + 1, y + 1, 1, h - 2, ramp, min(5, lv + 1))
        self.b(x + w - 2, y + 2, 1, h - 3, ramp, max(0, lv - 1)); self.b(x + 2, y + h - 2, w - 3, 1, ramp, max(0, lv - 1))

    def ball(self, cx, cy, rx, ry, ramp, lv):
        self.ell(cx, cy, rx, ry, ramp, 0 if ramp != 'leaf' else 1); self.ell(cx, cy, rx - 1, ry - 1, ramp, lv - 1); self.ell(cx - 1, cy - 1, rx - 2, ry - 2, ramp, lv); self.ell(cx - rx * .35, cy - ry * .4, max(1, rx * .25), max(1, ry * .2), ramp, min(5, lv + 1))

    def shift(self, m, d):
        m = m & ~self.lit & (self.r >= 0); self.l[m] = np.clip(self.l[m] + d, 0, 5)

    def save(self, name):
        a = np.zeros((H, W, 4), np.uint8); m = self.r >= 0; a[m, :3] = TABLE[self.r[m], self.l[m]]; a[m, 3] = 255; Image.fromarray(a).save(OUT / f'{name}.png'); return a


def poly_mask(pts):
    im = Image.new('L', (W, H)); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1); return np.array(im) > 0


def soft(m, n=3):
    """넓은 빛의 가장자리 n 줄만 바둑판으로 성기게 (디더는 여기에만 쓴다)"""
    k = m.copy()
    for _ in range(n):
        k = k & np.roll(k, 1, 0) & np.roll(k, -1, 0) & np.roll(k, 1, 1) & np.roll(k, -1, 1)
    return k | (m & ((xx + yy) % 2 == 0))


# ---------------------------------------------------------------- 벽과 바닥
def room(c):
    c.b(0, 0, W, 104, 'wall', 2); c.b(0, 0, W, 10, 'wall', 1); c.b(0, 10, W, 1, 'wall', 3)
    c.b(0, 102, W, 1, 'wall', 1); c.b(0, 103, W, 6, 'wall', 3); c.b(0, 103, W, 1, 'wall', 4); c.b(0, 109, W, 1, 'wall', 0)            # 손잡이 띠
    c.b(0, 110, W, FY - 110, 'wall', 1)
    for x in range(24, W, 48):
        c.b(x, 114, 1, 46, 'wall', 0); c.b(x + 1, 114, 1, 46, 'wall', 2)
    c.b(0, 162, W, 12, 'wall', 0); c.b(0, 162, W, 1, 'wall', 2)                                                                        # 걸레받이
    for j, y in enumerate(range(FY, H, 36)):                                                                                             # 타일 48×36
        for i, x in enumerate(range(0, W, 48)):
            c.b(x, y, 48, 36, 'floor', 2); c.b(x, y + 35, 48, 1, 'floor', 1); c.b(x + 47, y, 1, 36, 'floor', 1); c.b(x + 2, y + 1, 9, 1, 'floor', 3); c.b(x + 1, y + 2, 1, 6, 'floor', 3)
            k = (i * 7 + j * 11) % 13                                                                                                   # 닳은 자국은 몇 장에만, 덩어리로
            if k == 0: c.b(x + 14, y + 20, 11, 1, 'floor', 1); c.b(x + 20, y + 21, 9, 1, 'floor', 1)
            if k == 5: c.b(x + 30, y + 26, 7, 1, 'floor', 1); c.b(x + 34, y + 27, 6, 1, 'floor', 1)
            if k == 9: c.b(x + 24, y + 12, 8, 1, 'floor', 3)
    c.b(0, FY, W, 5, 'floor', 1); c.b(0, FY, W, 1, 'floor', 0)
    for x, y, n, up in ((332, 128, 8, 0), (338, 134, 11, 0), (846, 118, 9, 1), (12, 140, 9, 0), (690, 126, 7, 1)):                       # 침대와 휠체어에 긁힌 자국
        for i in range(n): c.b(x + i * 2, y + (i // 3) * (-1 if up else 1), 2, 1, 'wall', 3 if i % 5 else 2)
    for x, y in ((40, 60), (826, 74)):                                                                                                   # 칠이 벗겨진 자리
        c.b(x, y, 9, 3, 'wall', 1); c.b(x + 2, y + 3, 5, 1, 'wall', 1); c.b(x, y + 3, 2, 1, 'wall', 3)


def curtain(c, x, y, w, h, tie):
    for j in range(h):
        pinch = max(0, 1 - abs(j - tie) / (h * .34)); half = w / 2 * (1 - .3 * pinch); m = x + w / 2; a, b = int(m - half), int(m + half)
        c.b(a, y + j, b - a, 1, 'wall', 3); n = max(2, w // 7)
        for i in range(n):
            u = int(a + (i + .55) * (b - a) / n); c.b(u, y + j, 2, 1, 'wall', 2); c.b(u + 2, y + j, 1, 1, 'wall', 1); c.b(u + 3, y + j, 1, 1, 'wall', 4)
        c.b(a, y + j, 1, 1, 'wall', 0); c.b(b, y + j, 1, 1, 'wall', 0)
    c.b(x + w * .16, y + tie - 2, w * .7, 5, 'wood', 3); c.b(x + w * .16, y + tie - 2, w * .7, 1, 'wood', 4); c.b(x + w * .16, y + tie + 3, w * .7, 1, 'wood', 1); c.b(x, y + h, w + 1, 1, 'wall', 0)


def window(c):
    x0, y0, x1, y1 = 354, 15, 590, 134
    c.box(x0, y0, x1 - x0, y1 - y0, 'white', 3); X, Y, w, h = x0 + 7, y0 + 7, x1 - x0 - 14, y1 - y0 - 12
    c.b(X, Y, w, h, 'sky', 4, True); c.b(X, Y, w, 26, 'sky', 3, True)
    for x, ww, d in ((X, 34, 5), (X + 52, 40, 4), (X + 110, 30, 6), (X + 160, 46, 4)): c.b(x, Y + 26, ww, d, 'sky', 3, True)             # 비구름 밑동
    for x, ww, hh in ((0, 30, 50), (34, 24, 34), (62, 38, 62), (106, 22, 42), (134, 32, 54), (170, 24, 36), (196, 26, 58)):               # 먼 건물
        c.b(X + x, Y + h - hh, ww, hh, 'floor', 4, True); c.b(X + x, Y + h - hh, ww, 1, 'floor', 5, True)
        for a in range(Y + h - hh + 5, Y + h - 5, 7):
            for q in range(X + x + 4, X + x + ww - 5, 7): c.b(q, a, 3, 3, 'floor', 3, True)
    for x, ww, hh in ((10, 34, 24), (78, 44, 30), (150, 28, 22), (182, 40, 28)):                                                          # 가까운 지붕
        c.b(X + x, Y + h - hh, ww, hh, 'floor', 3, True); c.b(X + x, Y + h - hh, ww, 1, 'floor', 4, True); c.b(X + x + 5, Y + h - hh - 5, 7, 5, 'floor', 3, True)
    for i in range(20):                                                                                                                   # 유리에 맺혀 흐르는 물방울
        a, q = X + 5 + (i * 47) % (w - 10), Y + 8 + (i * 29) % (h - 24); c.b(a, q, 1, 6 + i % 5, 'white', 5, True); c.b(a - 1, q + 6 + i % 5, 2, 2, 'white', 5, True)
    c.box(X + w // 2 - 4, y0 + 1, 8, y1 - y0 - 2, 'white', 3); c.box(X, Y + 44, w // 2 - 4, 5, 'white', 3); c.box(X + w // 2 + 4, Y + 44, w - w // 2 - 4, 5, 'white', 3)
    c.box(x0 - 12, y1 - 2, x1 - x0 + 24, 6, 'white', 5, 1); c.box(x0 - 12, y1 + 3, x1 - x0 + 24, 7, 'white', 3)                           # 창턱
    c.box(330, 9, 284, 5, 'white', 3); curtain(c, 334, 14, 24, 134, 88); curtain(c, 586, 14, 19, 134, 88)
    c.poly([(526, 116), (552, 116), (548, 133), (530, 133)], 'wood', 0); c.poly([(527, 117), (550, 117), (547, 132), (531, 132)], 'wood', 2); c.b(525, 114, 29, 4, 'wood', 0); c.b(526, 115, 27, 2, 'wood', 3); c.b(531, 119, 2, 11, 'wood', 3)
    for a, q, r1, r2, lv in ((528, 106, 10, 7, 2), (551, 106, 10, 7, 2), (539, 109, 11, 7, 2), (533, 94, 8, 8, 2), (547, 95, 8, 8, 3), (540, 87, 6, 7, 3)): c.ball(a, q, r1, r2, 'leaf', lv)


def panel(c, x, on):
    c.box(x, 42, 146, 49, 'white', 2); c.b(x + 5, 80, 136, 1, 'white', 1); c.b(x + 23, 47, 76, 12, 'white', 0)
    c.b(x + 24, 48, 74, 10, 'gold' if on else 'white', 4 if on else 1, on)
    if on: c.b(x + 24, 48, 74, 3, 'white', 5, True)
    for i, (r, lv) in enumerate((('red', 2), ('sky', 3), ('gold', 3))): c.box(x + 12 + i * 19, 66, 13, 10, r, lv)
    for q in (x + 88, x + 114): c.box(q, 64, 20, 14, 'white', 4); c.b(q + 6, 69, 2, 4, 'white', 0); c.b(q + 12, 69, 2, 4, 'white', 0)


def wall_things(c):
    for x in (6, 660): c.box(x, 20, 214 if x < 99 else 180, 4, 'white', 2)                                                                # 침대 커튼 봉
    curtain(c, 8, 23, 24, 140, 96); curtain(c, 812, 23, 22, 140, 96)
    panel(c, 78, True); panel(c, 666, False)
    # 거울과 세면대
    c.box(257, 26, 64, 76, 'white', 3); c.b(261, 30, 56, 68, 'white', 0); c.b(262, 31, 54, 66, 'sky', 3); c.poly([(262, 76), (315, 52), (315, 96), (262, 96)], 'floor', 3)
    c.poly([(270, 96), (300, 31), (309, 31), (279, 96)], 'sky', 4); c.poly([(284, 96), (314, 31), (315, 31), (315, 38), (288, 96)], 'white', 4)
    c.box(286, 146, 14, 28, 'white', 2); c.poly([(249, 124), (330, 124), (322, 149), (257, 149)], 'white', 0); c.poly([(250, 125), (329, 125), (321, 148), (258, 148)], 'white', 3); c.b(251, 125, 78, 3, 'white', 5); c.b(258, 129, 64, 9, 'white', 0); c.b(260, 131, 60, 6, 'white', 1); c.b(266, 134, 48, 2, 'white', 2); c.b(262, 145, 57, 3, 'white', 2)
    c.box(286, 108, 7, 19, 'white', 3); c.box(286, 108, 18, 6, 'white', 4); c.b(300, 114, 3, 4, 'white', 1)
    # 휴지통
    c.poly([(334, 160), (356, 160), (353, 184), (337, 184)], 'white', 0); c.poly([(335, 161), (355, 161), (352, 183), (338, 183)], 'white', 2); c.b(338, 164, 3, 18, 'white', 3); c.ell(345, 160, 11, 4, 'white', 0); c.ell(345, 160, 9, 2, 'navy', 0)
    # 사물함
    c.b(607, 34, 54, 152, 'navy', 0); c.b(608, 35, 52, 5, 'floor', 3); c.b(608, 35, 52, 1, 'floor', 4)
    for x in (609, 635):
        c.b(x, 41, 24, 138, 'navy', 3); c.b(x, 41, 24, 1, 'navy', 5); c.b(x, 41, 1, 138, 'navy', 4); c.b(x + 23, 41, 1, 138, 'navy', 1)
        for y in (49, 53, 57, 152, 156, 160): c.b(x + 5, y, 14, 2, 'navy', 1); c.b(x + 5, y + 2, 14, 1, 'navy', 4)
        c.box(x + 4, 66, 16, 11, 'white', 4); c.b(x + 7, 70, 9, 1, 'white', 0); c.b(x + 7, 73, 6, 1, 'white', 0)
    for x in (628, 638): c.b(x, 101, 3, 16, 'white', 4); c.b(x + 3, 102, 1, 16, 'navy', 0)
    c.b(608, 179, 52, 6, 'navy', 1); c.b(608, 179, 52, 1, 'navy', 3)
    # 문과 비상구 등
    c.box(846, 26, 96, 148, 'white', 2); c.box(852, 32, 84, 142, 'wood', 2, 0); c.b(853, 138, 82, 35, 'white', 1); c.b(853, 138, 82, 1, 'white', 3); c.b(853, 170, 82, 3, 'white', 0)
    c.b(870, 48, 28, 58, 'wood', 0); c.b(872, 50, 24, 54, 'sky', 4, True); c.b(872, 50, 24, 3, 'sky', 3, True); c.poly([(872, 92), (895, 64), (895, 78), (872, 103)], 'white', 5, True)
    c.b(916, 84, 8, 44, 'white', 0); c.b(917, 85, 5, 41, 'white', 4); c.b(917, 85, 2, 41, 'white', 5)
    for x, y, w in ((880, 146, 12), (888, 149, 8), (860, 132, 9)): c.b(x, y, w, 1, 'wood' if y < 138 else 'white', 1 if y < 138 else 2)
    c.box(866, 3, 58, 20, 'leaf', 2); G = {'E': '111 100 100 110 100 100 111', 'X': '101 101 101 010 101 101 101', 'I': '111 010 010 010 010 010 111', 'T': '111 010 010 010 010 010 010'}
    for i, ch in enumerate('EXIT'):
        for j, row in enumerate(G[ch].split()):
            for q, v in enumerate(row):
                if v == '1': c.b(874 + i * 11 + q * 3, 6 + j * 2, 3, 2, 'beam', 3, True)
    # 문 옆에 기대어 둔 젖은 우산과 떨어진 물
    c.ell(948, 183, 10, 4, 'floor', 1); c.b(942, 182, 9, 1, 'floor', 4); c.poly([(944, 126), (954, 126), (951, 178), (948, 178)], 'navy', 0); c.poly([(945, 127), (953, 127), (950, 174), (948, 174)], 'navy', 3); c.b(947, 129, 1, 34, 'navy', 5); c.b(950, 129, 1, 30, 'navy', 2); c.b(944, 138, 10, 2, 'navy', 1); c.b(947, 110, 3, 17, 'wood', 1); c.b(947, 110, 1, 17, 'wood', 3); c.b(947, 108, 10, 3, 'wood', 1); c.b(948, 108, 8, 1, 'wood', 3); c.b(955, 108, 2, 7, 'wood', 1)


# ---------------------------------------------------------------- 침대 둘
def bed(c, x, mine):
    y = 114; w = 120
    for q in (x + 3, x + w - 13): c.b(q, y + 196, 9, 8, 'navy', 0); c.b(q + 2, y + 197, 3, 3, 'navy', 3)
    c.box(x, y, w, 36, 'white', 3); c.box(x + 9, y + 9, w - 18, 14, 'white', 2, 1)                                                        # 머리판
    c.b(x + 2, y + 30, w - 4, 146, 'white', 0); c.b(x + 4, y + 30, w - 8, 145, 'white', 4); c.b(x + 4, y + 30, 2, 145, 'white', 5); c.b(x + w - 7, y + 30, 3, 145, 'white', 2); c.b(x + 4, y + 30, w - 8, 3, 'white', 2)
    X, Y = x + 4, y + 30; R = X + w - 9
    if mine:
        c.poly([(X + 17, Y + 9), (X + 92, Y + 4), (X + 96, Y + 31), (X + 20, Y + 37)], 'white', 1); c.poly([(X + 18, Y + 10), (X + 91, Y + 5), (X + 95, Y + 29), (X + 21, Y + 34)], 'white', 5)      # 비뚤어진 베개와 눌린 자국
        c.poly([(X + 22, Y + 31), (X + 94, Y + 26), (X + 95, Y + 29), (X + 21, Y + 34)], 'white', 3); c.ell(X + 57, Y + 18, 17, 7, 'white', 4); c.ell(X + 58, Y + 19, 13, 5, 'white', 3); c.b(X + 30, Y + 14, 7, 1, 'white', 3); c.b(X + 80, Y + 12, 6, 1, 'white', 3)
        for a, q, n in ((46, 50, 26), (38, 56, 18), (66, 62, 28), (50, 70, 16), (78, 76, 20), (30, 46, 10), (88, 52, 10)): c.b(X + a, Y + q, n, 1, 'white', 3); c.b(X + a + 3, Y + q + 1, n - 6, 1, 'white', 5)
        e = [(X, Y + 62), (X + 20, Y + 56), (X + 48, Y + 78), (X + 82, Y + 88), (R, Y + 104)]; lo = [(X, Y + 80), (X + 18, Y + 73), (X + 44, Y + 95), (X + 80, Y + 105), (R, Y + 121)]                  # 걷힌 이불: 안감이 뒤집혀 있다
        c.poly(e + [(R, Y + 146), (X, Y + 146)], 'teal', 3); c.poly(e + lo[::-1], 'teal', 4); c.line([(a, q - 1) for a, q in e], 'white', 1); c.line(e, 'teal', 5); c.line(lo, 'teal', 1); c.line([(a, q + 1) for a, q in lo], 'teal', 2)
        for a, q, b2, q2 in ((12, 84, 22, 140), (34, 94, 38, 144), (62, 108, 74, 144), (92, 118, 98, 145)): c.poly([(X + a, Y + q), (X + a + 7, Y + q + 5), (X + b2 + 5, Y + q2), (X + b2 - 2, Y + q2)], 'teal', 2); c.line([(X + a, Y + q), (X + b2 - 2, Y + q2)], 'teal', 1); c.line([(X + a + 8, Y + q + 6), (X + b2 + 6, Y + q2)], 'teal', 4)
    else:
        c.box(X + 17, Y + 6, 78, 29, 'white', 5, 1); c.b(X + 19, Y + 31, 74, 3, 'white', 3)
        for a in range(X + 25, X + 90, 13): c.b(a, Y + 17, 5, 5, 'rose', 4); c.b(a + 1, Y + 18, 3, 3, 'rose', 3); c.b(a + 2, Y + 19, 1, 1, 'gold', 4)
        top = Y + 48; c.b(X, top - 1, R - X + 1, 1, 'white', 1); s = 16
        for j, q in enumerate(range(top + 13, Y + 146, s)):                                                                                # 누비이불
            for i, a in enumerate(range(X, R, s)):
                ww, hh = min(s, R + 1 - a), min(s, Y + 146 - q); k = (i + j) % 3; c.b(a, q, ww, hh, 'wood' if k == 0 else 'rose', 4 if k == 0 else 3 if k == 1 else 2)
                if k == 0 and ww > 10 and hh > 10: c.b(a + 6, q + 4, 4, 8, 'rose', 3); c.b(a + 4, q + 6, 8, 4, 'rose', 3); c.b(a + 6, q + 6, 4, 4, 'gold', 3)
                if k == 1 and ww > 10 and hh > 10: c.b(a + 5, q + 5, 2, 2, 'rose', 4); c.b(a + 9, q + 9, 2, 2, 'rose', 4)
                c.b(a, q, ww, 1, 'rose', 1); c.b(a, q, 1, hh, 'rose', 1); c.b(a + 1, q + 1, ww - 1, 1, 'wood' if k == 0 else 'rose', 5 if k == 0 else 4 if k == 1 else 3)
        c.b(X, top, R - X + 1, 13, 'white', 5); c.b(X, top + 12, R - X + 1, 1, 'white', 2); c.b(X + 20, top + 5, 22, 1, 'white', 3); c.b(X + 66, top + 8, 26, 1, 'white', 3)
        c.poly([(X + 8, Y + 108), (X + 52, Y + 101), (X + 58, Y + 129), (X + 14, Y + 137)], 'teal', 0); c.poly([(X + 9, Y + 109), (X + 51, Y + 102), (X + 57, Y + 128), (X + 15, Y + 135)], 'teal', 3)   # 뜨개 숄
        for i in range(4): c.line([(X + 11 + i, Y + 114 + i * 6), (X + 52 + i, Y + 107 + i * 6)], 'teal', 4); c.line([(X + 11 + i, Y + 116 + i * 6), (X + 52 + i, Y + 109 + i * 6)], 'teal', 2)
        for i in range(8): c.b(X + 15 + i * 6, Y + 136 - i, 1, 4, 'teal', 4)
    for sx in (x - 5, x + w):                                                                                                              # 난간
        c.box(sx, y + 66, 5, 66, 'white', 3); c.b(sx + 1, y + 84, 3, 1, 'white', 0); c.b(sx + 1, y + 110, 3, 1, 'white', 0)
    c.box(x, y + 172, w, 27, 'white', 3); c.b(x + 1, y + 173, w - 2, 3, 'white', 5); c.b(x + 7, y + 180, w - 14, 1, 'white', 1); c.b(x + 7, y + 181, 1, 12, 'white', 1); c.b(x + 7, y + 193, w - 14, 1, 'white', 4)       # 발판
    if mine:
        c.b(x + 38, y + 179, 44, 17, 'white', 0); c.b(x + 39, y + 180, 42, 15, 'white', 5); c.b(x + 54, y + 177, 12, 4, 'white', 1)
        im = Image.new('L', (W, H)); f = ImageFont.truetype(str(FONT), 12); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((x + 43, y + 181), '한여름', font=f, fill=255); c.put(np.array(im) > 0, 'navy', 1)
    else:
        c.box(x + 82, y + 171, 24, 25, 'wood', 4, 1)                                                                                       # 널어 둔 수건
        for q in (177, 183, 189): c.b(x + 83, y + q, 22, 2, 'rose', 3)
        c.b(x + 83, y + 195, 22, 2, 'wood', 3)


def cabinet(c, x, y, w):
    c.box(x, y, w, 26, 'white', 4, 0); c.box(x, y + 25, w, 47, 'white', 3, 0)
    for q in (y + 26, y + 48): c.b(x + 1, q, w - 2, 1, 'white', 5); c.b(x + 1, q + 21, w - 2, 1, 'white', 1); c.b(x + w // 2 - 7, q + 8, 15, 4, 'white', 0); c.b(x + w // 2 - 6, q + 8, 13, 2, 'white', 4)


def furniture():
    c = Art()
    # 링거대
    c.ell(56, 281, 21, 4, 'white', 0); c.ell(56, 280, 19, 2, 'white', 2)
    for x in (36, 56, 74): c.ball(x, 283, 3, 3, 'navy', 2)
    c.b(54, 72, 5, 208, 'white', 0); c.b(55, 72, 3, 208, 'white', 3); c.b(55, 72, 1, 208, 'white', 5); c.b(39, 69, 35, 5, 'white', 0); c.b(40, 70, 33, 3, 'white', 4)
    for x in (39, 71): c.b(x, 74, 3, 6, 'white', 1)
    c.box(31, 80, 22, 40, 'white', 5, 0); c.b(33, 96, 18, 22, 'sky', 3); c.b(33, 96, 18, 1, 'sky', 4); c.b(33, 97, 2, 20, 'sky', 4); c.b(36, 85, 12, 6, 'navy', 3); c.b(38, 87, 8, 1, 'white', 5)
    c.line([(42, 120), (42, 150), (47, 172), (64, 196), (92, 206)], 'white', 0, 3); c.line([(42, 120), (42, 150), (47, 172), (64, 196), (92, 206)], 'white', 5, 1)
    c.box(44, 146, 26, 30, 'white', 4, 0); c.b(48, 151, 18, 11, 'navy', 0); c.b(49, 152, 16, 9, 'beam', 2, True); c.b(51, 155, 10, 2, 'beam', 3, True); c.b(49, 167, 4, 4, 'red', 3); c.b(57, 167, 4, 4, 'white', 1)
    bed(c, 90, True); bed(c, 678, False)
    # 심박 모니터가 놓인 내 서랍장: 물컵과 충전기 줄뿐
    cabinet(c, 226, 228, 48); c.box(222, 178, 56, 45, 'white', 2, 0); c.b(223, 179, 54, 3, 'white', 4); c.b(227, 185, 46, 30, 'navy', 0, True)
    for x in range(233, 272, 8): c.b(x, 186, 1, 28, 'navy', 1, True)
    for y in (192, 199, 206): c.b(228, y, 44, 1, 'navy', 1, True)
    pts = [(228, 202), (234, 202), (236, 200), (238, 202), (241, 202), (243, 190), (246, 210), (248, 202), (253, 202), (255, 199), (258, 202), (261, 202), (263, 190), (266, 210), (268, 202), (272, 202)]; c.line(pts, 'beam', 3, 1, True)
    c.b(264, 187, 7, 3, 'beam', 3, True); c.b(229, 211, 9, 2, 'gold', 3, True); c.b(269, 217, 3, 3, 'red', 3); c.b(228, 217, 20, 3, 'white', 0); c.b(243, 223, 14, 6, 'white', 0); c.b(244, 223, 12, 5, 'white', 2)
    c.b(231, 236, 10, 13, 'white', 0); c.b(232, 237, 8, 11, 'white', 5); c.b(232, 237, 8, 3, 'sky', 3); c.b(238, 240, 2, 8, 'white', 3)
    c.box(260, 230, 11, 8, 'white', 5, 0); c.line([(271, 235), (276, 238), (279, 246), (277, 254), (274, 262), (277, 272), (283, 280), (288, 283)], 'navy', 1, 3); c.line([(271, 235), (276, 238), (279, 246), (277, 254), (274, 262), (277, 272), (283, 280), (288, 283)], 'gold', 4, 1); c.b(286, 281, 6, 4, 'navy', 0); c.b(287, 282, 4, 2, 'white', 4)
    # 할머니 서랍장: 과일 바구니, 포갠 반찬통, 물병. 그 뒤에 보호자 의자
    c.b(846, 200, 6, 26, 'white', 0); c.b(847, 200, 4, 26, 'white', 2); c.b(847, 200, 1, 26, 'white', 4); c.ell(849, 194, 19, 9, 'teal', 0); c.ell(849, 193, 17, 7, 'teal', 2); c.ell(848, 191, 15, 4, 'teal', 3)
    cabinet(c, 813, 224, 48)
    for x, y, r in ((822, 224, 'gold'), (833, 222, 'red'), (828, 216, 'gold'), (839, 226, 'gold')): c.ball(x, y, 6, 6, r, 3)
    c.poly([(814, 227), (846, 227), (841, 243), (819, 243)], 'wood', 0); c.poly([(815, 228), (845, 228), (840, 242), (820, 242)], 'wood', 2)
    for x in range(818, 843, 6): c.b(x, 229, 2, 12, 'wood', 3)
    c.b(814, 226, 32, 3, 'wood', 4); c.b(814, 229, 32, 1, 'wood', 0); c.line([(815, 226), (820, 212), (830, 206), (840, 212), (845, 226)], 'wood', 1, 2)
    for y, r in ((233, 'teal'), (222, 'rose')): c.box(846, y + 3, 14, 9, 'white', 5, 0); c.box(845, y, 16, 5, r, 3, 0)
    # 낮은 탁자: 신문, 종이컵
    for x in (411, 531): c.box(x, 374, 8, 30, 'wood', 1, 0)
    c.box(407, 336, 134, 34, 'wood', 3, 0); c.b(408, 368, 132, 2, 'wood', 4); c.box(407, 369, 134, 11, 'wood', 2, 0)
    for x, y, n in ((416, 343, 36), (470, 347, 40), (424, 358, 26), (496, 361, 34), (520, 342, 14)): c.b(x, y, n, 1, 'wood', 2)
    c.box(416, 343, 30, 22, 'white', 4, 0); c.b(419, 346, 24, 3, 'white', 0)
    for y in (352, 355, 358, 361): c.b(419, y, 11, 1, 'white', 1); c.b(433, y, 9, 1, 'white', 1)
    c.b(521, 342, 11, 15, 'white', 0); c.b(522, 343, 9, 13, 'white', 4); c.b(522, 343, 9, 3, 'wood', 1); c.b(523, 347, 2, 8, 'white', 5)
    wheelchair(c); guest_bed(c)
    return c


def wheelchair(c):
    x, y = 62, 398                                                                                                                        # 앞을 보고 접히지 않은 휠체어
    for s in (x, x + 50): c.ell(s + 6, y + 54, 7, 26, 'navy', 0); c.ell(s + 6, y + 54, 5, 24, 'white', 2); c.ell(s + 6, y + 54, 3, 21, 'navy', 1); c.b(s + 5, y + 34, 2, 41, 'white', 1); c.b(s + 3, y + 53, 7, 3, 'white', 4)
    for s in (x + 8, x + 47): c.b(s, y, 6, 12, 'navy', 0); c.b(s + 1, y + 1, 3, 9, 'navy', 3); c.b(s + 1, y + 10, 4, 34, 'white', 0); c.b(s + 2, y + 10, 2, 34, 'white', 3)
    c.box(x + 14, y + 8, 34, 34, 'navy', 3, 0); c.b(x + 15, y + 17, 32, 1, 'navy', 2); c.b(x + 15, y + 29, 32, 1, 'navy', 2); c.b(x + 18, y + 11, 26, 2, 'navy', 4)
    for s in (x + 7, x + 44): c.box(s, y + 30, 11, 6, 'navy', 2, 0); c.b(s + 1, y + 31, 9, 1, 'navy', 4); c.b(s + 4, y + 36, 3, 12, 'white', 1)
    c.box(x + 13, y + 42, 36, 13, 'navy', 4, 0); c.box(x + 13, y + 54, 36, 6, 'navy', 2, 0)
    for s in (x + 17, x + 41): c.b(s, y + 60, 4, 16, 'white', 0); c.b(s + 1, y + 60, 2, 15, 'white', 3)
    for s in (x + 13, x + 34): c.box(s, y + 75, 15, 7, 'white', 3, 0)
    for s in (x + 10, x + 48): c.ball(s, y + 79, 4, 4, 'navy', 2)


def guest_bed(c):
    x, y = 711, 434
    for q in (x + 4, x + 176): c.b(q, y + 54, 9, 6, 'navy', 0)
    c.box(x, y, 190, 40, 'teal', 3, 0); c.box(x, y + 39, 190, 17, 'teal', 2, 0); c.b(x + 1, y + 38, 188, 1, 'teal', 4)
    for q in (x + 63, x + 126): c.b(q, y + 1, 1, 54, 'teal', 1); c.b(q + 1, y + 1, 1, 38, 'teal', 4)
    c.b(x + 80, y + 20, 18, 1, 'teal', 2); c.b(x + 85, y + 23, 10, 1, 'teal', 2)
    c.box(x + 8, y + 4, 42, 29, 'white', 4, 0); c.b(x + 10, y + 28, 38, 4, 'white', 2); c.b(x + 16, y + 14, 20, 1, 'white', 3); c.b(x + 20, y + 17, 12, 1, 'white', 3)
    for i, lv in enumerate((2, 3, 2)):                                                                                                    # 개어 둔 담요 세 겹
        q = y + 22 - i * 8; c.box(x + 134 + i, q, 46 - i * 2, 11, 'rose', lv, 0); c.b(x + 136 + i, q + 5, 42 - i * 2, 1, 'rose', lv - 1)
    c.box(x + 136, y - 9, 42, 16, 'rose', 3, 0)
    for q in range(x + 141, x + 174, 8): c.b(q, y - 3, 4, 2, 'wood', 4)


def floor_things(c):
    for x, y, r, k in ((228, 318, 'teal', 0), (243, 321, 'teal', 1)): c.ell(x + 5, y + 10, 5, 11, 'white', 0); c.ell(x + 5, y + 10, 4, 10, 'white', 4); m = (yy < y + 10); c.put((((xx - x - 5) / 5.3) ** 2 + ((yy - y - 10) / 11.3) ** 2 <= 1) & m, r, 0); c.put((((xx - x - 5) / 4.3) ** 2 + ((yy - y - 10) / 10.3) ** 2 <= 1) & m, r, 3); c.b(x + 3, y + 3, 3, 1, r, 4)     # 내 실내화
    for x, y in ((816, 312), (831, 314)): c.ell(x + 5, y + 10, 6, 11, 'rose', 0); c.ell(x + 5, y + 10, 5, 10, 'rose', 3); c.ell(x + 5, y + 14, 4, 5, 'wood', 4); c.ell(x + 5, y + 15, 2, 3, 'rose', 1); c.b(x + 3, y + 3, 3, 1, 'rose', 4)                        # 할머니 털신


# ---------------------------------------------------------------- 빛
def light(bg, fg):
    sh = np.zeros((H, W), bool)                                                                                                           # 가구가 바닥에 드리운 그림자
    for x0, y0, x1, y1 in ((86, 300, 222, 322), (224, 292, 284, 306), (674, 300, 810, 322), (812, 290, 868, 304), (404, 396, 550, 410), (60, 474, 130, 486), (710, 484, 908, 498), (606, 184, 670, 194), (36, 280, 80, 290)): sh |= poly_mask([(x0, y0), (x1, y0), (x1 + 6, y1), (x0 + 8, y1)])
    glass = lambda a, b, d: poly_mask([(a, 206), (b, 206), (b + d * 1.0, 206 + d), (a + d * 1.0, 206 + d)])
    floor = yy > FY + 4
    wide = poly_mask([(330, 190), (606, 190), (706, 442), (370, 442)]) & floor; core = (glass(366, 464, 60) | glass(480, 580, 60) | poly_mask([(434, 273), (532, 273), (590, 330), (492, 330)]) | poly_mask([(548, 273), (648, 273), (706, 330), (606, 330)])) & floor
    bg.shift(soft(wide), 1); bg.shift(core & ~sh, 1); bg.shift(sh & floor, -1)
    fg.shift(wide & (yy > 330) & (xx > 400) & (xx < 545), 1)
    lamp = lambda k: (((xx - 146) / (112 * k)) ** 2 + ((yy - 140) / (140 * k)) ** 2 <= 1) & (yy > 58) & (np.abs(xx - 139) < 38 * k + (yy - 58) * .9 * k)                                    # 머리맡 등: 노란 빛 두 겹
    for c in (bg, fg):
        c.shift(lamp(1), 1); w = lamp(.72) & (c.r == NAMES.index('wall')); c.r[w] = NAMES.index('warm'); c.l[w & (c.l > 0)] = np.clip(c.l[w & (c.l > 0)], 2, 5)
    fg.shift(~lamp(1) & (xx < 300) & (yy > 230), -0); fg.shift((xx > 670) & (yy < 330), -1); fg.shift(((xx > 700) & (yy > 420)) | ((xx < 135) & (yy > 390)), -1)                           # 창과 등에서 먼 쪽은 한 단계 어둡게
    door = ((xx - 894) / 62) ** 2 + ((yy - 196) / 40) ** 2 <= 1; bg.shift(soft(door & floor, 2), 1)                                        # 복도에서 새는 빛: 나가는 길
    far = floor & (yy > 500); bg.shift(soft(far, 3), -1)


def food():
    """탁자 위 보온병과 죽 (강 씨가 온 뒤로만)"""
    c = Art(); c.box(452, 343, 62, 24, 'rose', 4, 1)
    for x in range(457, 512, 8): c.b(x, 344, 3, 22, 'rose', 3)
    c.b(459, 296, 22, 55, 'red', 0); c.b(460, 306, 20, 44, 'red', 2); c.b(462, 306, 3, 43, 'red', 3); c.b(476, 306, 4, 44, 'red', 1); c.b(460, 322, 20, 10, 'wood', 4); c.b(476, 322, 4, 10, 'wood', 3); c.b(465, 326, 9, 2, 'red', 2)
    c.b(460, 292, 20, 14, 'white', 0); c.b(461, 293, 18, 12, 'white', 4); c.b(463, 293, 3, 12, 'white', 5); c.b(475, 293, 4, 12, 'white', 2); c.b(461, 303, 18, 1, 'white', 1)
    c.poly([(486, 340), (510, 340), (505, 354), (491, 354)], 'white', 0); c.poly([(487, 341), (509, 341), (504, 353), (492, 353)], 'white', 4); c.ell(498, 341, 11, 4, 'white', 1); c.ell(498, 341, 9, 2, 'wood', 4); c.line([(500, 340), (510, 330)], 'white', 1, 2)
    c.save('ward_b_food')


if __name__ == '__main__':
    bg = Art(); room(bg); window(bg); wall_things(bg); floor_things(bg); fg = furniture(); light(bg, fg)
    a = bg.save('ward_b_bg'); b = fg.save('ward_b_fg'); food()
    m = b[:, :, 3] > 0; a[m] = b[m]; print('색', len(np.unique(a.reshape(-1, 4), axis=0)))
