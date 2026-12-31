"""첫 화면 로고 「WHO LIED?」 → game/frontend/assets/home/

logo.png      매달린 전등이 큼직한 도트 글자를 비춘다
logo_off.png  전등이 꺼졌을 때. 첫 화면의 불이 깜빡일 때와 켤 때 손전등이 훑는 동안 쓴다 (home.js)

작은 판(130×76)에 한 칸씩 그리고 3배로 키운다. python logo.py [저장 폴더]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from title import ASSETS

K, W, H = 3, 130, 76
CX = 45                                               # 전등과 글자의 가운데
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
CREAM = ['#fff0c8', '#d2cdb6', '#a9b0b0', '#7d8a94', '#5d6a78']      # 빛을 받는 위 → 어두운 아래
RED = ['#d04a4c', '#b83c42', '#93303a', '#6e2632', '#54202c']
CREAM_OFF = ['#5c6874', '#525e6a', '#495460', '#3f4a56', '#36404c']     # 전등이 꺼졌을 때
RED_OFF = ['#7a2f38', '#6d2933', '#60252f', '#53212b', '#471d27']
T = 21                                                # 글자 높이


def box(d, *r):
    for x0, y0, x1, y1 in r: d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=255)


def cut(d, *p):
    for x, y in p: d.point((x, y), fill=0)


def corners(d, w, h, tl=0, tr=0, bl=0, br=0):
    """모서리를 계단으로 깎는다"""
    for n, sx, sy in ((tl, 0, 0), (tr, 1, 0), (bl, 0, 1), (br, 1, 1)):
        for i in range(n):
            for j in range(n - i): d.point((w - 1 - i if sx else i, h - 1 - j if sy else j), fill=0)


def glyph(ch):
    w = {'W': 21, 'H': 15, 'O': 14, 'L': 13, 'I': 7, 'E': 13, 'D': 14, '?': 12}[ch]
    im = Image.new('L', (w, T)); d = ImageDraw.Draw(im); s = 5
    if ch == 'W':
        for y in range(T):                            # 아래로 갈수록 안으로 모이고, 가운데 봉우리는 밑에서만 붙는다
            k = min(3, y // 5)
            box(d, (k, y, k + s, y + 1), (w - k - s, y, w - k, y + 1))
            if y >= 6: box(d, (9, y, 12, y + 1))
            if y >= 14: box(d, (k + s, y, w - k - s, y + 1))
            if y >= 16: d.point((10, y), fill=0)
        box(d, (0, 0, 6, 3), (w - 6, 0, w, 3))
    elif ch == 'H':
        box(d, (0, 0, s, T), (w - s, 0, w, T), (0, 8, w, 12))
    elif ch == 'O':
        box(d, (0, 0, w, T)); corners(d, w, T, 2, 2, 2, 2); d.rectangle((s, 4, w - s - 1, T - 5), fill=0)
        for p in ((s, 4), (w - s - 1, 4), (s, T - 5), (w - s - 1, T - 5)): d.point(p, fill=255)
    elif ch == 'L':
        box(d, (1, 0, 1 + s, T), (0, 0, 7, 3), (0, T - 4, w, T), (w - 3, T - 5, w, T)); corners(d, w, T, br=1)
    elif ch == 'I':
        box(d, (1, 0, 1 + s, T), (0, 0, w, 3), (0, T - 3, w, T))
    elif ch == 'E':
        box(d, (1, 0, 1 + s, T), (0, 0, w, 4), (0, T - 4, w, T), (1, 8, w - 2, 12), (w - 2, 0, w, 5), (w - 2, T - 5, w, T))
    elif ch == 'D':
        box(d, (1, 0, w, T), (0, 0, 3, 3), (0, T - 3, 3, T)); corners(d, w, T, tr=3, br=3); d.rectangle((1 + s, 4, w - s - 1, T - 5), fill=0)
        for p in ((w - s - 1, 4), (w - s - 1, T - 5)): d.point(p, fill=255)
    else:
        box(d, (0, 0, w, 11)); corners(d, w, 40, tl=2, tr=2); d.rectangle((s - 1, 4, w - s - 1, 6), fill=0); d.rectangle((0, 7, 3, 12), fill=0)
        d.rectangle((s - 1, 7, w - s - 1, 7), fill=0)
        for y in range(8, 12): x = w - s - (y - 7); d.rectangle((0, y, x - 1, y), fill=0); d.rectangle((x, y, min(w - 1, x + 5), y), fill=255); d.rectangle((min(w, x + 6), y, w, y), fill=0)
        box(d, (4, 11, 9, 15), (4, T - 4, 9, T))
    return im


def write(im, word, x, y, on, gap=2):
    for ch in word:
        g = glyph(ch); ramp = (RED if on else RED_OFF) if ch == '?' else CREAM if on else CREAM_OFF
        for j in range(T):
            for i in range(g.width):
                if not g.getpixel((i, j)): continue
                v = j / (T - 1) * 4.6; step = int(v)       # 이웃한 두 색만, 바뀌는 자리의 두 줄에서만 섞는다
                if v - step > .6 and (i + j + x) % 2: step += 1
                step = max(0, min(4, step - (j < 8)))
                im.putpixel((x + i, y + j), tuple(bytes.fromhex(ramp[step][1:])) + (255,))
        x += g.width + gap


def width(word, gap=2): return sum(glyph(c).width for c in word) + gap * (len(word) - 1)


def light(im):
    """전등 아래로 퍼지는 빛. 단계가 정해진 색을 체크무늬로 섞어 아래로 갈수록 사라진다"""
    top = 17
    for y in range(top, H - 2):
        k = (y - top) / (H - 2 - top); half = 13 + (y - top) * .56
        for x in range(int(CX - half), int(CX + half) + 1):
            if not 0 <= x < 91: continue
            edge = 1 - abs(x - CX) / (half + 1)
            v = (1 - k) ** 1.5 * (.45 + .75 * edge)
            t = (BAYER[y % 4][x % 4] + .5) / 16
            tone = ['#0d1222', '#171b2a', '#262834', '#3a3a40', '#55524e']
            n = int(v * 5 + t) - 1
            if n >= 0: im.putpixel((x, y), tuple(bytes.fromhex(tone[min(n, 4)][1:])) + (255,))


def lamp(d, on):
    r = lambda x0, y0, x1, y1, c: d.rectangle((CX + x0, y0, CX + x1, y1), fill=c)
    r(0, 0, 0, 3, '#4c5a68')                                                   # 줄
    r(-1, 3, 1, 4, '#2c3846'); r(-1, 3, -1, 4, '#6d7c88')
    r(-3, 5, 3, 6, '#22303e'); r(-2, 5, -2, 6, '#7f8e98'); r(-4, 7, 4, 7, '#33424f')
    for y, h in ((8, 6), (9, 9), (10, 11), (11, 12), (12, 13), (13, 13)):       # 갓
        r(-h, y, h, y, '#1a2533'); r(-h, y, -h, y, '#5b6b78'); r(h, y, h, y, '#3a4856')
    r(-6, 8, 6, 8, '#3f4e5c'); r(-6, 9, -4, 9, '#8d9ba3'); r(-8, 10, -6, 10, '#8d9ba3'); r(-9, 11, -8, 11, '#6d7c88')
    r(-13, 14, 13, 14, '#5b6b78')
    rim, inner, bulb, tip = ('#d9c48c', '#a8976c', '#fff6d8', '#f3dfa4') if on else ('#2a3542', '#1e2833', '#6a747c', '#4c565f')
    r(-13, 15, 13, 15, rim); r(-11, 16, 11, 16, inner)                          # 갓 안쪽과 전구
    r(-5, 14, 5, 16, bulb); r(-4, 17, 4, 17, bulb); r(-3, 18, 3, 18, tip)


def logo(on):
    im = Image.new('RGBA', (W, H))
    if on:
        light(im)
        for x, y in ((CX - 14, 21), (CX + 12, 20)): im.putpixel((x, y), (243, 226, 184, 255))      # 떠다니는 먼지
    lamp(ImageDraw.Draw(im), on)
    for word, y in (('WHO', 26), ('LIED?', 50)): write(im, word, CX - width(word) // 2, y, on)
    return im.resize((W * K, H * K), 0)


if __name__ == '__main__':
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / 'home'
    logo(True).save(out / 'logo.png'); logo(False).save(out / 'logo_off.png')
