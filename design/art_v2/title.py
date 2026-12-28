"""인트로 그림 (640×360). 층마다 한 장씩 → game/frontend/assets/title/*.png, 켜지는 창문 자리 → title.json

뒤에서부터 sky(달) · clouds · far(산, 남산타워) · mid0 · mid1(아파트, 사무실) · tower(사옥) · near(옥상, 전봇대) · logo
움직이는 것(눈, 구름, 불빛, 주가 선)은 game/frontend/js/ui/title.js 가 그린다.
규칙: 따뜻한 색은 사옥 12층 창 하나뿐이다. 나머지는 전부 남색과 달빛. (멎은 심전도만 빨강)

python title.py [저장 폴더]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
ASSETS = HERE.parent.parent / 'game' / 'frontend' / 'assets'
W, H = 640, 360
R = np.random.default_rng(12)
B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
MOON = (420, 84, 28)
SKY = ['#04050d', '#070a18', '#0b1024', '#101731', '#162040', '#1d2a51', '#273764', '#34477a', '#465c94', '#5f77b2']
SNOW = ['#4f679f', '#7f97cc', '#b4c6ec', '#e4ecfc']


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def bayer(w, h):
    return np.tile(B4, (h // 4 + 1, w // 4 + 1))[:h, :w]


def ramp(v, colors):
    """0~1 값을 색 몇 개로. 사이는 4×4 점 무늬로 섞는다"""
    n = len(colors) - 1
    i = np.clip(np.floor(np.clip(v, 0, 1) * n + bayer(v.shape[1], v.shape[0])), 0, n).astype(int)
    return np.array([rgb(c) for c in colors], np.uint8)[i]


def noise(w, h, cells_x, cells_y, wrap=True):
    """옆으로 이어지는 부드러운 잡음 0~1"""
    g = R.random((cells_y + 2, cells_x))
    x = np.arange(w) / w * cells_x; y = np.arange(h) / h * cells_y
    xi, yi = x.astype(int), y.astype(int); fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), (fy * fy * (3 - 2 * fy))[:, None]
    a = g[yi][:, xi % cells_x]; b = g[yi][:, (xi + 1) % cells_x]; c = g[yi + 1][:, xi % cells_x]; d = g[yi + 1][:, (xi + 1) % cells_x]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


class Layer:
    def __init__(self):
        self.im = Image.new('RGBA', (W, H)); self.d = ImageDraw.Draw(self.im)

    def r(self, x, y, w, h, c):
        if w > 0 and h > 0:
            self.d.rectangle((int(x), int(y), int(x + w - 1), int(y + h - 1)), fill=rgb(c) if isinstance(c, str) else c)

    def line(self, x0, y0, x1, y1, c):
        n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        for i in range(n + 1):
            self.r(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), 1, 1, c)

    def snow(self, x, y, w, t=2, tones=SNOW):
        """윗면에 쌓인 눈. 가장자리가 들쭉날쭉하고 달 쪽이 밝다"""
        bump = noise(W, 1, 90, 1)[0]
        for i in range(int(x), int(x + w)):
            if not 0 <= i < W:
                continue
            e = min(i - x, x + w - 1 - i); k = t + (1 if bump[i] > 0.55 else 0) - (1 if e < 1 else 0)
            near = 1 - min(1, abs(i - MOON[0]) / 340)
            top = tones[3] if near > 0.72 else tones[2] if near > 0.3 else tones[1]
            self.r(i, y - k, 1, 1, top); self.r(i, y - k + 1, 1, k - 1, tones[1] if near > 0.3 else tones[0])
            if bump[i] > 0.8 and e > 2:
                self.r(i, y, 1, 1, tones[0])

    def text(self, x, y, s, font, c, spacing=0):
        m = Image.new('L', (W, H)); g = ImageDraw.Draw(m); cx = x
        for ch in s:
            g.text((cx, y), ch, font=font, fill=255); cx += g.textlength(ch, font=font) + spacing
        self.im.paste(Image.new('RGBA', (W, H), rgb(c)), (0, 0), m.point(lambda v: 255 if v > 120 else 0))
        return cx

    def haze(self, y0, y1, c, amount):
        """아래로 갈수록 옅은 안개에 잠긴다"""
        a = np.array(self.im); y = np.arange(H)[:, None]; v = np.clip((y - y0) / (y1 - y0), 0, 1) * amount
        hit = (v > bayer(W, H)) & (a[..., 3] > 0); a[hit, :3] = rgb(c); self.im = Image.fromarray(a); self.d = ImageDraw.Draw(self.im)


# ------------------------------------------------------------------ 하늘과 달
def sky():
    y, x = np.mgrid[0:H, 0:W]; mx, my, mr = MOON; d = np.hypot(x - mx, y - my)
    v = 0.05 + 0.5 * np.clip(y / 270, 0, 1) ** 1.25 + 0.34 * np.exp(-(d / 62) ** 2) + 0.2 * np.exp(-(d / 170) ** 2)
    a = ramp(v, SKY)
    for _ in range(90):                                          # 별. 달과 지평선 가까이에는 드물다
        sx, sy = int(R.integers(0, W)), int(R.random() ** 1.6 * 190)
        if d[sy, sx] > 90:
            a[sy, sx] = rgb(['#5f77b2', '#8ea4d6', '#dbe5fb'][int(R.choice(3, p=[0.6, 0.3, 0.1]))])
    n = noise(W, H, 60, 34) * 0.6 + noise(W, H, 120, 70) * 0.4    # 달의 얼룩
    q = np.hypot(x - mx + 9, y - my + 8) / mr
    m = d <= mr + 0.3
    a[m] = ramp(np.clip(1.06 - 0.42 * q ** 2.2 - 0.62 * np.clip(n - 0.5, 0, 1) * 1.6, 0, 1), ['#8093c4', '#a3b4dc', '#c4d1ee', '#dde6f8', '#f3f6fd'])[m]
    return Image.fromarray(a)


def clouds():
    w = W * 2; y = np.arange(150)[:, None]
    n = noise(w, 150, 10, 5) * 0.5 + noise(w, 150, 26, 12) * 0.3 + noise(w, 150, 64, 26) * 0.2
    v = n - 0.535 - np.abs(y - 88) / 150 * 0.62
    a = np.zeros((150, w, 4), np.uint8); t = v + (bayer(w, 150) - 0.5) * 0.05
    for lo, c in [(0.03, '#1c294e'), (0.075, '#24335d'), (0.12, '#2f416f')]:
        a[t > lo] = (*rgb(c), 255)
    up = np.roll(a[..., 3], 1, 0) == 0; a[(a[..., 3] > 0) & up & (v > 0.03)] = (*rgb('#41568c'), 255)   # 윗가장자리에 달빛
    return Image.fromarray(a)


# ------------------------------------------------------------------ 산과 남산타워
def far():
    L = Layer(); n = noise(W, 1, 7, 1)[0] * 30 + noise(W, 1, 23, 1)[0] * 11 + noise(W, 1, 80, 1)[0] * 4
    for x in range(W):
        L.r(x, 214 - n[x] - 16 * np.exp(-((x - 590) / 90) ** 2), 1, H, '#1a2549')
    m = noise(W, 1, 11, 1)[0] * 8 + noise(W, 1, 60, 1)[0] * 4
    for x in range(W):
        h = 46 * np.exp(-((x - 300) / 78) ** 2) + m[x]; L.r(x, 236 - h, 1, H, '#141d3c')
        if R.random() < 0.35 and h > 12:
            L.r(x, 236 - h - 1, 1, 1, '#141d3c')                 # 나무
        if R.random() < 0.3:
            L.r(x, 236 - h + 1, 1, 1, '#2b3c6d')
    tx, ty = 300, 190                                            # 남산타워
    L.r(tx - 3, ty - 4, 7, 8, '#141d3c'); L.r(tx - 1, ty - 27, 3, 25, '#1b274d'); L.r(tx + 1, ty - 27, 1, 25, '#4a61a0')
    L.r(tx - 4, ty - 34, 9, 2, '#1b274d'); L.r(tx - 5, ty - 32, 11, 4, '#22305c'); L.r(tx + 4, ty - 33, 2, 4, '#5a72b2'); L.r(tx - 3, ty - 28, 7, 2, '#1b274d')
    L.r(tx - 4, ty - 31, 8, 1, '#6d86c4'); L.r(tx - 1, ty - 41, 3, 7, '#1b274d'); L.r(tx, ty - 52, 1, 12, '#34477a')
    L.haze(196, 262, '#22305c', 0.8)
    return L.im


# ------------------------------------------------------------------ 도시
lights = []       # [층, x, y, w, h, 색 번호]  색은 title.js 의 GLOW


def lit(layer, x, y, w, h, p, far_):
    if R.random() < p:
        lights.append([layer, int(x), int(y), int(w), int(h), int(R.choice([0, 1, 2], p=[0.62, 0.28, 0.1]))])


def face(L, x, y, w, c, edge, depth):
    """벽면. 달을 보는 쪽 모서리가 밝다"""
    L.r(x, y, w, H - y, c)
    if x + w / 2 < MOON[0]:
        L.r(x + w - 1, y, 1, H - y, edge)
    else:
        L.r(x, y, 1, H - y, edge)


def apartments(L, layer, x, y, n, w, gap, c, edge, dark, num, small):
    """똑같이 생긴 동이 줄지어 선 아파트 단지"""
    for k in range(n):
        X = x + k * (w + gap); face(L, X, y, w, c, edge, 0)
        L.r(X + 4, y - 4, 7, 4, c); L.r(X + w - 10, y - 3, 5, 3, c); L.snow(X + 4, y - 4, 7, 1); L.snow(X, y, w, 1)
        for yy in range(y + 13, H, 6):
            L.r(X + 2, yy + 4, w - 4, 1, dark)
            for xx in range(X + 3, X + w - 5, 6):
                L.r(xx, yy, 4, 3, dark); L.r(xx + 1, yy, 1, 3, c); lit(layer, xx, yy, 4, 3, 0.1, 0)
        L.text(X + w // 2 - 5, y + 2, str(num + k), small, edge)


def office(L, layer, x, y, w, c, edge, dark, kind):
    face(L, x, y, w, c, edge, 0); L.snow(x, y, w, 1)
    if kind == 0:                                                # 가로로 긴 창
        for yy in range(y + 6, H, 7):
            L.r(x + 2, yy, w - 4, 4, dark)
            for xx in range(x + 2, x + w - 6, 7):
                lit(layer, xx, yy + 1, 6, 2, 0.12, 0)
    elif kind == 1:                                              # 네모 창
        for yy in range(y + 6, H, 7):
            for xx in range(x + 4, x + w - 5, 6):
                L.r(xx, yy, 3, 4, dark); lit(layer, xx, yy, 3, 4, 0.13, 0)
    else:                                                        # 세로 기둥이 많은 유리 건물
        for xx in range(x + 3, x + w - 2, 4):
            L.r(xx, y + 5, 2, H, dark)
        for yy in range(y + 11, H, 11):
            L.r(x + 1, yy, w - 2, 1, c)
            for xx in range(x + 3, x + w - 2, 4):
                lit(layer, xx, yy + 2, 2, 7, 0.08, 0)
    top = R.random()
    if top < 0.4:
        L.r(x + w // 3, y - 7, 9, 7, c); L.snow(x + w // 3, y - 7, 9, 1)
    elif top < 0.7:
        L.r(x + w // 2, y - 14, 1, 14, edge); L.r(x + w // 2 - 2, y - 10, 5, 1, edge)
    else:
        L.r(x + 5, y - 6, w - 10, 1, edge); [L.r(q, y - 6, 1, 6, edge) for q in range(x + 5, x + w - 5, 5)]


def city(layer, small):
    L = Layer()
    if layer == 0:
        c, edge, dark = '#1b2750', '#3c5089', '#151f42'
        apartments(L, 0, 4, 186, 3, 30, 5, c, edge, dark, 101, small); office(L, 0, 116, 206, 26, c, edge, dark, 1); office(L, 0, 146, 176, 34, c, edge, dark, 0)
        office(L, 0, 186, 214, 40, c, edge, dark, 2); office(L, 0, 232, 222, 28, c, edge, dark, 1); office(L, 0, 336, 204, 30, c, edge, dark, 0); office(L, 0, 372, 178, 30, c, edge, dark, 2)
        office(L, 0, 408, 212, 34, c, edge, dark, 1); apartments(L, 0, 556, 176, 3, 28, 5, c, edge, dark, 201, small); office(L, 0, 538, 206, 22, c, edge, dark, 1)
        L.haze(214, 330, '#22305c', 0.75)
    else:
        c, edge, dark = '#111a38', '#2e4075', '#0b1128'
        office(L, 1, -6, 238, 40, c, edge, dark, 0); office(L, 1, 38, 222, 30, c, edge, dark, 1); office(L, 1, 72, 250, 44, c, edge, dark, 2); apartments(L, 1, 122, 232, 2, 34, 4, c, edge, dark, 7, small)
        office(L, 1, 202, 256, 34, c, edge, dark, 0); office(L, 1, 240, 240, 28, c, edge, dark, 1); office(L, 1, 272, 262, 42, c, edge, dark, 0); office(L, 1, 318, 236, 32, c, edge, dark, 2)
        office(L, 1, 354, 252, 40, c, edge, dark, 1); office(L, 1, 398, 244, 36, c, edge, dark, 0); office(L, 1, 540, 240, 36, c, edge, dark, 1); office(L, 1, 580, 226, 28, c, edge, dark, 2); office(L, 1, 612, 248, 40, c, edge, dark, 0)
        L.haze(262, 350, '#18224a', 0.6)
    return L.im


# ------------------------------------------------------------------ 브릿지페이 사옥 (15층)
def tower(big, small):
    L = Layer(); sx, fx, fw, ground, fh = 438, 458, 84, 326, 14; top = ground - 15 * fh
    L.r(sx, top - 18, 20, H, '#2a3b6e'); L.r(fx, top - 18, fw, H, '#0c1330')       # 달을 보는 옆면, 그늘진 앞면
    L.r(sx, top - 18, 1, H, '#7d95cf'); L.r(fx - 1, top - 18, 1, H, '#4a61a0')
    for k in range(1, 16):
        y = ground - k * fh + 3
        for i in range(2):
            x = sx + 2 + i * 9; L.r(x, y, 7, 9, '#1c2a56'); L.r(x, y, 7, 1, '#4a61a0')
            if (i + k) % 3 == 0:
                L.line(x + 1, y + 7, x + 6, y + 2, '#3a4f8b')
        for i in range(8):
            x = fx + 3 + i * 10; L.r(x, y, 8, 9, '#131c40'); L.r(x, y, 8, 1, '#1e2b58')
            t = (i * 10 + k * fh) % 53                                              # 유리에 비친 하늘이 비스듬히 지나간다
            if t < 16:
                L.line(x + 1, y + 7, x + 6, y + 2, '#1f2d5c')
            if k not in (11, 12, 13):
                lit(2, x, y + 1, 8, 7, 0.045, 0)
        L.r(fx, y + 9, fw, 1, '#070b1d')
    # 꼭대기: 간판, 기계실, 안테나
    L.r(fx, top - 18, fw, 17, '#0a1029'); L.r(sx, top - 1, 104, 1, '#070b1d')
    L.text(fx + 14, top - 15, 'BRIDGEPAY', small, '#a9bbe6', 1)
    L.r(fx + 10, top - 27, 34, 9, '#0c1330'); L.r(fx + 10, top - 27, 1, 9, '#4a61a0'); L.r(fx + 52, top - 24, 18, 6, '#0c1330'); L.r(fx + 52, top - 24, 1, 6, '#3a4f8b')
    for x in range(fx + 54, fx + 69, 4):
        L.r(x, top - 22, 2, 3, '#070b1d')
    L.r(fx + 24, top - 62, 1, 35, '#5a72b2'); L.r(fx + 25, top - 44, 1, 17, '#22305c'); L.r(fx + 22, top - 50, 5, 1, '#3a4f8b'); L.r(fx + 21, top - 42, 7, 1, '#3a4f8b')
    L.snow(sx, top - 18, 104, 2); L.snow(fx + 10, top - 27, 34, 2); L.snow(fx + 52, top - 24, 18, 1)
    # 현수막
    bx, by = fx + 12, ground - 11 * fh + 2; bh = 112
    L.r(bx - 1, by, 19, bh + 1, '#060919'); L.r(bx, by, 17, bh, '#6a80b8'); L.r(bx, by, 2, bh, '#8fa6da'); L.r(bx + 14, by, 3, bh, '#50669e')
    for i, y in enumerate(range(by + 9, by + bh, 17)):
        L.r(bx + 2, y, 12, 1, '#647ab2')
    for i, ch in enumerate('경축코스닥상장'):
        L.text(bx + 3, by + 4 + i * 15 + (2 if i > 1 else 0) + (2 if i > 4 else 0) - 1, ch, big, '#7a2138')
    L.r(bx, by - 2, 17, 2, '#070b1d'); L.r(bx, by + bh, 17, 1, '#3a4f8b')
    # 12층. 저 창 하나만 따뜻하다 (불빛은 title.js 가 켠다)
    y = ground - 12 * fh + 3; room = [fx + 3 + 5 * 10, y, 18, 9]
    return L.im, room, [fx + 24, top - 63], [fx + 60, top - 26]


# ------------------------------------------------------------------ 눈 쌓인 옥상과 전봇대
def near():
    L = Layer(); K, K1, K2, E = '#04060f', '#080c1d', '#0d1430', '#22315f'
    # 왼쪽 옥상: 옥탑방, 물탱크, 실외기
    L.r(0, 306, 214, H, K); L.r(213, 306, 1, H, E); L.r(0, 300, 214, 6, K1); L.r(0, 305, 214, 1, K)
    L.r(26, 262, 62, 40, K1); L.r(87, 262, 1, 40, E); L.r(22, 258, 70, 5, K2); L.r(36, 274, 13, 26, K); L.r(37, 275, 11, 24, K2); L.r(46, 287, 1, 2, '#5a72b2')
    L.r(60, 274, 18, 12, K); L.r(61, 275, 16, 10, '#101a3c'); L.r(68, 275, 1, 10, K); L.r(61, 279, 16, 1, K); L.r(62, 276, 3, 1, '#2e4075')
    L.r(92, 268, 1, 32, K1); L.r(92, 268, 9, 1, K1)
    for q in range(3):
        L.r(118 + q * 14, 292, 2, 10, K1)
    L.r(114, 268, 36, 25, '#0f1c3f'); L.r(116, 266, 32, 2, '#0f1c3f'); L.r(143, 268, 5, 25, '#203363'); L.r(148, 270, 2, 22, '#35508f'); [L.r(114, q, 36, 1, '#0a1430') for q in (274, 281, 288)]
    L.r(168, 286, 24, 16, K2); L.r(191, 286, 1, 16, E); L.r(171, 288, 12, 12, K); L.d.ellipse((172, 289, 181, 298), outline=rgb('#1b274d')); L.r(176, 290, 1, 8, '#1b274d'); L.r(173, 294, 8, 1, '#1b274d')
    L.r(8, 270, 1, 32, K1); L.d.arc((0, 262, 14, 276), 20, 200, fill=rgb('#1b274d')); L.line(7, 269, 12, 264, '#1b274d')
    L.snow(22, 258, 70, 3); L.snow(116, 266, 32, 3); L.snow(168, 286, 24, 2); L.snow(0, 300, 214, 3)
    # 가운데 낮은 지붕들
    L.r(214, 330, 150, H, K); L.snow(214, 330, 62, 2)
    for i in range(46):
        L.r(284 + i, 330 - min(i, 45 - i) // 2, 1, 40, K1)
    for i in range(46):
        y = 330 - min(i, 45 - i) // 2; L.r(284 + i, y - 3, 1, 3, SNOW[2] if i > 22 else SNOW[1]); L.r(284 + i, y - 1, 1, 1, SNOW[1] if i > 22 else SNOW[0])
    L.r(334, 324, 40, H, K1); L.r(373, 324, 1, H, E); L.snow(334, 324, 40, 2); L.r(344, 312, 8, 10, K1); L.snow(344, 312, 8, 2)
    # 오른쪽 옥상: 난간, 환풍기
    L.r(374, 338, 60, H, K); L.snow(374, 338, 60, 2); L.r(434, 314, 206, H, K); L.r(434, 314, 1, H, E); L.r(434, 308, 206, 6, K1); L.snow(434, 308, 206, 3)
    L.r(600, 288, 22, 20, K2); L.r(600, 288, 1, 20, E); L.r(604, 292, 14, 3, K); L.r(604, 298, 14, 3, K); L.snow(600, 288, 22, 2)
    L.r(452, 294, 7, 14, K2); L.r(452, 294, 1, 14, E); L.r(450, 291, 11, 3, K2); L.snow(450, 291, 11, 2)
    # 전봇대와 전깃줄
    for y0, y1, sag, c in [(238, 206, 20, K), (246, 216, 24, K1), (254, 226, 18, K)]:
        for x in range(0, 236):
            t = x / 236; L.r(x, y0 - 14 + (14 - 2) * t + sag * 4 * t * (1 - t) * 0.5, 1, 1, c)
        for x in range(236, W):
            t = (x - 236) / (W - 236); L.r(x, y0 - 2 + (y1 - y0) * t + sag * 4 * t * (1 - t), 1, 1, c)
    L.r(234, 222, 5, H, K); L.r(238, 222, 1, H, '#2e4075'); L.r(220, 234, 33, 2, K); L.r(224, 246, 25, 2, K); L.snow(220, 234, 33, 1); L.snow(224, 246, 25, 1)
    for x in (222, 230, 243, 250):
        L.r(x, 230, 2, 4, K1); L.r(x, 230, 1, 1, '#4a61a0')
    L.r(241, 256, 11, 17, K1); L.r(251, 257, 1, 15, '#2e4075'); L.r(243, 254, 7, 2, K); L.snow(241, 256, 11, 1); L.r(232, 262, 2, 2, K1); L.r(234, 221, 5, 1, SNOW[2])
    for y in range(284, H, 12):
        L.r(231, y, 3, 1, K1); L.r(239, y + 5, 3, 1, K1)
    return L.im


# ------------------------------------------------------------------ 제목
def logo():
    """글꼴 없이 24×29칸 격자에 획을 직접 찍는다. 한 칸 = 3px. 상아색 글자 아래로 핏빛 그림자 두 칸"""
    h, w, t, th = 29, 24, 4, 3                                   # 세로획 4칸, 가로획 3칸
    glyph = lambda: np.zeros((h, w), bool)

    def r(m, x, y, rw, rh):
        m[y:y + rh, x:x + rw] = True

    def leg(m, x0, y0, x1, y1):                                  # 계단으로 내려가는 획
        for y in range(y0, y1 + 1):
            r(m, round(x0 + (x1 - x0) * (y - y0) / (y1 - y0)), y, t, 1)

    def ring(m, x, y, rw, rh, c):                                # 모서리를 깎은 ㅇ
        def cut(x, y, rw, rh, c):
            k = glyph()
            for i in range(rh):
                e = max(0, c - i, c - (rh - 1 - i)); k[y + i, x + e:x + rw - e] = True
            return k
        m |= cut(x, y, rw, rh, c) & ~cut(x + t, y + th, rw - 2 * t, rh - 2 * th, c - 2)

    sang, jang, jeon, ya = glyph(), glyph(), glyph(), glyph()
    r(sang, 6, 0, t, 6); leg(sang, 6, 5, 0, 13); leg(sang, 6, 5, 11, 13); r(sang, 17, 0, t, 15); r(sang, 17, 5, 7, th); ring(sang, 3, 16, 18, 13, 3)
    r(jang, 0, 0, 15, th); r(jang, 6, 0, t, 6); leg(jang, 6, 5, 0, 13); leg(jang, 6, 5, 11, 13); r(jang, 17, 0, t, 15); r(jang, 17, 5, 7, th); ring(jang, 3, 16, 18, 13, 3)
    r(jeon, 0, 0, 14, th); r(jeon, 5, 0, t, 6); leg(jeon, 5, 5, 0, 14); leg(jeon, 5, 5, 10, 14); r(jeon, 19, 0, t, 19); r(jeon, 14, 7, 6, th); r(jeon, 3, 18, t, 11); r(jeon, 3, 26, 20, th)
    ring(ya, 0, 4, 15, 19, 4); r(ya, 17, 0, t, 29); r(ya, 17, 7, 7, th); r(ya, 17, 15, 7, th)
    gap = lambda n: np.zeros((h, n), bool)
    return finish(np.pad(np.hstack([sang, gap(2), jang, gap(6), jeon, gap(2), ya]), 3))


def finish(m):
    """획만 찍은 판에 색을 입힌다: 상아색 글자, 핏빛 그림자, 검은 테두리. home.py 의 로고도 쓴다"""
    down = lambda k, n: np.vstack([np.zeros((n, k.shape[1]), bool), k[:-n]])
    blood = m | down(m, 1) | down(m, 2); ink = blood.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ink |= np.roll(np.roll(blood, dy, 0), dx, 1)
    a = np.zeros((*m.shape, 4), np.uint8); above = down(m, 1); below = np.vstack([m[1:], np.zeros((1, m.shape[1]), bool)])
    for k, c in [(ink, '#04060f'), (blood, '#6a1a2c'), (down(m, 1) & ~m, '#9c2740'), (m, '#f1ede2'), (m & ~above, '#ffffff'), (m & ~below, '#c3bfc4')]:
        a[k] = (*rgb(c), 255)
    return Image.fromarray(np.kron(a, np.ones((3, 3, 1), np.uint8)))


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / 'title'; out.mkdir(parents=True, exist_ok=True)
    small, big = [ImageFont.truetype(str(p), s) for p, s in FONTS]
    sky().save(out / 'sky.png'); clouds().save(out / 'clouds.png'); far().save(out / 'far.png'); city(0, small).save(out / 'mid0.png'); city(1, small).save(out / 'mid1.png')
    t, room, beacon, beacon2 = tower(big, small); t.save(out / 'tower.png'); near().save(out / 'near.png'); g = logo(); g.save(out / 'logo.png')
    (out / 'title.json').write_text(json.dumps({'room': room, 'beacons': [beacon, beacon2, [300, 137]], 'lights': lights}, separators=(',', ':')))
    print('창문', len(lights), '제목', g.size, sum(p.stat().st_size for p in out.iterdir()) // 1024, 'KB')


FONTS = [(HERE / 'fonts' / 'Galmuri9.ttf', 10), (HERE / 'fonts' / 'Galmuri11.ttf', 12)]
if __name__ == '__main__':
    main()
