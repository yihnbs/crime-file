"""첫 화면 로고에 붙은 폴리스 라인 두 줄. → game/frontend/assets/home/

tape_back.png · tape_front.png   로고 뒤와 앞을 지나는 테이프 (글자는 logo.py)
글씨와 빗금은 테이프를 따라 같이 기운다. 크게 그린 띠를 기울여 놓고 한 점씩 찍는다.

python tape.py [저장 폴더]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from title import ASSETS, HERE, rgb

FONT = HERE / 'fonts' / 'BebasNeue-Regular.ttf'
YELLOW = ['#c99a12', '#e0b116', '#efc21c', '#f6cd2c']; INK = '#14101a'; EDGE = '#0b0810'
Z = 4                                                                  # 띠를 그리는 배율


def strip(n, wd, edge, word, font, size, once, seed):
    """펼쳐 놓은 띠의 먹(검은 부분). Z배로 그린다. once = 가운데에 한 번만"""
    im = Image.new('L', (n * Z, wd * Z)); d = ImageDraw.Draw(im); f = ImageFont.truetype(str(font), size * Z); h = wd * Z
    if edge:
        b = max(5, round(wd * .15)) * Z; t = round(wd * .24) * Z
        for x in range(-h, n * Z + h, 2 * t):
            d.polygon([(x + b, 0), (x + b + t, 0), (x + t, b), (x, b)], fill=255); d.polygon([(x + b, h - b), (x + b + t, h - b), (x + t, h), (x, h)], fill=255)
    box = f.getbbox('CRIME'); y = (h - box[3] - box[1]) // 2; long = d.textlength(word, font=f)
    if once: d.text(((n * Z - long) / 2, y), word, font=f, fill=255)
    else:
        gap = ' - ' if edge else '     '; step = d.textlength(word + gap, font=f); x = -((seed * .37) % 1) * step
        while x < n * Z: d.text((x, y), word + (gap if edge else ''), font=f, fill=255); x += step
    a = np.array(im) > 127; r = np.random.default_rng(seed)                # 군데군데 벗겨진 자국
    for _i in range(n * wd // 900):
        x, y, s = r.integers(0, n * Z), r.integers(0, h), r.integers(2, 6); a[y:y + s, x:x + s * 2] = False
    return a


def tape(w, h, p, q, wd, edge, word, font, size, seed, once=False, dim=1., ends=False):
    """w×h 그림에 p에서 q까지 테이프 한 줄. ends = 양 끝이 뜯긴 자국"""
    long = np.hypot(q[0] - p[0], q[1] - p[1]); ux, uy = (q[0] - p[0]) / long, (q[1] - p[1]) / long; more = 0 if ends else 80; n = int(long) + 2 * more; ink = strip(n, wd, edge, word, font, size, once, seed)
    yy, xx = np.mgrid[0:h, 0:w]; uv = lambda x, y: ((x - p[0]) * ux + (y - p[1]) * uy + more, -(x - p[0]) * uy + (y - p[1]) * ux + wd / 2)
    u, v = uv(xx + .5, yy + .5); m = (v >= 0) & (v < wd)
    if ends: tear = np.random.default_rng(seed).integers(0, 6, (2, wd // 2 + 2)); k = np.clip(v // 2, 0, wd // 2 + 1).astype(int); m &= (u >= tear[0][k]) & (u < long - tear[1][k])
    hit = np.zeros((h, w))
    for a in (.17, .5, .83):
        for b in (.17, .5, .83):
            s, t = uv(xx + a, yy + b); hit += ink[np.clip(t * Z, 0, wd * Z - 1).astype(int), np.clip(s * Z, 0, n * Z - 1).astype(int)]
    r = np.random.default_rng(seed + 50); fold = np.interp(u, np.arange(0, n + 60, 45), r.random(len(np.arange(0, n + 60, 45))))     # 완만한 주름. 번쩍이는 광은 없다
    c = np.array([rgb(x) for x in YELLOW], float)[np.clip(((.5 + .34 * fold - .22 * v / wd) * 4).astype(int), 0, 3)]; c[hit >= 5] = rgb(INK); c[(v >= 0) & (v < 1)] *= 1.04; c[v >= wd - 2] *= .8
    out = np.zeros((h, w, 4)); g = m.copy()
    g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
    drop = 5 if wd < 80 else 9; sh = np.roll(g, drop, 0); sh[:drop] = False; out[sh] = [*rgb(EDGE), 140]; out[g] = [*rgb(EDGE), 255]; out[m, :3] = (c * dim)[m]; out[m, 3] = 255
    return Image.fromarray(out.clip(0, 255).astype('uint8'), 'RGBA')


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / 'home'; out.mkdir(parents=True, exist_ok=True)
    tape(318, 226, (14, 191), (306, 41), 24, 0, 'CRIME SCENE', FONT, 22, 4, dim=.8, ends=True).save(out / 'tape_back.png')
    tape(318, 226, (8, 98), (310, 119), 32, 1, 'KEEP OUT - CRIME SCENE - KEEP OUT', FONT, 22, 7, once=True, ends=True).save(out / 'tape_front.png')


if __name__ == '__main__':
    main()
