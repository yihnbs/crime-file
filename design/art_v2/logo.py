"""첫 화면 로고 「크라임 파일」의 글자. → game/frontend/assets/home/logo.png

home.py 와 같은 획, 한 칸 = 3px. 낡은 칠 얼룩은 1px. 로고 뒤와 앞을 지나는 테이프(tape_back · tape_front)는 같은 크기로 lines.py 가 만든다

python logo.py [저장 폴더]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from title import ASSETS, rgb

W, H = 318, 226
X0, Y0 = 30, 6                                                        # 글자가 시작하는 자리
GAP = 9                                                               # 두 줄 사이 (칸)
yy, xx = np.mgrid[0:H, 0:W]


def cells():
    t, th = 4, 3; h, w = 29 * 2 + GAP, 76; m = np.zeros((h, w), bool)

    def r(x, y, *bs):
        for a, b, rw, rh in bs:
            m[y + b:y + b + rh, x + a:x + a + rw] = True

    def cut(x, y, rw, rh, c):
        k = np.zeros_like(m)
        for i in range(rh):
            e = max(0, c - i, c - (rh - 1 - i)); k[y + i, x + e:x + rw - e] = True
        return k
    ring = lambda x, y, rw, rh: cut(x, y, rw, rh, 3) & ~cut(x + t, y + th, rw - 2 * t, rh - 2 * th, 1)
    b = 29 + GAP
    r(0, 0, (2, 1, 20, th), (18, 1, t, 18), (2, 9, 18, th), (0, 24, 24, th))
    r(26, 0, (0, 3, 14, th), (10, 3, t, 11), (0, 12, 14, th), (0, 12, t, 13), (0, 22, 15, th), (17, 0, t, 29), (17, 12, 7, th))
    r(52, 0, (19, 0, t, 15), (3, 17, 20, th), (3, 26, 20, th), (3, 17, t, 12), (19, 17, t, 12))
    r(0, b, (0, 4, 16, th), (0, 22, 16, th), (2, 4, t, 20), (10, 4, t, 20), (18, 0, t, 29), (18, 12, 6, th))
    r(26, b, (19, 0, t, 14), (3, 16, 20, 2), (19, 16, t, 6), (3, 21, 20, 2), (3, 21, t, 7), (3, 26, 20, th))
    return m | ring(53, 0, 15, 14) | ring(27, b, 15, 13)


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


def letters():
    m = np.zeros((H, W), bool); k = np.kron(cells(), np.ones((3, 3), bool)); m[Y0:Y0 + k.shape[0], X0:X0 + k.shape[1]] = k
    L = Layer(); side = np.zeros_like(m)
    for i in range(1, 7): side |= move(m, 0, i)
    full = grow(m | side); L.shadow(move(full, -3, 5) & ~full); L.put(full, '#07060f'); L.put(side, '#5a1630'); L.put(move(m, 0, 1) | move(m, 0, 2), '#8e2438')
    up = np.zeros((H, W)); run = np.zeros(W)
    for y in range(H): run = np.where(m[y], run + 1, 0); up[y] = run
    v = .64 + .1 * (xx - 80) / 240 - .02 * np.minimum(up, 9) + .3 * (up <= 2) + .34 * (noise(36, 27, 3) - .5) + .22 * (noise(95, 70, 5) - .5)
    c = paint(np.clip(v, 0, .999), ['#7d7f9e', '#b7b1bd', '#e4dacb', '#f6eedd', '#fffdf4']); c[~move(m, 0, -1)] *= .84; L.put(m, c)
    return L.image()


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / 'home'; out.mkdir(parents=True, exist_ok=True)
    letters().save(out / 'logo.png'); print((W, H), (out / 'logo.png').stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main()
