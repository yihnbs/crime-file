"""「WHO LIED?」 로고 시안 세 가지 (1 어긋난 증언, 2 협박장과 용의자, 3 찢긴 협박장) → 로고1.png ~ 로고3.png (390×226 투명 PNG, 한 칸 = 2px, 실만 1px)

자리와 실 끝은 지금 로고(design/art_v2/logo.py)와 같다. 게임 폴더에는 아무것도 쓰지 않는다
python -B 그리기.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).parent
W, H = 390, 226
PHOTO = (381, 39)                                     # 실의 끝: 보드 첫 사진의 압정
FONTS = Path('/System/Library/Fonts/Supplemental')
CREAM, WHITE, RED, DARK, DEEP = '#e9dfc8', '#f6f2e6', '#c92c3c', '#15121c', '#7a1826'
HEAVY, SERIF = 'Arial Black.ttf', 'Georgia Bold.ttf'
GRID = (W // 2, H // 2)


def glyph(ch, font, w, h):
    """글꼴을 w×h 칸의 딱딱한 도트 마스크로"""
    m = Image.new('L', (400, 300)); ImageDraw.Draw(m).text((60, 60), ch, font=ImageFont.truetype(str(FONTS / font), 120), fill=255)
    return m.crop(m.getbbox()).resize((w, h), Image.LANCZOS).point(lambda v: 255 if v > 118 else 0)


def grow(m, n=1):
    return m.filter(ImageFilter.MaxFilter(2 * n + 1))


def fill(lay, mask, color, at=(0, 0)):
    lay.paste(Image.new('RGBA', mask.size, color), at, mask)


def shadow(lay, dx=2, dy=3, a=165):
    s = Image.new('RGBA', lay.size, (3, 3, 10, 0)); s.putalpha(lay.getchannel('A').point(lambda v: a if v else 0))
    out = Image.new('RGBA', lay.size); out.alpha_composite(s, (dx, dy)); out.alpha_composite(lay)
    return out


def pin(d, x, y):
    d.rectangle((x - 3, y - 2, x + 3, y + 4), fill='#5a1018'); d.rectangle((x - 3, y - 3, x + 2, y + 2), fill='#e03a44'); d.rectangle((x - 2, y - 2, x - 1, y - 1), fill='#ffb0a8')


def speckless(im):
    """돌리면서 떨어져 나온 외톨이 점을 지운다"""
    a = np.array(im); on = np.pad(a[..., 3] > 0, 1)
    near = on[:-2, 1:-1].astype(int) + on[2:, 1:-1] + on[1:-1, :-2] + on[1:-1, 2:]
    a[on[1:-1, 1:-1] & (near <= 1)] = 0
    return Image.fromarray(a)


def finish(lay, start, sag=8):
    """두 배로 키우고, start(칸)의 압정에서 첫 사진까지 실을 잇는다"""
    im = lay.resize((W, H), Image.NEAREST); d = ImageDraw.Draw(im)
    p, q = (start[0] * 2, start[1] * 2), PHOTO
    at = lambda k: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k + sag * 4 * k * (1 - k))
    pts = [at(i / 60) for i in range(61)]
    for dy, c in ((3, '#1c0a10'), (1, '#b3202f'), (0, '#ff4a4f')):
        d.line([(x, y + dy) for x, y in pts], fill=c)
    pin(d, *p); pin(d, *q)
    return im


# ───────── 1. 어긋난 증언: LIED 만 잘려 살짝 어긋난다 ─────────
def solid(w, h, *shapes):
    """(색, 점들) 차례로 칠한 마스크. LIED 는 글꼴 대신 칸을 직접 정해 가장자리가 깔끔하다"""
    m = Image.new('L', (w, h)); d = ImageDraw.Draw(m)
    for v, pts in shapes:
        d.polygon(pts, fill=v)
    return m


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def paint(mask, color, edge):
    """글자 한 벌: 색 + 아래 두 칸 어두운 두께"""
    im = Image.new('RGBA', GRID); fill(im, mask, color)
    up = Image.new('L', GRID); up.paste(mask, (0, -2))
    fill(im, ImageChops.subtract(mask, up), edge)
    return im


def torn():
    top = Image.new('L', GRID); qm = Image.new('L', GRID)
    x = 19
    for ch, w in (('W', 55), ('H', 31), ('O', 35)):
        top.paste(glyph(ch, HEAVY, w, 43), (x, 7)); x += w + 3
    letters = (
        (24, solid(24, 43, (255, [(0, 0), (9, 0), (9, 33), (23, 33), (23, 42), (0, 42)]))),
        (11, solid(11, 43, (255, box(0, 0, 10, 42)))),
        (23, solid(23, 43, (255, [(0, 0), (22, 0), (22, 9), (10, 9), (10, 17), (20, 17), (20, 25), (10, 25), (10, 33), (22, 33), (22, 42), (0, 42)]))),
        (29, solid(29, 43, (255, [(0, 0), (15, 0), (21, 2), (25, 6), (27, 11), (28, 17), (28, 25), (27, 31), (25, 36), (21, 40), (15, 42), (0, 42)]),
                   (0, [(10, 9), (14, 9), (17, 12), (18, 17), (18, 25), (17, 30), (14, 33), (10, 33)]))))
    above = Image.new('RGBA', GRID); below = Image.new('RGBA', GRID); lip = Image.new('L', GRID)
    x = 20
    for (w, m), cut in zip(letters, (73, 72, 71, 70)):           # 글자마다 곧게 자르고, E 의 윗획과 가운데 획 사이를 지난다
        one = Image.new('L', GRID); one.paste(m, (x, 58)); im = paint(one, CREAM, '#b9ab90')
        hi = one.copy(); ImageDraw.Draw(hi).rectangle((0, cut, GRID[0], GRID[1]), fill=0)
        lo = ImageChops.subtract(one, hi)
        above.paste(im, (-1, -1), hi); below.paste(im, (1, 0), lo)
        lip.paste(255, (x + 1, cut, x + 1 + w, cut + 1), lo.crop((x, cut, x + w, cut + 1)))
        x += w + 4
    fill(below, lip, '#ff4a4f')
    qm.paste(glyph('?', HEAVY, 23, 45), (x - 1, 57))
    body = Image.new('RGBA', GRID)
    for im in (paint(top, CREAM, '#b9ab90'), above, below, paint(qm, RED, DEEP)):
        body.alpha_composite(im)
    ink = body.getchannel('A').point(lambda v: 255 if v else 0)
    lay = Image.new('RGBA', GRID)
    fill(lay, grow(ink, 2).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3)), DARK)     # 한 칸짜리 구멍은 메운다
    lay.alpha_composite(body)
    return finish(shadow(lay), (138, 11), 7)


# ───────── 2. 오려 붙인 글자 + O 안의 용의자 ─────────
def scrap(ch, font, paper, ink, ang, w, h, news, rng, art=None, pad=3):
    pw, ph = w + 2 * pad, h + 6; im = Image.new('RGBA', (pw, ph)); d = ImageDraw.Draw(im); j = lambda: int(rng.integers(0, 2))
    d.polygon([(j(), j()), (pw // 2, j()), (pw - 1 - j(), j()), (pw - 1 - j(), ph // 2), (pw - 1 - j(), ph - 1 - j()), (pw // 2, ph - 1 - j()), (j(), ph - 1 - j()), (j(), ph // 2)], fill=paper)
    if news:
        for y in range(3, ph - 2, 4):
            x = 2
            while x < pw - 3:
                n = int(rng.integers(2, 6)); d.line((x, y, min(x + n, pw - 3), y), fill='#cbc0aa'); x += n + 2
    if art:
        art(im)
    else:
        fill(im, glyph(ch, font, w, h), ink, (pad, 3))
    return speckless(im.rotate(ang, Image.NEAREST, expand=True))


def suspect_o(im):
    """글자 O 그대로. 구멍 가운데에 작은 옆얼굴이 고리에 닿지 않게 앉는다"""
    d = ImageDraw.Draw(im)
    d.ellipse((3, 3, 38, 42), fill=DARK)
    d.ellipse((11, 10, 30, 35), fill=WHITE)
    pts = [(6, 0), (9, 0), (11, 3), (11, 7), (9, 10), (9, 12), (12, 15), (1, 15), (4, 12), (4, 10), (2, 10), (2, 8), (0, 8), (2, 5), (2, 3), (4, 1)]
    d.polygon([(15 + x, 15 + y) for x, y in pts], fill=RED)


def cutout():
    rng = np.random.default_rng(11); lay = Image.new('RGBA', GRID)

    def put(s, x, y):
        one = Image.new('RGBA', GRID); one.paste(s, (x, y), s); lay.alpha_composite(shadow(one))

    put(scrap('W', 'Arial Bold.ttf', CREAM, DARK, 3, 43, 40, True, rng), 16, 6)
    put(scrap('H', SERIF, DARK, WHITE, -3, 28, 40, False, rng), 63, 7)
    o = scrap('O', None, WHITE, DARK, 2, 36, 40, False, rng, suspect_o); put(o, 99, 3)
    x = 17
    for ch, f, paper, ink, ang, w, news, dy in (('L', HEAVY, RED, WHITE, -2, 19, False, 1), ('I', SERIF, WHITE, DARK, 3, 12, True, 0), ('E', HEAVY, CREAM, RED, -3, 19, False, 2),
                                                ('D', SERIF, DARK, CREAM, 2, 23, False, 0), ('?', HEAVY, WHITE, RED, -4, 19, False, 1)):
        s = scrap(ch, f, paper, ink, ang, w, 41, news, rng); put(s, x, 56 + dy); x += s.width - 1
    t = Image.new('RGBA', (18, 6), (214, 196, 140, 175)).rotate(38, Image.NEAREST, expand=True); lay.alpha_composite(t, (10, 3))
    return finish(lay, (136, 8), 7)


# ───────── 3. 찢긴 협박장: LIED 쪽 종이가 가로로 찢겨 어긋나고 틈이 빨갛다 ─────────
def ripped():
    rng = np.random.default_rng(11); lay = Image.new('RGBA', GRID)

    def put(to, s, x, y):
        one = Image.new('RGBA', GRID); one.paste(s, (x, y), s); to.alpha_composite(shadow(one))

    put(lay, scrap('W', 'Arial Bold.ttf', CREAM, DARK, 3, 43, 40, True, rng), 16, 6)
    put(lay, scrap('H', SERIF, DARK, WHITE, -3, 28, 40, False, rng), 63, 7)
    put(lay, scrap('O', HEAVY, WHITE, DARK, 2, 34, 40, False, rng), 100, 4)
    row = Image.new('RGBA', GRID); x = 17                          # LIED 는 종이끼리 붙여 놓고 한 번에 찢는다
    for ch, f, paper, ink, ang, w, pad, news in (('L', HEAVY, CREAM, DARK, -2, 17, 4, False), ('I', SERIF, DARK, WHITE, 3, 11, 4, False),
                                                 ('E', HEAVY, WHITE, DARK, -2, 16, 5, True), ('D', SERIF, CREAM, DARK, 2, 21, 4, False)):
        s = scrap(ch, f, paper, ink, ang, w, 41, news, rng, pad=pad); row.paste(s, (x, 57), s); x += s.width - 1
    r = np.random.default_rng(5); xs = list(range(0, GRID[0] + 6, 4))
    cut = [(i, 72 - round((i - 17) * 2 / 120) + (-1, 1, 0, 1, -1, 0)[k % 6] + int(r.integers(0, 2))) for k, i in enumerate(xs)]
    up = Image.new('L', GRID); ImageDraw.Draw(up).polygon([(0, 0)] + cut + [(GRID[0], 0)], fill=255)
    a = row.getchannel('A')
    halves = []
    near = Image.new('L', GRID); ImageDraw.Draw(near).line(cut, fill=255, width=7)          # 속살은 찢긴 선 근처에만
    for part, dx, dy, edge in ((ImageChops.multiply(a, up), -1, -2, 1), (ImageChops.subtract(a, up), 1, 2, -1)):
        piece = row.copy(); piece.putalpha(part)
        lip = Image.new('L', GRID); lip.paste(part, (0, -edge))                       # 찢긴 면에 드러난 흰 종이 속살 한 칸
        fill(piece, ImageChops.multiply(ImageChops.subtract(part, lip), near), '#cbc0aa')
        moved = Image.new('RGBA', GRID); moved.paste(piece, (dx, dy)); halves.append(moved)
    torn_row = Image.new('RGBA', GRID)
    for dy, color in ((0, RED), (-2, DEEP)):                                          # 벌어진 틈 안: 위는 그늘진 빨강
        gap = Image.new('L', GRID); ImageDraw.Draw(gap).line([(i, y + dy) for i, y in cut], fill=255, width=5 if dy == 0 else 2)
        fill(torn_row, ImageChops.multiply(a, gap), color)
    for half in halves:
        torn_row.alpha_composite(half)
    lay.alpha_composite(shadow(speckless(torn_row)))
    put(lay, scrap('?', HEAVY, WHITE, RED, -4, 19, 41, False, rng), x + 1, 57)
    t = Image.new('RGBA', (18, 6), (214, 196, 140, 175)).rotate(38, Image.NEAREST, expand=True); lay.alpha_composite(t, (10, 3))
    return finish(lay, (136, 9), 7)


if __name__ == '__main__':
    for n, f in enumerate((torn, cutout, ripped), 1):
        f().save(HERE / f'로고{n}.png')
