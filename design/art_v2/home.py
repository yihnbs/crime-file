"""메인 화면 「크라임 파일」 그림 (640×360) → game/frontend/assets/home/

logo.png  두 줄 로고 (글꼴 없이 24×29칸 격자에 찍는다. 한 칸 = 3px). 이름을 바꾸려면 logo() 의 글자만 다시 찍으면 된다
wall.png  어두운 벽과 수사 보드. 사건 그림(assets/cases)을 사진으로 꽂고 빨간 실로 잇는다. 마지막 한 장은 비어 있다
dim.png   전등이 깜빡일 때 덮는 어둠

python home.py [저장 폴더]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from title import ASSETS, B4, finish, noise, ramp, rgb

W, H = 640, 360
R = np.random.default_rng(4)
LAMP = (446, 40)
BOARD = (268, 14, 356, 328)
PHOTOS = {'ipo': (288, 38, 62, 48), 'witness': (462, 66, 50, 40), 'village': (314, 196, 64, 58)}      # x, y, 원본에서 자를 왼쪽 위
PW, PH = 134, 92


def logo():
    h, w, t, th = 29, 24, 4, 3
    g = lambda: np.zeros((h, w), bool)

    def r(m, *boxes):
        for x, y, rw, rh in boxes:
            m[y:y + rh, x:x + rw] = True

    def ring(m, x, y, rw, rh, c):
        def cut(x, y, rw, rh, c):
            k = g()
            for i in range(rh):
                e = max(0, c - i, c - (rh - 1 - i)); k[y + i, x + e:x + rw - e] = True
            return k
        m |= cut(x, y, rw, rh, c) & ~cut(x + t, y + th, rw - 2 * t, rh - 2 * th, c - 2)

    keu, ra, im, pa, il = g(), g(), g(), g(), g()
    r(keu, (2, 1, 20, th), (18, 1, t, 18), (2, 9, 18, th), (0, 24, 24, th))
    r(ra, (0, 3, 14, th), (10, 3, t, 11), (0, 12, 14, th), (0, 12, t, 13), (0, 22, 15, th), (17, 0, t, 29), (17, 12, 7, th))
    ring(im, 1, 0, 15, 14, 3); r(im, (19, 0, t, 15), (3, 17, 20, th), (3, 26, 20, th), (3, 17, t, 12), (19, 17, t, 12))
    r(pa, (0, 4, 16, th), (0, 22, 16, th), (2, 4, t, 20), (10, 4, t, 20), (18, 0, t, 29), (18, 12, 6, th))
    ring(il, 1, 0, 15, 13, 3); r(il, (19, 0, t, 14), (3, 16, 20, 2), (19, 16, t, 6), (3, 21, 20, 2), (3, 21, t, 7), (3, 26, 20, th))
    gap = lambda n: np.zeros((h, n), bool)
    one = np.hstack([keu, gap(2), ra, gap(2), im]); two = np.hstack([pa, gap(2), il]); two = np.hstack([two, np.zeros((h, one.shape[1] - two.shape[1]), bool)])
    return finish(np.pad(np.vstack([one, np.zeros((6, one.shape[1]), bool), two]), 3))


def wall():
    yy, xx = np.mgrid[0:H, 0:W].astype(float); bx, by, bw, bh = BOARD
    light = np.clip(1 - np.hypot((xx - LAMP[0]) / 1.25, (yy - LAMP[1]) * 0.86) / 300, 0, 1)
    a = ramp(light * 0.75 + noise(W, H, 40, 24) * 0.06, ['#04050d', '#070a18', '#0b1024', '#121936', '#1b2549'])
    grain = noise(W, H, 210, 120) * 0.16 + R.random((H, W)) * 0.1
    cork = ramp(np.clip(light ** 1.3 * 0.95 + grain - 0.1, 0, 1), ['#0d0a12', '#1c141c', '#33222a', '#523636', '#775043', '#9a6d50'])
    a[by:by + bh, bx:bx + bw] = cork[by:by + bh, bx:bx + bw]
    im = Image.fromarray(a); d = ImageDraw.Draw(im)

    def box(x, y, w, h, c): d.rectangle((x, y, x + w - 1, y + h - 1), fill=rgb(c))

    def tone(x, y, colors):                                       # 전등에서 멀수록 어둡다
        v = np.clip(light[min(H - 1, int(y)), min(W - 1, int(x))] * 1.25, 0, 0.999); return colors[int(v * len(colors))]
    PAPER = ['#4f5068', '#77768a', '#a8a3a8', '#d2cabc', '#f1ede2']
    for x, y, w, h in [(bx - 6, by - 6, bw + 12, 6), (bx - 6, by + bh, bw + 12, 6), (bx - 6, by, 6, bh), (bx + bw, by, 6, bh)]:
        box(x, y, w, h, '#241a26')
    box(bx - 6, by - 6, bw + 12, 1, '#5a4048'); box(bx, by, bw, 2, '#0a0810'); box(bx, by, 2, bh, '#0a0810')

    def paper(x, y, w, h, tint=None):
        box(x + 3, y + 3, w, h, '#0d0a12')
        c = tint or tone(x + w / 2, y + h / 2, PAPER); box(x, y, w, h, c)

    def rows(x, y, w, n, step=4, c='#5c5a6c'):
        for i in range(n):
            q = x
            end = x + w - (int(R.integers(4, 16)) if i == n - 1 else int(R.integers(0, 5)))
            while q < end:
                k = min(int(R.integers(4, 12)), end - q); box(q, y + i * step, k, 1, c); q += k + 2

    # 종이들: 신문 조각, 지문 카드, 쪽지, 지도
    paper(432, 24, 56, 34); box(437, 28, 38, 4, '#3a3646'); rows(437, 36, 46, 5)
    paper(562, 24, 50, 34); rows(567, 30, 40, 6)
    paper(278, 146, 48, 40); rows(283, 152, 38, 8)
    paper(570, 172, 46, 52); rows(575, 178, 36, 2)
    for k in range(3, 15, 2):                                     # 지문
        d.ellipse((593 - k * 0.8, 204 - k, 593 + k * 0.8, 204 + k), outline=rgb('#4a4658'))
    box(592, 212, 3, 8, tone(593, 204, PAPER))
    paper(470, 178, 40, 34, '#c9a24e'); rows(475, 184, 30, 6, c='#6b4a26')
    paper(286, 300, 70, 34); rows(291, 306, 58, 7)

    pins = []
    for name, (x, y, cx, cy) in PHOTOS.items():
        src = Image.open(ASSETS / 'cases' / f'{name}.png').convert('RGBA')
        if name == 'ipo': sky = Image.open(ASSETS / 'cases' / 'ipo_b.png').convert('RGBA'); sky.alpha_composite(src); src = sky      # 창밖은 따로 있다
        src = src.convert('RGB').crop((cx, cy, cx + PW, cy + PH))
        paper(x, y, PW + 10, PH + 20); im.paste(src, (x + 5, y + 5)); pins.append((x + (PW + 10) // 2, y + 1))
    x, y = 510, 236                                               # 아직 모르는 사건
    paper(x, y, 74, 88); box(x + 5, y + 5, 64, 64, '#0b0e1e'); pins.append((x + 37, y + 1))
    q = ['.####.', '##..##', '....##', '...##.', '..##..', '..##..', '......', '..##..', '..##..']
    for j, row in enumerate(q):
        for i, c in enumerate(row):
            if c == '#': box(x + 25 + i * 4, y + 19 + j * 4, 4, 4, '#a8263f')

    def string(p, r_, sag):
        n = int(max(abs(r_[0] - p[0]), abs(r_[1] - p[1]))); prev = None
        for i in range(n + 1):
            k = i / n; px = round(p[0] + (r_[0] - p[0]) * k); py = round(p[1] + (r_[1] - p[1]) * k + sag * 4 * k * (1 - k))
            box(px + 1, py + 3, 1, 1, '#120c14'); box(px, py, 2, 1, '#ff4d55' if light[min(H - 1, py), min(W - 1, px)] > 0.45 else '#b52a40')
    ipo, wit, vil, unk = pins
    for a_, b_, s_ in [(ipo, wit, 7), (ipo, vil, 5), (wit, vil, 10), (wit, unk, 6), (vil, unk, 12), (unk, (628, 330), 4)]: string(a_, b_, s_)
    for px, py in pins + [(460, 26), (587, 26), (302, 148), (593, 174), (490, 180)]:
        box(px - 2, py - 1, 6, 5, '#5e1526'); box(px - 2, py - 2, 5, 5, '#a8263f'); box(px - 1, py - 2, 3, 3, '#ff4d55'); box(px - 1, py - 2, 1, 1, '#ffd9d4')
    # 멀수록 점 무늬로 어둠에 잠긴다
    a = np.array(im); t = np.tile(B4, (H // 4, W // 4)); gloom = np.clip((0.5 - light) * 1.5, 0, 0.8) > t
    a[gloom] = (a[gloom] * 0.42 + np.array(rgb('#04050d')) * 0.58).astype(np.uint8)
    return Image.fromarray(a), light, t


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / 'home'; out.mkdir(parents=True, exist_ok=True)
    w, light, t = wall(); w.save(out / 'wall.png'); g = logo(); g.save(out / 'logo.png')
    dim = np.zeros((H, W, 4), np.uint8); dim[..., :3] = rgb('#04050d'); dim[..., 3] = 120 + 90 * ((0.4 + light * 0.4) > t); Image.fromarray(dim).save(out / 'dim.png')
    print('로고', g.size, sum(p.stat().st_size for p in out.iterdir()) // 1024, 'KB')


if __name__ == '__main__':
    main()
