"""사건 고르기 화면 그림 (한 장 240×160) → game/frontend/assets/cases/<id>.png, <id>_b.png(잠깐 스치는 다른 모습)

ipo      상장 전야            남색 + 빨강. 눈 오는 밤의 12층, 바닥의 흰 테이프, 등을 보이고 선 형사. b = 창밖만
witness  기억을 잃은 목격자    민트 + 흰빛. 병상에 누워 올려다본 천장, 나를 내려다보는 네 사람
village  수상한 마을          노을. 줄지어 서서 똑같이 웃으며 손 흔드는 사람들. b = 불이 나가고 눈만 빛난다
움직이는 것(눈, 깜빡임, 눈꺼풀)은 js/ui/cases.js 가 그린다.

python cases.py [저장 폴더]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from title import ASSETS, bayer, ramp, rgb

W, H = 240, 160
R = np.random.default_rng(7)


class Pic:
    def __init__(self, a=None):
        self.im = Image.fromarray(a).convert('RGBA') if a is not None else Image.new('RGBA', (W, H)); self.d = ImageDraw.Draw(self.im)

    def r(self, x, y, w, h, c):
        if w > 0 and h > 0:
            self.d.rectangle((int(x), int(y), int(x + w - 1), int(y + h - 1)), fill=rgb(c))

    def poly(self, pts, c):
        self.d.polygon([(round(x), round(y)) for x, y in pts], fill=rgb(c))

    def line(self, x0, y0, x1, y1, c, w=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        for i in range(n + 1):
            self.r(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), w, w, c)

    def shade(self, v, c, mask=None):
        """v(0~1)만큼 점 무늬로 색 c를 덮는다"""
        a = np.array(self.im); hit = v > bayer(W, H)
        if mask is not None:
            hit &= mask
        a[hit, :3] = rgb(c); self.im = Image.fromarray(a); self.d = ImageDraw.Draw(self.im)

    def rows(self, x, y, rows, ink):
        for j, row in enumerate(rows):
            for i, k in enumerate(row):
                if k in ink:
                    self.r(x + i, y + j, 1, 1, ink[k])

    def paste(self, im, x, y):
        self.im.alpha_composite(im, (x, y)); self.d = ImageDraw.Draw(self.im)


# ------------------------------------------------------------------ 상장 전야
def ipo():
    p = Pic()
    p.r(0, 0, W, H, '#0a0d1d')
    city = Image.new('RGBA', (640, 360))                          # 창밖은 메인 화면과 같은 도시, 같은 달
    for n in ['sky', 'far', 'mid0', 'mid1']:
        city.alpha_composite(Image.open(ASSETS / 'title' / f'{n}.png').convert('RGBA'))
    p.paste(city.crop((250, 142, 250 + 212, 142 + 92)), 14, 8); p.d.ellipse((178, 14, 198, 34), fill=rgb('#cfdcf7')); p.d.ellipse((181, 14, 198, 32), fill=rgb('#f4f7ff'))
    for i, (l, lx, ly, lw, lh, c) in enumerate(json.loads((ASSETS / 'title' / 'title.json').read_text())['lights']):      # 켜진 창문
        lx, ly = lx - 250 + 14, ly - 142 + 8
        if l < 2 and 14 <= lx < 224 and 8 <= ly < 97 and i % 3:
            p.r(lx, ly, lw, lh, '#ffc879' if i % 11 == 0 else ['#5d78bd', '#8ea8e2', '#c9d8f7'][c])
    outside = p.im.copy()                                         # 창밖만. 눈은 이 앞, 방의 뒤에서 내린다
    for x in (14, 84, 155, 224):                                  # 창틀
        p.r(x - 2, 6, 4, 96, '#141a33'); p.r(x - 2, 6, 1, 96, '#2a3a70')
    p.r(10, 4, 220, 5, '#141a33'); p.r(10, 8, 220, 1, '#0a0d1d'); p.r(10, 38, 220, 2, '#141a33'); p.r(8, 98, 224, 6, '#1b2446'); p.r(8, 98, 224, 1, '#46609f')
    p.r(0, 104, W, 7, '#0d1126')
    y, x = np.mgrid[0:H, 0:W]
    p.r(0, 111, W, H, '#10162e')                                  # 바닥
    for k in range(9):
        yy = 111 + int(k * k * 0.72); p.r(0, yy, W, 1, '#0b1023')
    for (a, b) in ((16, 82), (86, 153), (157, 222)):              # 달빛이 창살 모양으로 눕는다
        f = lambda yy, s: s + (s - 150) * (yy - 111) / 95
        m = (y >= 111) & (x > f(y, a)) & (x < f(y, b)); p.shade(np.where(m, 0.62 - (y - 111) / 90, 0), '#2a3a70'); p.shade(np.where(m, 0.34 - (y - 111) / 90, 0), '#46609f')
    # 책상과 멎은 모니터
    p.r(20, 92, 66, 5, '#4a2f33'); p.r(20, 92, 66, 1, '#8a5a4a'); p.r(22, 97, 62, 25, '#2a1a24'); p.r(22, 97, 62, 1, '#1a0f18'); p.r(26, 101, 16, 17, '#35222b'); p.r(64, 101, 16, 17, '#35222b'); p.r(33, 108, 3, 1, '#8a5a4a'); p.r(71, 108, 3, 1, '#8a5a4a')
    p.r(38, 70, 32, 20, '#05070f'); p.r(38, 70, 32, 1, '#46609f'); p.r(40, 72, 28, 16, '#1a0a14'); p.r(52, 90, 4, 2, '#05070f'); p.r(40, 80, 28, 1, '#ff4d55'); p.r(40, 79, 28, 1, '#571a26'); p.r(40, 81, 28, 1, '#571a26')
    p.r(74, 88, 7, 4, '#cfd6e8'); p.r(75, 87, 7, 4, '#8ea8e2')    # 서류
    p.r(26, 86, 4, 6, '#c9973a'); p.r(25, 84, 6, 3, '#ffc879'); p.r(27, 91, 3, 1, '#7a5520')   # 트로피
    # 바닥에 사람 모양으로 붙인 흰 테이프
    body = [(96, 128), (101, 124), (108, 124), (112, 127), (120, 126), (128, 119), (133, 121), (127, 129), (146, 130), (163, 125), (167, 128), (152, 135), (168, 139), (166, 143), (146, 139), (126, 137), (116, 145), (111, 143), (116, 135), (108, 134), (100, 134)]
    for a, b in zip(body, body[1:] + body[:1]):
        p.line(*a, *b, '#8ea8e2', 2)
    for a, b in zip(body, body[1:] + body[:1]):
        p.line(*a, *b, '#fffdf6')
    p.shade(np.where(((x - 124) / 13) ** 2 + ((y - 131) / 2.6) ** 2 < 1, .75, 0), '#5c1626')
    # 번호표
    for nx, ny in ((178, 121), (88, 142)):
        p.poly([(nx, ny), (nx + 8, ny), (nx + 10, ny + 8), (nx - 2, ny + 8)], '#ffc879'); p.r(nx + 3, ny + 2, 2, 4, '#141a33'); p.r(nx - 2, ny + 8, 13, 1, '#7a5520')
    # 등을 보이고 선 형사 (게임 속 그림 그대로, 밤빛으로)
    s = Image.open(ASSETS / 'spr_det_fine.png').convert('RGBA').crop((0, 170, 60, 255)); a = np.array(s).astype(float); lum = a[..., :3].mean(2, keepdims=True)
    a[..., :3] = (a[..., :3] * 0.55 + lum * 0.12) * np.array([.72, .74, 1.0]); s = Image.fromarray(a.clip(0, 255).astype(np.uint8)); al = np.array(s)[..., 3] > 120
    rim = al & ~np.roll(al, 1, 0) | al & ~np.roll(al, -1, 1); a = np.array(s); a[..., 3] = np.where(al, 255, 0); a[rim, :3] = rgb('#8ea8e2'); 
    p.shade(np.where(((x - 206) / 24) ** 2 + ((y - 154) / 5) ** 2 < 1, .8, 0), '#05070f'); p.paste(Image.fromarray(a), 176, 72)
    # 출입 금지 테이프
    for i in range(0, W, 1):
        yy = round(150 + 6 * math.sin(i / W * math.pi) - i * 0.03); stripe = ((i + yy) // 9) % 2
        p.r(i, yy, 1, 6, '#e7b64c' if stripe else '#141a33'); p.r(i, yy, 1, 1, '#ffe9a8' if stripe else '#2a3a70')
    f, o = np.array(p.im), np.array(outside); hole = (f == o).all(2) & (y >= 8) & (y < 98); f[hole] = 0
    return Image.fromarray(f), outside


# ------------------------------------------------------------------ 기억을 잃은 목격자
MINT = ['#06171c', '#0b2a30', '#12424a', '#1f6167', '#378487', '#67afa9', '#a8dccf', '#e6fbf0']
LAMP = (120, 62)
K = 1.28                                                       # 사람 크기


def person(kind, cx, cy, ang, s=8):
    """위에서 내려다보는 사람. 머리가 (cx, cy), 몸은 ang 쪽 화면 밖으로. 8배로 그려 줄인다 → 자리 [몸, 머리칼, 얼굴]"""
    layers = {}

    def mask(draw):
        im = Image.new('L', (W * s, H * s)); draw(ImageDraw.Draw(im)); return np.array(im.resize((W, H), Image.BOX)) > 127
    ca, sa = math.cos(ang), math.sin(ang)
    t = lambda u, v: ((cx + (u * ca - v * sa) * K) * s, (cy + (u * sa + v * ca) * K) * s)      # u = 몸 쪽으로, v = 옆으로

    def ell(d, u, v, ru, rv):
        d.polygon([t(u + ru * math.cos(k / 40 * math.tau), v + rv * math.sin(k / 40 * math.tau)) for k in range(40)], fill=255)

    def body(d):
        d.polygon([t(*q) for q in [(16, -8), (22, -10), (30, -30), (44, -39), (130, -48), (130, 48), (44, 39), (30, 30), (22, 10), (16, 8)]], fill=255)
    layers['body'] = mask(body)
    layers['face'] = mask(lambda d: ell(d, 2, 0, 19, 15))

    def hair(d):
        if kind == 'doctor':
            ell(d, -6, 0, 17, 18)
        elif kind == 'nurse':
            ell(d, -4, 0, 19, 19); ell(d, -25, 3, 8, 9)
        elif kind == 'old':
            for k in range(11):
                a = math.pi * (0.42 + 1.16 * k / 10); ell(d, -1 + 18 * math.cos(a), 17 * math.sin(a), 7.5, 7.5)
            ell(d, -5, 0, 17, 17)
        else:
            ell(d, -5, 0, 18, 18); d.polygon([t(*q) for q in [(-20, -14), (-28, -4), (-22, 0), (-28, 8), (-19, 14), (-8, 18), (-8, -18)]], fill=255)
    layers['hair'] = mask(hair)
    layers['skin'] = mask(lambda d: ell(d, 6, 0, 16.5, 13))

    layers['t'] = lambda u, v: (round(cx + (u * ca - v * sa) * K), round(cy + (u * sa + v * ca) * K))
    return layers


def witness():
    y, x = np.mgrid[0:H, 0:W]; lx, ly = LAMP; far = np.hypot((x - lx) / 1.25, y - ly)
    p = Pic(ramp(0.74 * np.exp(-(far / 74) ** 1.7) + 0.16, MINT[:7]))
    for k in range(-6, 7):                                         # 천장 판
        X = lx + 20 + k * 40; Y = ly + 17 + k * 34
        p.shade(np.where((x == X) | (y == Y), .85, 0), MINT[2]); p.shade(np.where((x == X + 1) | (y == Y + 1), .4, 0), MINT[5])
    p.shade(np.where((abs(x - lx) < 48) & (abs(y - ly) < 27), .55, 0), MINT[6])
    p.r(lx - 41, ly - 19, 82, 38, MINT[3]); p.r(lx - 39, ly - 17, 78, 34, '#fffdf6')      # 형광등
    p.r(lx - 39, ly - 1, 78, 2, MINT[6])
    for i in range(3):
        p.r(lx - 39, ly - 13 + i * 12, 78, 1, MINT[7])
    # 네 사람. 빛을 등져서 얼굴은 어둡고 눈만 보인다
    look = dict(doctor=(66, 34, math.radians(208)), nurse=(176, 36, math.radians(-29)), old=(52, 107, math.radians(158)), man=(188, 108, math.radians(24)))
    cloth = dict(doctor=('#5f9c9a', '#8fcabf', '#c8efe2'), nurse=('#2d7276', '#44918f', '#8fcabf'), old=('#3a2f45', '#54435c', '#93809a'), man=('#0c1a26', '#15293a', '#4d7387'))
    hairs = dict(doctor='#0a161d', nurse='#1b1014', old='#5b6b73', man='#070d13')
    for kind, (cx, cy, ang) in look.items():
        L = person(kind, cx, cy, ang); T = L['t']; whole = L['body'] | L['face'] | L['hair']
        shadow = whole | np.roll(whole, 1, 0) | np.roll(whole, -1, 0) | np.roll(whole, 1, 1) | np.roll(whole, -1, 1)
        a = np.array(p.im); a[shadow, :3] = rgb('#04090d'); base, mid, lit = cloth[kind]
        a[L['body'], :3] = rgb(base); p.im = Image.fromarray(a); p.d = ImageDraw.Draw(p.im)
        p.shade(np.clip(1.1 - far / 82, 0, .8), mid, L['body'])
        # 옷 주름과 깃
        def cut(pts, c):
            keep = np.array(p.im); q = Pic(); q.poly([T(*v) for v in pts], '#ffffff'); hit = (np.array(q.im)[..., 3] > 0) & L['body']; keep[hit, :3] = rgb(c); p.im = Image.fromarray(keep); p.d = ImageDraw.Draw(p.im)
        if kind == 'doctor':
            cut([(19, -9), (52, 0), (19, 9)], '#1b4a55'); cut([(21, -3), (60, -2), (60, 2), (21, 3)], '#0b2a30'); cut([(52, -1), (140, -1), (140, 1), (52, 1)], '#3f7a7a')
            for v in (-13, 13):
                p.line(*T(24, v), *T(62, v * .55), '#10262c', 2)
            p.r(T(62, 0)[0] - 3, T(62, 0)[1] - 3, 6, 6, '#c8efe2'); p.r(T(62, 0)[0] - 2, T(62, 0)[1] - 2, 4, 4, '#67afa9')
        elif kind == 'nurse':
            cut([(19, -10), (40, 0), (19, 10)], '#8a6258'); cut([(46, -26), (56, -26), (56, -14), (46, -14)], '#c8efe2')
        elif kind == 'old':
            for v in (-22, -10, 2, 14, 26):
                cut([(26, v), (140, v * 1.3), (140, v * 1.3 + 3), (26, v + 2)], '#54435c')
        else:
            cut([(19, -10), (56, 0), (19, 10)], '#a9c4c4'); cut([(20, -2.5), (30, -4), (58, 0), (30, 4), (20, 2.5)], '#7a1e2c')
        a = np.array(p.im); a[L['face'], :3] = rgb('#5a3c3a'); a[L['skin'], :3] = rgb('#a9796a'); a[L['hair'] & ~L['skin'], :3] = rgb(hairs[kind]); p.im = Image.fromarray(a); p.d = ImageDraw.Draw(p.im)
        fu = (x - cx) * math.cos(ang) + (y - cy) * math.sin(ang)
        p.shade(np.clip((fu + 6) / 40, 0, .5), '#7a5450', L['skin']); fv = -(x - cx) * math.sin(ang) + (y - cy) * math.cos(ang); fu, fv = fu / K, fv / K
        bang = {'doctor': fu < -5 + fv * .25, 'nurse': fu < -4 + abs(fv) * .5 - 3, 'old': fu < -5 + 1.6 * np.cos(fv * 1.1), 'man': fu < -3 + 2.6 * ((fv * .28) % 1) - abs(fv) * .1}[kind] | (abs(fv) > 10.6) & (fu < 6)      # 앞머리와 옆머리
        a = np.array(p.im); a[L['skin'] & bang, :3] = rgb(hairs[kind]); a[L['skin'] & np.roll(np.roll(bang, round(2 * math.cos(ang)), 1), round(2 * math.sin(ang)), 0) & ~bang, :3] = rgb('#7a5450'); p.im = Image.fromarray(a); p.d = ImageDraw.Draw(p.im)
        # 얼굴: 눈은 나를 본다. 의사만 웃고 있다
        for v in (-6, 6):
            ex, ey = T(4, v); p.r(ex - 3, ey - 2, 7, 5, '#3d2226'); p.r(ex - 2, ey - 1, 5, 3, '#fffdf6'); p.r(ex, ey - 1, 2, 3, '#04090d')
        if kind == 'doctor':
            pts = [T(15 - (v / 7) ** 2 * 4.5, v) for v in np.arange(-7, 7.1, .5)]
            for (mx, my) in pts:
                p.r(mx - 1, my - 1, 3, 3, '#3d2226')
            for (mx, my) in pts:
                p.r(mx, my, 1, 2, '#fffdf6')
        else:
            for v in range(-3, 4):
                p.r(*T(14, v), 2, 1, '#4a2228')
        if kind == 'man':
            for v in (-6, 6):
                ex, ey = T(4, v); p.d.rectangle((ex - 5, ey - 4, ex + 5, ey + 4), outline=rgb('#a8dccf'))
            p.line(*T(4, -2), *T(4, 2), '#a8dccf')
        # 등 뒤에서 오는 빛
        edge = whole & ~(np.roll(whole, 1, 0) & np.roll(whole, -1, 0) & np.roll(whole, 1, 1) & np.roll(whole, -1, 1)); a = np.array(p.im); hit = edge & (far < 66); a[hit, :3] = rgb('#e6fbf0'); hit2 = edge & (far >= 66) & (far < 96); a[hit2, :3] = rgb('#67afa9'); p.im = Image.fromarray(a); p.d = ImageDraw.Draw(p.im)
    # 천장으로 뻗은 내 손. 손목에는 병원 띠, 손끝에는 뭔가 묻어 있다
    def cap(d, x0, y0, x1, y1, r):
        for i in range(41):
            q = i / 40; a, b = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q; d.ellipse(((a - r) * 8, (b - r) * 8, (a + r) * 8, (b + r) * 8), fill=255)
    def shape(fn):
        im = Image.new('L', (W * 8, H * 8)); fn(ImageDraw.Draw(im)); return np.array(im.resize((W, H), Image.BOX)) > 127
    tips = [((111, 116), (104, 97), 3.1), ((117, 113), (114, 91), 3.3), ((123, 113), (124, 90), 3.3), ((129, 116), (134, 96), 3.0), ((109, 129), (95, 116), 3.3)]
    fingers = [shape(lambda d, f=f: cap(d, *f[0], *f[1], f[2])) for f in tips]
    palm = shape(lambda d: (cap(d, 113, 121, 127, 121, 6), cap(d, 114, 128, 125, 128, 7), cap(d, 119, 133, 119, 168, 8))); hand = palm.copy()
    for f in fingers:
        hand |= f
    a = np.array(p.im); out = hand.copy()
    for ax in (0, 1):
        for st in (1, -1):
            out |= np.roll(hand, st, ax)
    a[out, :3] = rgb('#04090d'); a[hand, :3] = rgb('#c28f7a'); p.im = Image.fromarray(a); p.d = ImageDraw.Draw(p.im)
    p.shade(np.clip((x - 112) / 26, 0, .6), '#8a6258', hand); p.shade(np.clip((y - 118) / 50, 0, .5), '#8a6258', hand)
    a = np.array(p.im)
    for f in fingers:                                              # 손가락 사이
        e = f & ~np.roll(f, -1, 1) & palm & (y < 122); a[e, :3] = rgb('#5a3c3a')
    e = hand & ~np.roll(hand, 1, 0); a[e, :3] = rgb('#fbe3cf'); e = hand & ~np.roll(hand, 1, 1); a[e, :3] = rgb('#f3c9a5'); p.im = Image.fromarray(a); p.d = ImageDraw.Draw(p.im)
    stain = np.zeros((H, W))
    for f, top in zip(fingers, (97, 91, 90, 96, 116)):
        stain = np.maximum(stain, np.where(f, np.clip(1.25 - (y - top) / 11, 0, 1), 0))
    p.shade(stain, '#7a1e2c'); p.shade(stain * .45, '#4a0f1c')
    p.r(110, 143, 19, 8, '#04090d'); p.r(111, 144, 17, 6, '#fffdf6'); p.r(111, 149, 17, 1, '#a8dccf'); p.r(113, 146, 6, 1, '#378487'); p.r(113, 148, 4, 1, '#67afa9'); p.r(121, 145, 1, 3, '#04090d'); p.r(123, 145, 1, 3, '#04090d'); p.r(125, 145, 2, 3, '#04090d')
    # 링거
    p.line(222, 0, 222, 9, MINT[1]); p.r(214, 8, 17, 27, '#04090d'); p.r(215, 9, 15, 25, MINT[5]); p.r(215, 18, 15, 16, MINT[6]); p.r(217, 11, 2, 21, '#fffdf6'); p.r(221, 21, 6, 6, '#c8efe2'); p.r(221, 35, 3, 4, '#04090d')
    for i in range(39, H):
        p.r(round(222 + 4 * math.sin((i - 39) / 19)), i, 1, 1, '#c8efe2')
    return p.im


# ------------------------------------------------------------------ 수상한 마을
DUSK = ['#2a1838', '#4a2247', '#7a2f4f', '#b0454c', '#dd6b45', '#f59a4e', '#ffc879', '#ffe9a8']
FOLK = [  # x, 키, 머리색, 옷, 치마나 바지, 쓴 것, 드는 손
    (62, 34, '#2b1a22', '#7d9a5c', '#4a4a5c', None, 1), (80, 31, '#b9b2b4', '#b5697a', '#5a3a55', 'perm', -1), (98, 37, '#241722', '#4a5f93', '#2b2f4d', 'cop', 1),
    (117, 36, '#9a9296', '#c9a067', '#5b4634', 'chief', 1), (136, 32, '#3a2028', '#d98a5b', '#6d3b46', 'perm', -1), (153, 24, '#2b1a22', '#e2b84f', '#4a4a5c', 'kid', 1), (170, 35, '#2b1a22', '#6b7f86', '#3a3a48', 'cap', -1), (188, 32, '#c9c2c2', '#8d6fa0', '#47325a', 'perm', 1)]


def villager(p, x, foot, h, hair, top, low, hat, side, night):
    dim = (lambda c, k=1: '#%02x%02x%02x' % tuple(int(v * f * k) for v, f in zip(rgb(c), (.16, .15, .27)))) if night else (lambda c, k=1: '#%02x%02x%02x' % tuple(int(v * k) for v in rgb(c)))
    y = foot - h; hw = 12; hh = 12; bw = 12
    p.r(x - bw // 2 - 1, y + hh - 1, bw + 2, h - hh - 7, '#1a0f1e'); p.r(x - 5, foot - 9, 10, 10, '#1a0f1e')
    p.r(x - 4, foot - 9, 3, 8, dim(low)); p.r(x + 1, foot - 9, 3, 8, dim(low)); p.r(x - 5, foot - 1, 4, 1, dim('#2a1a1e')); p.r(x + 1, foot - 1, 4, 1, dim('#2a1a1e'))
    p.r(x - bw // 2, y + hh, bw, h - hh - 8, dim(top)); p.r(x + 2, y + hh, 4, h - hh - 8, dim(top, .74)); p.r(x - 1, y + hh, 2, 3, dim('#f3c9a5'))
    # 흔드는 손과 내린 손
    ax = x + side * (bw // 2 + 1); p.line(ax, y + hh + 3, ax + side * 4, y + 6, '#1a0f1e', 3); p.line(ax, y + hh + 2, ax + side * 4, y + 5, dim(top), 2); p.r(ax + side * 4 - 1, y + 1, 4, 5, '#1a0f1e'); p.r(ax + side * 4, y + 2, 3, 3, dim('#f3c9a5'))
    bx = x - side * (bw // 2 + 1); p.r(bx - 1, y + hh + 2, 3, 9, dim(top, .8)); p.r(bx - 1, y + hh + 11, 3, 2, dim('#f3c9a5'))
    # 머리
    p.r(x - hw // 2 - 1, y, hw + 2, hh + 1, '#1a0f1e'); p.r(x - hw // 2, y - 1, hw, 1, '#1a0f1e'); p.r(x - hw // 2, y, hw, hh, dim(hair)); p.r(x - 5, y + 4, 10, 7, dim('#f3c9a5')); p.r(x - 4, y + 11, 8, 1, dim('#f3c9a5')); p.r(x + 3, y + 5, 2, 6, dim('#dca07f'))
    if hat == 'perm':
        for dx, dy in ((-7, 1), (-7, 5), (6, 1), (6, 5), (-4, -2), (0, -3), (3, -2)):
            p.r(x + dx, y + dy, 3, 4, dim(hair))
    if hat in ('cop', 'cap', 'chief'):
        c = {'cop': '#28365f', 'cap': '#5c7a4a', 'chief': '#8c6a44'}[hat]; p.r(x - 7, y - 3, 14, 6, '#1a0f1e'); p.r(x - 6, y - 2, 12, 4, dim(c)); p.r(x - 8, y + 2, 16, 2, dim(c, .7))
        if hat == 'cop':
            p.r(x - 1, y - 2, 2, 3, dim('#ffe08a'))
    if hat == 'kid':
        p.r(x - 9, y + 3, 3, 5, dim(hair)); p.r(x + 6, y + 3, 3, 5, dim(hair))
    if night:
        for ex in (x - 3, x + 2):
            p.r(ex, y + 6, 2, 2, '#fffdf6')
        return
    # 다 똑같은 웃음
    for ex in (x - 4, x + 1):
        p.r(ex, y + 7, 1, 1, '#2b1218'); p.r(ex + 1, y + 6, 1, 1, '#2b1218'); p.r(ex + 2, y + 7, 1, 1, '#2b1218')
    p.r(x - 3, y + 9, 1, 1, '#2b1218'); p.r(x + 2, y + 9, 1, 1, '#2b1218'); p.r(x - 2, y + 9, 4, 1, '#fffdf6'); p.r(x - 2, y + 10, 4, 1, '#7a1e2c')


def house(p, x, y, w, h, wall, roof, night, flip=False, tall=0):
    n = (lambda c: '#%02x%02x%02x' % tuple(int(v * f) for v, f in zip(rgb(c), (.13, .13, .25)))) if night else (lambda c: c)
    p.r(x, y, w, h, n(wall)); p.shade(np.where((np.mgrid[0:H, 0:W][1] >= x) & (np.mgrid[0:H, 0:W][1] < x + w) & (np.mgrid[0:H, 0:W][0] >= y) & (np.mgrid[0:H, 0:W][0] < y + 7), .7, 0), n('#2a1828'))
    e = 7; t = 15 + tall
    for j in range(t):                                             # 기와지붕: 처마가 살짝 들린다
        k = j / (t - 1); half = (w / 2 + e) * (0.62 + 0.38 * k ** .8); lift = 0
        p.r(x + w / 2 - half, y - t + j, half * 2, 1, n(roof))
    for i in range(int(x - e + 2), int(x + w + e - 2), 5):
        c = x + w / 2; p.line(c + (i - c) * .64, y - t + 1, i, y - 1, n('#1f1526'))
    p.r(x - e, y - 1, w + e * 2, 2, n('#1f1526')); p.r(x - e, y - 2, 3, 1, n(roof)); p.r(x + w + e - 3, y - 2, 3, 1, n(roof)); p.r(x + w * .19 - 1 - e * .4, y - t - 1, w * .62 + e * .8 + 3, 2, n('#7b5468'))
    for wx in ([x + 6, x + w - 18] if w > 40 else [x + w // 2 - 6]):
        p.r(wx - 1, y + 8, 14, 13, n('#3a2028'))
        if night:
            p.r(wx, y + 9, 12, 11, '#0b0912')
        else:
            p.r(wx, y + 9, 12, 11, '#ffc879'); p.r(wx, y + 9, 12, 3, '#ffe9a8'); p.r(wx + 5, y + 9, 1, 11, '#a5553a'); p.r(wx, y + 14, 12, 1, '#a5553a')
    if w > 40:
        p.r(x + w // 2 - 5, y + 9, 10, h - 9, n('#4a2a2c')); p.r(x + w // 2 - 4, y + 10, 8, h - 10, n('#6d4038')); p.r(x + w // 2 + 2, y + 18, 1, 2, n('#ffc879'))


def village(night=False):
    y, x = np.mgrid[0:H, 0:W]
    sky = ['#05040c', '#080714', '#0c0a1e', '#110f29', '#171536', '#1d1b42', '#1d1b42', '#1d1b42'] if night else DUSK
    p = Pic(ramp(np.clip((y - 4) / 78, 0, 1) ** 1.05 * .92 + .1 * np.exp(-((x - 120) / 60) ** 2), sky))
    n = (lambda c: '#%02x%02x%02x' % tuple(int(v * f) for v, f in zip(rgb(c), (.12, .12, .24)))) if night else (lambda c: c)
    if not night:
        p.d.ellipse((104, 42, 138, 76), fill=rgb('#ffe9a8')); p.d.ellipse((107, 45, 135, 73), fill=rgb('#fff6d6'))
    for amp, base, c, sd in ((20, 62, '#93405a', 1), (24, 74, '#5e2c4e', 5), (15, 84, '#3a1f3c', 9)):      # 겹겹이 막힌 산
        g = np.random.default_rng(sd); ph = g.random(4) * 6; gap = {1: 0, 5: 13, 9: 9}[sd]
        for i in range(W):
            v = sum(math.sin(i / s + ph[k]) * a for k, (s, a) in enumerate(((31, .5), (17, .28), (7.3, .14), (3.1, .08)))); d = abs(i - 120) / 120
            top = base - amp * (v * .6 + .3) - 26 * d + gap * math.exp(-(d * 3.4) ** 2); p.r(i, top, 1, H, n(c))
            if sd == 9 and i % 4 == 0:
                hh = 5 + int(g.integers(0, 6)); [p.r(i - (j // 3), top - hh + j, 1 + 2 * (j // 3), 1, n(c)) for j in range(hh + 3)]
    # 땅과 마을로 들어가는 길
    p.r(0, 100, W, 60, n('#4d2f35')); p.shade(np.where(y >= 100, (y - 100) / 70, 0), n('#2c1b28'))
    m = (y >= 100) & (abs(x - 120) < 30 + (y - 100) * 1.25); a = np.array(p.im); a[m, :3] = rgb(n('#b8744f')); p.im = Image.fromarray(a); p.d = ImageDraw.Draw(p.im)
    p.shade(np.where(m, (y - 104) / 74, 0), n('#7a4540')); g = np.random.default_rng(2)
    for _ in range(70):
        a, b = int(g.integers(0, W)), int(g.integers(104, H)); p.r(a, b, 2, 1, n('#8d5546' if m[b, a] else '#6b4a3a'))
    house(p, 4, 74, 46, 32, '#c99a72', '#5a3a52', night); house(p, 190, 72, 48, 34, '#b98a6d', '#4c3450', night, tall=2); house(p, 61, 78, 24, 24, '#a97a62', '#6a4258', night); house(p, 158, 77, 24, 25, '#b5866b', '#5f3c55', night)
    # 전봇대와 늘어진 전깃줄
    p.r(52, 18, 3, 92, n('#33202c')); p.r(44, 24, 19, 2, n('#33202c')); p.r(46, 31, 15, 2, n('#33202c')); p.r(186, 32, 2, 74, n('#33202c')); p.r(181, 36, 12, 1, n('#33202c'))
    for (x0, y0, x1, y1, sag) in ((60, 24, 191, 36, 13), (47, 24, 182, 36, 17), (-6, 14, 46, 24, 8), (192, 36, 246, 28, 6)):
        for i in range(int(x0), int(x1) + 1):
            k = (i - x0) / (x1 - x0); p.r(i, round(y0 + (y1 - y0) * k + 4 * sag * k * (1 - k)), 1, 1, n('#33202c'))
    for (fx, h, hair, top, low, hat, side) in FOLK:                # 길을 막고 늘어선 사람들
        foot = 122 + (2 if hat in ('chief', 'cop') else 0); p.shade(np.where(((x - fx - 1) / 10) ** 2 + ((y - foot) / 2.4) ** 2 < 1, .7, 0), n('#3a1f2c')); villager(p, fx, foot, h, hair, top, low, hat, side, night)
    # 배낭을 멘 나. 해를 등진 사람들을 마주 보고 섰다
    ox, oy = 120, 106; dark, edge = n('#2a1a2c') if not night else '#0a0812', '#f59a4e' if not night else '#2a2750'
    q = Pic(); q.d.ellipse((ox - 12, oy - 4, ox + 12, oy + 20), fill=rgb(dark)); q.poly([(ox - 9, oy + 18), (ox + 9, oy + 18), (ox + 19, oy + 27), (ox + 23, oy + 60), (ox - 23, oy + 60), (ox - 19, oy + 27)], dark)
    al = np.array(q.im)[..., 3] > 0; a = np.array(q.im); a[al & ~np.roll(al, 1, 0), :3] = rgb(edge); a[al & ~np.roll(al, 1, 1), :3] = rgb(edge); a[al & ~np.roll(al, -1, 1), :3] = rgb(edge); q.im = Image.fromarray(a); q.d = ImageDraw.Draw(q.im)
    q.r(ox - 13, oy + 25, 26, 40, n('#5c3a3c')); q.r(ox - 13, oy + 25, 26, 1, edge); q.r(ox - 10, oy + 36, 20, 18, n('#7a4d44')); q.r(ox - 10, oy + 36, 20, 1, n('#a5694f')); q.r(ox - 6, oy + 22, 12, 3, n('#5c3a3c')); q.r(ox - 2, oy + 43, 4, 3, n('#d9a45e'))
    p.paste(q.im, 0, 0)
    return p.im


if __name__ == '__main__':
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / 'cases'; out.mkdir(parents=True, exist_ok=True)
    room, outside = ipo()
    for name, im in dict(ipo=room, ipo_b=outside.convert('RGB'), witness=witness().convert('RGB'), village=village().convert('RGB'), village_b=village(True).convert('RGB')).items():
        im.save(out / f'{name}.png')
