"""첫 화면 로고 「CRIME BOARD」. → game/frontend/assets/home/logo.png

한 칸 = 3px. CRIME 은 크림색, BOARD 는 빨강. E 에 꽂은 압정에서 보드의 첫 사진까지 빨간 실이 이어진다

python logo.py [저장 폴더]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from title import ASSETS, rgb

W, H = 390, 226
NAME = 'CRIME BOARD'
PIN, PHOTO = (238, 14), (381, 39)                                      # 실의 양 끝: E 의 귀퉁이, 보드 사진의 압정 (home.js 의 LOGO 만큼 옮긴 자리)
X0, Y0 = 30, 6                                                        # 글자가 시작하는 자리
GAP = 4                                                               # 두 줄 사이 (칸)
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


def move(m, dx, dy):
    o = np.zeros_like(m); o[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] = m[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)]; return o


def grow(m):
    o = m.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            o |= move(m, dx, dy)
    return o


class Layer:
    def __init__(s): s.c = np.zeros((H, W, 3)); s.a = np.zeros((H, W))
    def shadow(s, m, k=.55): s.c[m] = rgb('#04050d'); s.a[m] = k * 255
    def put(s, m, c): s.c[m] = c[m] if getattr(c, 'ndim', 0) == 3 else rgb(c); s.a[m] = 255
    def image(s): return Image.fromarray(np.dstack([s.c, s.a]).clip(0, 255).astype('uint8'), 'RGBA')


def letters(rows):
    m = np.zeros((H, W), bool); k = np.kron(cells(rows), np.ones((3, 3), bool)); m[Y0:Y0 + k.shape[0], X0:X0 + k.shape[1]] = k
    low = m & (yy >= Y0 + (TALL + GAP) * 3 - 3); deep = lambda a, n: np.any([move(a, 0, i) for i in range(1, n + 1)], 0)
    L = Layer(); full = grow(m | deep(m, 6)); L.shadow(move(full, -3, 5) & ~full); L.put(full, '#07060f')
    L.put(deep(m, 6), '#5a1630'); L.put(deep(m, 2), '#8e2438'); L.put(deep(low, 6), '#4a0f1e')
    for a, face, lit in ((m & ~low, '#efe6d6', '#fffaf0'), (low, '#d8303f', '#ff6a66')): L.put(a, face); L.put(a & ~move(a, 0, 3), lit)
    return L.image()


def thread(im, p, q, sag=9):
    d = ImageDraw.Draw(im); at = lambda k: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k + sag * 4 * k * (1 - k)); pts = [at(i / 60) for i in range(61)]
    for dy, c in ((3, '#1c0a10'), (1, '#b3202f'), (0, '#ff4a4f')): d.line([(x, y + dy) for x, y in pts], fill=c)
    for x, y in (p, q): d.rectangle((x - 3, y - 2, x + 3, y + 4), fill='#5a1018'); d.rectangle((x - 3, y - 3, x + 2, y + 2), fill='#e03a44'); d.rectangle((x - 2, y - 2, x - 1, y - 1), fill='#ffb0a8')
    return im


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / 'home'; out.mkdir(parents=True, exist_ok=True)
    thread(letters(NAME.split()), PIN, PHOTO).save(out / 'logo.png')


if __name__ == '__main__':
    main()
