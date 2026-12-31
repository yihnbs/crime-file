"""「WHO LIED?」 A(두 옆얼굴)의 글꼴 느낌 세 가지 → 로고A1~A3.png (390×226 투명 PNG, 한 칸 = 게임 도트 1)

A1 굵기 대비: 굵은 기둥과 가는 획 · A2 좁고 날카롭게: 끝을 비스듬히 자름 · A3 넓고 좁게: 동그란 O, 뾰족한 W
글꼴 없이 직접 그린다. python -B 그리기_A.py
"""
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).parent
W, H = 390, 226; PHOTO = (381, 39); LEFT, RIGHT = 36, 276
CREAM, RED, HOLE, DARK = '#e9dfc8', '#c92c3c', '#15121c', '#08070f'
Z = 8
# 옆얼굴 (왼쪽을 본다): 머리 꼭대기 → 이마 → 코 → 입 → 턱 → 목 → 어깨 → 등 → 뒤통수
FACE = [(.56, 0), (.38, .02), (.23, .09), (.16, .20), (.15, .32), (.165, .39), (.12, .46), (.045, .555), (.06, .585), (.13, .60), (.12, .635), (.085, .665), (.115, .695),
        (.095, .725), (.13, .755), (.12, .80), (.15, .86), (.23, .885), (.36, .865), (.41, .90), (.41, .98), (.33, 1.06), (.12, 1.13), (-.15, 1.20), (-.3, 1.5),
        (1.4, 1.5), (1.25, 1.20), (1.02, 1.12), (.86, 1.03), (.82, .92), (.85, .78), (.93, .62), (.97, .44), (.95, .26), (.86, .11), (.73, .03)]


def smooth(pts, n=8):
    out = []
    for i in range(len(pts)):
        a, b, c, d = (pts[(i + k) % len(pts)] for k in (-1, 0, 1, 2))
        out += [tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)) for t in (j / n for j in range(n))]
    return out


class Pen:
    """캔버스 전체에 그리는 마스크. 8배로 그린 뒤 반 넘게 덮인 칸만 남긴다"""
    def __init__(self): self.im = Image.new('L', (W * Z, H * Z)); self.d = ImageDraw.Draw(self.im)
    def poly(self, *pts, v=255): self.d.polygon([(x * Z, y * Z) for x, y in pts], fill=v)
    def box(self, x0, y0, x1, y1, v=255): self.d.rectangle((x0 * Z, y0 * Z, x1 * Z - 1, y1 * Z - 1), fill=v)
    def oval(self, x0, y0, x1, y1, v=255): self.d.ellipse((x0 * Z, y0 * Z, x1 * Z - 1, y1 * Z - 1), fill=v)
    def bowl(self, x0, y0, x1, y1, r, v=255): self.d.rounded_rectangle((x0 * Z, y0 * Z, x1 * Z - 1, y1 * Z - 1), radius=r * Z, fill=v, corners=(False, True, True, False))
    def pill(self, x0, y0, x1, y1, r, v=255): self.d.rounded_rectangle((x0 * Z, y0 * Z, x1 * Z - 1, y1 * Z - 1), radius=r * Z, fill=v)
    def done(self): return self.im.resize((W, H), Image.BOX).point(lambda v: 255 if v > 127 else 0)


def face(box, right, room):
    x, y, w, h = box; p = Pen(); p.poly(*[(x + (1 - u if right else u) * w, y + v * h) for u, v in smooth(FACE)])
    return ImageChops.multiply(p.done(), room.done())


def hook(p, x, y, w, h, thick, thin, dot):
    """물음표. 갈고리는 thin 에서 thick 으로 굵어진다"""
    cup = h * .60; cx, cy, R = x + w / 2, y + cup / 2, w / 2; ry = cup / 2
    a0, a1 = math.radians(188), math.radians(450); out, inn = [], []
    for i in range(61):
        k = i / 60; a = a0 + (a1 - a0) * k; t = thin + (thick - thin) * min(1, math.sin(math.pi * min(1, k * 1.15)) ** .7) if thick != thin else thick
        out.append((cx + R * math.cos(a), cy + ry * math.sin(a))); inn.append((cx + (R - t) * math.cos(a), cy + (ry - t) * math.sin(a)))
    p.poly(*out, *inn[::-1])
    return cx, y + cup


def pin(d, x, y):
    d.rectangle((x - 3, y - 2, x + 3, y + 4), fill='#5a1018'); d.rectangle((x - 3, y - 3, x + 2, y + 2), fill='#e03a44'); d.rectangle((x - 2, y - 2, x - 1, y - 1), fill='#ffb0a8')


def finish(cream, holes, red, p):
    body = Image.new('RGBA', (W, H))
    for m, c in ((cream.done(), CREAM), *((h, HOLE) for h in holes), (red.done(), RED)):
        body.paste(c, (0, 0, W, H), m)
    lay = Image.new('RGBA', (W, H)); a = body.getchannel('A')
    for n in (1, 2): lay.paste(DARK, (0, 0, W, H), ImageChops.offset(a, n, n))
    lay.alpha_composite(body); d = ImageDraw.Draw(lay); q = PHOTO
    pts = [(p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k + 28 * k * (1 - k)) for k in (i / 60 for i in range(61))]
    for dy, c in ((3, '#1c0a10'), (1, '#b3202f'), (0, '#ff4a4f')): d.line([(x, y + dy) for x, y in pts], fill=c)
    pin(d, *p); pin(d, *q)
    return lay


def contrast():
    """굵은 기둥 20, 가는 획 7. 오래된 탐정 영화 제목처럼"""
    c, r = Pen(), Pen(); A, B = 20, 7; y, e = 14, 98
    c.poly((36, y), (36 + A, y), (74, e), (74 - 11, e)); c.poly((74 - 7, e), (74, e), (92, y + 0), (92 - B, y)) ; c.poly((85, y), (85 + A, y), (121, e), (110, e)); c.poly((114, e), (121, e), (139, y), (139 - B, y))
    c.box(148, y, 148 + A, e); c.box(148, 49, 196, 49 + B); c.box(196 - B, y, 196, e)
    c.oval(204, y, 276, e)
    y, e = 110, 194
    c.box(36, y, 36 + A, e); c.box(36, e - B, 78, e)
    c.box(87, y, 87 + A, e)
    c.box(116, y, 116 + A, e); c.box(116, y, 158, y + B); c.box(116, 145, 150, 145 + B); c.box(116, e - B, 158, e)
    c.bowl(167, y, 230, e, 40)
    cx, b = hook(r, 236, y, 40, 84, 17, 6, 0); r.box(cx - 3.5, b - 6, cx + 3.5, 172); r.oval(cx - 8.5, 177, cx + 8.5, 194)
    o, d = Pen(), Pen(); o.oval(209, 19, 271, 93); d.bowl(174, 115, 225, 189, 35)
    return finish(c, [face((219, 22, 43, 56), False, o), face((177, 118, 41, 56), True, d)], r, (266, 26))


def sharp():
    """좁고 높은 글자, 획 15. 끝을 모두 같은 각도로 비스듬히 자른다"""
    c, r = Pen(), Pen(); s, k = 16, 7; y, e = 8, 100
    def stem(x, a, b): c.poly((x, a + k), (x + s, a), (x + s, b - k), (x, b))
    c.poly((36, y + k), (36 + s, y), (67, 66), (75, y + 24), (85, y + 20), (93, 66), (108, y + k), (108 + s, y), (103, e - k), (87, e), (80, 60), (73, e - k), (57, e))
    stem(133, y, e); stem(169, y, e); c.poly((133, 50), (185, 43), (185, 57), (133, 64))
    c.pill(194, y, 276, e, 38)
    y, e = 108, 200
    c.poly((36, y + k), (36 + s, y), (36 + s, e - s - 2), (76, e - s - 6), (76, e - 5), (36, e))
    stem(84, y, e)
    c.poly((108, y + k), (149, y), (149, y + s - 2), (108 + s, y + s + 2), (108 + s, 146), (144, 142), (144, 156), (108 + s, 160), (108 + s, e - s - 1), (149, e - s - 6), (149, e - 6), (108, e))
    c.bowl(157, y, 226, e, 38)
    hook_x = 233; cx, b = hook(r, hook_x, y, 43, 92, s, s, 0); r.poly((cx - 8, b - s), (cx + 8, b - s), (cx + 8, 174), (cx - 8, 178)); r.poly((cx - 8, 186), (cx + 8, 182), (cx + 8, 196), (cx - 8, 200))
    o, d = Pen(), Pen(); o.pill(201, 15, 269, 93, 31); d.bowl(165, 115, 219, 193, 31)
    return finish(c, [face((212, 18, 46, 58), False, o), face((169, 118, 42, 58), True, d)], r, (268, 20))


def wide():
    """폭의 차이로 리듬: 거의 동그란 O 와 넓은 D, 좁은 L·E, 뾰족한 W. 획 13"""
    c, r = Pen(), Pen(); s = 13; y, e = 14, 98
    w = lambda x: c.poly((x, y), (x + s + 1, y), (x + 27, 70), (x + 43, y), (x + 47, y), (x + 63, 70), (x + 76, y), (x + 90, y), (x + 66, e), (x + 62, e), (x + 45, 42), (x + 28, e), (x + 24, e))
    w(34); c.box(131, y, 131 + s, e); c.box(171, y, 171 + s, e); c.box(131, 56, 184, 56 + s - 2)
    c.oval(190, y - 1, 276, e + 1)
    y, e = 110, 194
    c.box(36, y, 36 + s, e); c.box(36, e - s, 70, e)
    c.box(79, y, 79 + s, e)
    c.box(102, y, 102 + s, e); c.box(102, y, 138, y + s - 1); c.box(102, 146, 133, 146 + s - 2); c.box(102, e - s + 1, 138, e)
    c.bowl(147, y, 222, e, 42)
    cx, b = hook(r, 230, y, 46, 84, s, s, 0); r.box(cx - s / 2, b - s, cx + s / 2, 172); r.oval(cx - 8, 178, cx + 8, 194)
    o, d = Pen(), Pen(); o.oval(196, 19, 270, 93); d.bowl(154, 116, 216, 188, 36)
    return finish(c, [face((211, 21, 45, 57), False, o), face((160, 118, 44, 56), True, d)], r, (265, 25))


if __name__ == '__main__':
    for n, f in enumerate((contrast, sharp, wide), 1): f().save(HERE / f'로고A{n}.png')
