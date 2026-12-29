"""로고 「CRIME BOARD」의 글자. → game/frontend/assets/home/

logo.png    첫 화면에 걸리는 두 줄. 뒤와 앞을 지나는 테이프(tape_back · tape_front)는 같은 크기로 tape.py 가 만든다
intro.png   켤 때 까만 화면에 켜지는 한 줄
한 칸 = 3px. 낡은 칠 얼룩은 1px

python logo.py [저장 폴더]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from title import ASSETS, rgb

W, H = 318, 226
NAME = 'CRIME BOARD'
X0, Y0 = 30, 6                                                        # 글자가 시작하는 자리
GAP = 9                                                               # 두 줄 사이 (칸)
yy, xx = np.mgrid[0:H, 0:W]


TALL, BAR = 29, 5                                                     # 글자 높이, 획 두께 (칸)


def glyph(ch):
    """영어 대문자 하나. 모서리를 깎은 네모난 글자"""
    w = {'I': 6, 'M': 20, 'E': 14}.get(ch, 14); m = np.zeros((TALL, w), bool); h, b, c = TALL, BAR, TALL // 2

    def r(x, y, rw, rh, v=True): m[y:y + rh, x:x + rw] = v

    def chip(x, y, n, sx, sy, v=False):                                 # 모서리를 계단으로 깎는다
        for i in range(n): r(x if sx > 0 else x - (n - i) + 1, y + sy * i, n - i, 1, v)

    def bowl(y0, y1, round_left=False):                                 # 속이 빈 네모
        r(0, y0, w, y1 - y0); r(b, y0 + b, w - 2 * b, y1 - y0 - 2 * b, False); chip(w - 1, y0, 3, -1, 1); chip(w - 1, y1 - 1, 3, -1, -1); chip(w - b - 1, y0 + b, 1, -1, 1, True); chip(w - b - 1, y1 - b - 1, 1, -1, -1, True)
        if round_left: chip(0, y0, 3, 1, 1); chip(0, y1 - 1, 3, 1, -1); chip(b, y0 + b, 1, 1, 1, True); chip(b, y1 - b - 1, 1, 1, -1, True)
    if ch in 'OC': bowl(0, h, True)
    if ch == 'C': r(b + 1, 10, w, 9, False)
    if ch == 'D': bowl(0, h)
    if ch == 'B': bowl(0, c + 3); bowl(c - 2, h); r(w - 1, c - 1, 1, 3, False)
    if ch == 'R': bowl(0, 17); r(0, 0, b, h); [r(4 + i // 2, 17 + i, b, 1) for i in range(12)]
    if ch == 'A': bowl(0, h, True); r(0, h - 6, w, 6, False); r(0, 8, b, h - 8); r(w - b, 8, b, h - 8); r(b, h - 6, w - 2 * b, 6, False); r(b, h - 13, w - 2 * b, b); r(b, h - 8, w - 2 * b, 8, False)
    if ch == 'I': r(0, 0, w, h)
    if ch == 'E': r(0, 0, b, h); r(0, 0, w, b); r(0, c - 2, w - 2, b); r(0, h - b, w, b)
    if ch == 'M':
        r(0, 0, b, h); r(w - b, 0, b, h)
        for x in range(b, w - b): r(x, round((w / 2 - b - abs(x + .5 - w / 2)) * 1.9), 1, 10)
    return m


def cells(rows):
    """줄마다 글자를 놓는다. 줄 너비는 글자 사이로 맞춘다"""
    line = []
    for s in rows:
        gs = [glyph(c) if c != ' ' else np.zeros((TALL, 4), bool) for c in s]; o = np.zeros((TALL, 0), bool)
        for i, a in enumerate(gs): o = np.hstack([o, a] + ([np.zeros((TALL, 2), bool)] if i < len(gs) - 1 else []))
        line.append(o)
    w = max(o.shape[1] for o in line); m = np.zeros((TALL * len(line) + GAP * (len(line) - 1), w), bool)
    for i, o in enumerate(line): m[i * (TALL + GAP):i * (TALL + GAP) + TALL, :o.shape[1]] = o
    return m


def noise(cx, cy, seed):
    return np.array(Image.fromarray((np.random.default_rng(seed).random((cy, cx)) * 255).astype('uint8')).resize((W, H), Image.BICUBIC)) / 255


def move(m, dx, dy):
    o = np.zeros_like(m); o[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] = m[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)]; return o


def grow(m):
    o = m.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            o |= move(m, dx, dy)
    return o


def paint(v, cols):
    return np.array([rgb(c) for c in cols], float)[np.clip((v * len(cols)).astype(int), 0, len(cols) - 1)]


class Layer:
    def __init__(s): s.c = np.zeros((H, W, 3)); s.a = np.zeros((H, W))
    def shadow(s, m, k=.55): s.c[m] = rgb('#04050d'); s.a[m] = k * 255
    def put(s, m, c): s.c[m] = c[m] if getattr(c, 'ndim', 0) == 3 else rgb(c); s.a[m] = 255
    def image(s): return Image.fromarray(np.dstack([s.c, s.a]).clip(0, 255).astype('uint8'), 'RGBA')


def letters(rows, bare=False):
    """bare = 그림자와 검은 테두리 없이 (까만 화면에 뜨는 것)"""
    m = np.zeros((H, W), bool); k = np.kron(cells(rows), np.ones((3, 3), bool)); m[Y0:Y0 + k.shape[0], X0:X0 + k.shape[1]] = k
    L = Layer(); side = np.zeros_like(m)
    for i in range(1, 7): side |= move(m, 0, i)
    full = grow(m | side); bare or (L.shadow(move(full, -3, 5) & ~full), L.put(full, '#07060f')); L.put(side, '#5a1630'); L.put(move(m, 0, 1) | move(m, 0, 2), '#8e2438')
    up = np.zeros((H, W)); run = np.zeros(W)
    for y in range(H): run = np.where(m[y], run + 1, 0); up[y] = run
    v = .64 + .1 * (xx - 80) / 240 - .02 * np.minimum(up, 9) + .3 * (up <= 2) + .34 * (noise(36 * W // 318, 27 * H // 226, 3) - .5) + .22 * (noise(95 * W // 318, 70 * H // 226, 5) - .5)
    c = paint(np.clip(v, 0, .999), ['#7d7f9e', '#b7b1bd', '#e4dacb', '#f6eedd', '#fffdf4']); c[~move(m, 0, -1)] *= .84; L.put(m, c)
    return L.image()


def main():
    global W, H, yy, xx
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / 'home'; out.mkdir(parents=True, exist_ok=True)
    letters(NAME.split()).save(out / 'logo.png')
    W, H = 640, 110; yy, xx = np.mgrid[0:H, 0:W]; one = letters([NAME], True); box = one.getbbox(); one.crop((box[0], 0, box[2], H)).save(out / 'intro.png')
    print(one.crop(box).size)


if __name__ == '__main__':
    main()
