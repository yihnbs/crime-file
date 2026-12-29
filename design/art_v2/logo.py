"""첫 화면 로고 「크라임 파일」: 폴리스 라인을 두 줄 친 글자. → game/frontend/assets/home/

세 장이 같은 크기라 같은 자리에 차례로 겹치면 된다. 따로 있어야 테이프가 붙는 움직임을 만들 수 있다 (js/ui/home.js)
tape_back.png   글자 뒤를 지나가는 테이프
logo.png        글자 (home.py 와 같은 획, 한 칸 = 3px. 낡은 칠 얼룩은 1px)
tape_front.png  글자 앞을 지나가는 테이프. 글씨는 한 자씩 똑바로 찍어서 끊기지 않는다

python logo.py [저장 폴더]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from title import ASSETS, HERE, rgb

W, H = 318, 226
X0, Y0 = 30, 6                                                        # 글자가 시작하는 자리
GAP = 9                                                               # 두 줄 사이 (칸)
BACK = dict(p=(14, 191), q=(306, 41), wd=17, sag=3, seed=4, dim=.74)    # 테이프의 양 끝, 폭, 처짐
FRONT = dict(p=(10, 101), q=(308, 133), wd=20, sag=3, seed=7, dim=1.)
YELLOW = ['#9a6a24', '#b98228', '#cf972d', '#dba636', '#e2b043']       # 광을 뺀 비닐
K11 = ImageFont.truetype(str(HERE / 'fonts' / 'Galmuri11.ttf'), 12)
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


def tape(words, p, q, wd, sag, seed, dim):
    """words = [(왼쪽 x, 글)]. '/' 는 빗금"""
    f = lambda x: p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]) + sag * 4 * ((x - p[0]) / (q[0] - p[0])) * (1 - (x - p[0]) / (q[0] - p[0]))
    tear = np.random.default_rng(seed).integers(0, 5, (2, H // 2 + 1)).repeat(2, 1); mid = np.round(f(xx[0])).astype(int); half = wd // 2
    v = yy - mid[None]; m = (np.abs(v) <= half) & (xx >= p[0] + tear[0][:H, None]) & (xx <= q[0] - tear[1][:H, None])
    shade = .66 + .16 * (noise(15, 4, seed) - .5) * 2 + .1 * np.sin((xx + v * .7) / 11 + seed) - .1 * v / half            # 잔주름만
    c = paint(np.clip(shade, 0, .999), YELLOW); c[v == -half] = c[v == -half] * .55 + np.array(rgb('#f0c868')) * .45; c[v >= half - 1] *= .78
    L = Layer(); o = grow(m); L.shadow(move(o, -2, 5) & ~o, .5); L.put(o, '#120c18'); L.put(m, c * dim)
    ink = Image.new('1', (W, H)); d = ImageDraw.Draw(ink); d.fontmode = '1'
    for x, s in words:
        for ch in s:
            n = 12 if ch == '/' else round(d.textlength(ch, font=K11)); y = int(mid[min(W - 1, x + n // 2)])
            if ch == '/':
                for j in range(-5, 6): d.line((x + 5 - j // 2, y + j, x + 8 - j // 2, y + j), fill=1)
            else:
                b = K11.getmask(ch, mode='1').getbbox() if ch != ' ' else None
                if b: d.text((x, y - 6), ch, font=K11, fill=1); d.text((x + 1, y - 6), ch, font=K11, fill=1) if ord(ch) < 999 else None
            x += n + (1 if ord(ch) < 999 and ch not in ' /' else 0)
    L.put(np.array(ink) & m, '#1c1524'); return L.image()


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / 'home'; out.mkdir(parents=True, exist_ok=True)
    tape([(264, '수사중')], **BACK).save(out / 'tape_back.png'); letters().save(out / 'logo.png')
    tape([(24, '출입금지'), (83, '/'), (108, 'CRIME FILE'), (200, '/'), (224, '출입금지'), (284, '/')], **FRONT).save(out / 'tape_front.png')
    print((W, H), sum((out / f'{n}.png').stat().st_size for n in ('tape_back', 'logo', 'tape_front')) // 1024, 'KB')


if __name__ == '__main__':
    main()
