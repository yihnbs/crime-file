"""첫 화면 로고 「CRIME BOARD」. → game/frontend/assets/home/logo.png

신문·잡지에서 오려 붙인 협박장 글자. 한 칸 = 2px. E 에 꽂은 압정에서 보드의 첫 사진까지 빨간 실이 이어진다
글자 모양은 macOS 에 있는 글꼴을 그림으로 찍어 만든다

python logo.py [저장 폴더]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from title import ASSETS

W, H = 390, 226
PHOTO = (381, 39)                                                     # 실의 끝: 보드 사진의 압정 (home.js 의 LOGO 만큼 옮긴 자리)
FONTS = Path('/System/Library/Fonts/Supplemental')
CREAM, WHITE, RED, DARK = '#e9dfc8', '#f6f2e6', '#c92c3c', '#15121c'
SERIF, HEAVY = 'Georgia Bold.ttf', 'Arial Black.ttf'
TALL = 37                                                             # 글자 높이 (칸)
# 줄마다 (글자, 글꼴, 종이, 잉크, 기울기, 너비, 신문 잔글씨)
ROWS = [(13, 3, [('C', SERIF, CREAM, DARK, 3, 18, True), ('R', HEAVY, DARK, WHITE, -2, 18, False), ('I', SERIF, RED, WHITE, 2, 8, False), ('M', HEAVY, WHITE, DARK, -2, 22, False), ('E', SERIF, CREAM, DARK, 3, 16, True)]),
        (13, 56, [('B', HEAVY, RED, WHITE, -3, 18, False), ('O', SERIF, WHITE, DARK, 2, 19, False), ('A', HEAVY, CREAM, RED, -2, 20, True), ('R', SERIF, DARK, CREAM, 3, 18, False), ('D', HEAVY, CREAM, DARK, -2, 18, True)])]


def scrap(ch, font, paper, ink, ang, w, news, rng):
    pw, ph = w + 8, TALL + 8; im = Image.new('RGBA', (pw, ph)); d = ImageDraw.Draw(im); j = lambda: int(rng.integers(0, 2))
    d.polygon([(j(), j()), (pw // 2, j()), (pw - 1 - j(), j()), (pw - 1 - j(), ph // 2), (pw - 1 - j(), ph - 1 - j()), (pw // 2, ph - 1 - j()), (j(), ph - 1 - j()), (j(), ph // 2)], fill=paper)
    if news:
        cut = im.getchannel('A')
        for y in range(3, ph - 2, 4):
            x = 2
            while x < pw - 3:
                n = int(rng.integers(2, 6)); d.line((x, y, min(x + n, pw - 3), y), fill='#cbc0aa'); x += n + 2
        im.putalpha(cut)
    m = Image.new('L', (200, 200)); ImageDraw.Draw(m).text((40, 40), ch, font=ImageFont.truetype(str(FONTS / font), 80), fill=255)
    m = m.crop(m.getbbox()).resize((w, TALL), Image.LANCZOS).point(lambda v: 255 if v > 118 else 0)
    im.paste(Image.new('RGBA', m.size, ink), (4, 4), m)
    return im.rotate(ang, Image.NEAREST, expand=True)


def put(lay, im, x, y):
    """그림자를 깔고 붙인다"""
    s = Image.new('RGBA', im.size, (3, 3, 10, 0)); s.putalpha(im.getchannel('A').point(lambda v: 150 if v else 0))
    lay.alpha_composite(s, (x + 2, y + 3)); lay.alpha_composite(im, (x, y))


def letters():
    """글자를 다 붙인 그림과, E 조각 위에 꽂을 압정 자리"""
    lay = Image.new('RGBA', (W // 2, H // 2)); rng = np.random.default_rng(7)
    for x, y, row in ROWS:
        for i, (ch, *how) in enumerate(row):
            s = scrap(ch, *how, rng); put(lay, s, x, y + i % 2)
            if ch == 'E': pin = ((x + s.width // 2) * 2, (y + i % 2 + 3) * 2)
            x += s.width - 2
    t = Image.new('RGBA', (18, 6), (214, 196, 140, 175)); t = t.rotate(38, Image.NEAREST, expand=True); lay.alpha_composite(t, (13 - t.width // 2 + 3, 3 - t.height // 2 + 4))
    return lay.resize((W, H), Image.NEAREST), pin


def thread(im, p, q, sag=9):
    d = ImageDraw.Draw(im); at = lambda k: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k + sag * 4 * k * (1 - k)); pts = [at(i / 60) for i in range(61)]
    for dy, c in ((3, '#1c0a10'), (1, '#b3202f'), (0, '#ff4a4f')): d.line([(x, y + dy) for x, y in pts], fill=c)
    for x, y in (p, q): d.rectangle((x - 3, y - 2, x + 3, y + 4), fill='#5a1018'); d.rectangle((x - 3, y - 3, x + 2, y + 2), fill='#e03a44'); d.rectangle((x - 2, y - 2, x - 1, y - 1), fill='#ffb0a8')
    return im


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / 'home'; out.mkdir(parents=True, exist_ok=True)
    im, pin = letters(); thread(im, pin, PHOTO).save(out / 'logo.png')


if __name__ == '__main__':
    main()
