"""켤 때 화면을 가로지르는 폴리스 라인들과, 첫 화면 로고에 붙은 테이프 두 줄. → game/frontend/assets/home/

line_0.png …    화면 폭(640)짜리 테이프 한 줄씩. 뒤로 갈수록 나중에 붙는다. 마지막 한 줄에 게임 이름이 크게 적힌다
lines.json      줄마다 놓일 높이와 양 끝 (js/ui/home.js 의 splash 가 읽는다)
tape_back.png · tape_front.png   로고 뒤와 앞을 지나는 테이프 (글자는 logo.py)

글씨와 빗금은 테이프를 따라 같이 기운다. 크게 그린 띠를 기울여 놓고 한 점씩 찍는다.
이름을 바꾸려면 NAME 만 고치고 다시 돌린다.
python lines.py [저장 폴더]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from title import ASSETS, HERE, rgb

NAME = 'CRIME FILE'
BOLD, SLIM = HERE / 'fonts' / 'Anton-Regular.ttf', HERE / 'fonts' / 'BebasNeue-Regular.ttf'      # 굵은 글씨 · 가는 글씨 (빗금 테두리가 있는 줄과 작은 줄)
YELLOW = ['#c99a12', '#e0b116', '#efc21c', '#f6cd2c']; INK = '#14101a'; EDGE = '#0b0810'
W, PAD, Z = 640, 170, 4                                                # 화면 폭, 위아래 여유, 띠를 그리는 배율
# (왼쪽 끝 높이, 오른쪽 끝 높이, 폭, 빗금 테두리, 글)
LINES = [(50, 300, 48, 0, 'CRIME SCENE'), (335, 45, 50, 1, 'POLICE LINE - KEEP OUT'), (110, 0, 44, 0, 'CRIME SCENE'), (240, 352, 48, 1, 'KEEP OUT - DO NOT CROSS'),
         (6, 26, 48, 1, 'KEEP OUT - CRIME SCENE'), (356, 330, 46, 0, 'CRIME SCENE'), (-40, 140, 46, 1, 'POLICE LINE - DO NOT CROSS'), (390, 215, 50, 0, 'CRIME SCENE'),
         (140, 20, 48, 1, 'POLICE LINE - KEEP OUT'), (232, 392, 48, 0, 'CRIME SCENE'), (222, 138, 112, 1, NAME)]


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
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / 'home'; out.mkdir(parents=True, exist_ok=True); info = []; all_ = Image.new('RGBA', (W, 360), '#04050d')
    for i, (y0, y1, wd, edge, word) in enumerate(LINES):
        big = word == NAME; im = tape(W, 360 + 2 * PAD, (0, y0 + PAD), (W, y1 + PAD), wd, edge, word, BOLD if big or not edge else SLIM, round(wd * (.68 if big else .72)), i + 1, big, dim=1 if big else .86 + .012 * i)
        top, bot = im.getbbox()[1], im.getbbox()[3]; im = im.crop((0, top, W, bot)); top -= PAD
        im.quantize(64, method=Image.Quantize.FASTOCTREE).save(out / f'line_{i}.png', optimize=True); info.append(dict(top=top, y0=y0, y1=y1, wide=wd))
        full = Image.new('RGBA', (W, 360)); full.paste(im, (0, top)); all_.alpha_composite(full)
    (out / 'lines.json').write_text(json.dumps(info) + '\n')
    tape(318, 226, (14, 191), (306, 41), 24, 0, 'CRIME SCENE', SLIM, 22, 4, dim=.8, ends=True).save(out / 'tape_back.png')
    tape(318, 226, (8, 103), (310, 135), 32, 1, f'  KEEP OUT - {NAME} - KEEP OUT', SLIM, 22, 7, once=True, ends=True).save(out / 'tape_front.png')
    if len(sys.argv) > 1: all_.resize((1280, 720), 0).save(out / '다붙은모습.png')
    print(len(info), sum((out / f'line_{i}.png').stat().st_size for i in range(len(info))) // 1024, 'KB')


if __name__ == '__main__':
    main()
