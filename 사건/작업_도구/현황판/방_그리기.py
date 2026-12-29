"""현황판의 사무실을 도트로 그린다. office.png 는 빈 사무실, rooms.png 는 직원 자리 모음
(한 칸이 한 사람, 맨 윗줄은 쉴 때, 아래 세 줄은 일할 때 화면이 바뀌는 차례). 사람은 index.html 이 캐릭터/직원.png 로 그린다.
쓰는 법: python 방_그리기.py 나올폴더"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
OUT = sys.argv[1]; W, H, S = 592, 380, 64
RX, RY, RZ, X0, Y0, GX, GY, STEP = 336, 240, 74, 248, 82, 32, 40, 104     # 사무실 크기, 맨 뒤 모서리가 찍히는 점, 첫 자리, 자리 간격 (index.html 과 같은 값)
CX, CY = X0, Y0                                        # 지금 그리는 자리의 모서리.
INK = '#2b2530'
PH = 0                                                 # 지금 그리는 화면 차례 (0, 1, 2)
def P(x, y, z=0): return (round(CX + x - y), round(CY + (x + y) / 2 - z))
def mix(a, b, t):
    a, b = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b)]
    return '#%02x%02x%02x' % tuple(round(p + (q - p) * t) for p, q in zip(a, b))
WOOD = ('#e08a4c', '#8a3f28', '#a34e30')

class Room:
    def __init__(s, on):
        s.im = Image.new('RGBA', (W, H)); s.d = ImageDraw.Draw(s.im); s.on = on
    def poly(s, pts, fill, line=INK): s.d.polygon(pts, fill=fill, outline=line)
    def box(s, x, y, z, w, d, h, c, line=INK):
        top, left, right = c
        s.poly([P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)], left, line)
        s.poly([P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)], right, line)
        s.poly([P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)], top, line)
    def onL(s, y, z, d, h, fill, line=INK, x=0): s.poly([P(x, y, z), P(x, y + d, z), P(x, y + d, z + h), P(x, y, z + h)], fill, line)   # 왼쪽 벽에 붙은 네모
    def onR(s, x, z, w, h, fill, line=INK, y=0): s.poly([P(x, y, z), P(x + w, y, z), P(x + w, y, z + h), P(x, y, z + h)], fill, line)
    def desk(s):
        T = 19
        s.box(1, 1, T - 4, S - 3, 19, 4, WOOD); s.box(S - 10, 2, 0, 8, 17, T - 4, WOOD)
        s.box(1, 1, T - 4, 20, S - 3, 4, WOOD); s.box(2, S - 18, 0, 18, 15, T - 4, WOOD)
        s.poly([P(1, 1, T), P(S - 2, 1, T), P(S - 2, 20, T), P(21, 20, T), P(21, S - 2, T), P(1, S - 2, T)], WOOD[0])
        if s.on: s.poly([P(3, 3, T), P(30, 3, T), P(30, 18, T), P(19, 20, T), P(19, 44, T), P(3, 44, T)], '#e9b983', None)
        for a, b, c, d in ((5, 8, 5, 20), (12, 24, 12, 40), (34, 6, 48, 6), (28, 14, 44, 14), (8, 48, 8, 58), (52, 11, 59, 11)): s.d.line([P(a, b, T), P(c, d, T)], fill='#c97440')
        for z in (3, 9): s.poly([P(20, S - 16, z), P(20, S - 5, z), P(20, S - 5, z + 5), P(20, S - 16, z + 5)], '#b85a38'); s.d.line([P(20, S - 12, z + 3), P(20, S - 9, z + 3)], fill='#f0a060')
    def screen(s, y=14, d=28, h=20, z=23, x=7, code=()):
        s.box(x - 2, y + d // 2 - 5, 19, 7, 10, 1, ('#4a6485', '#2f3d5c', '#38496b')); s.box(x - 1, y + d // 2 - 2, 20, 2, 4, 4, ('#4a6485', '#2f3d5c', '#38496b'))
        s.box(x - 2, y, z, 2, d, h, ('#4a5878', '#2c3350', '#333c5c'))
        s.onL(y + 2, z + 2, d - 4, h - 4, '#4fd8f7' if s.on else '#39435f', None, x)
        if s.on:
            s.poly([P(x, y + 2, z + h - 2), P(x, y + 10, z + h - 2), P(x, y + 2, z + 8)], '#9deffc', None)
            for k, (zz, a, b, c) in enumerate(code): s.d.line([P(x, y + a, z + zz), P(x, y + (b if zz < 8 and code[0][0] < 8 else max(a + 2, b - (k * 5 + PH * 7) % 13)), z + zz)], fill=c)
    def keys(s, y=16, x=12):
        s.box(x, y, 19, 6, 17, 1, ('#5f86ad', '#2f3d5c', '#38496b')); s.d.line([P(x + 2, y + 2, 20), P(x + 2, y + 14, 20)], fill='#86aed2'); s.d.line([P(x + 4, y + 2, 20), P(x + 4, y + 14, 20)], fill='#86aed2')
    def mug(s, x, y, c='#f4efe6'):
        a, b = P(x, y, 19); s.d.rectangle([a - 3, b - 6, a + 3, b], fill=c, outline=INK); s.d.rectangle([a + 4, b - 5, a + 5, b - 2], outline=INK); s.d.line([a - 2, b - 5, a + 2, b - 5], fill='#5b2f22')
        if s.on: [s.im.putpixel((a + i, b - 9 - j), (255, 255, 255, 255)) for i, j in (((-1, 0), (0, 1), (0, 2), (-1, 3), (-1, 4), (1, 6)), ((0, 0), (0, 1), (-1, 2), (-1, 3), (0, 5), (0, 6)), ((-1, 0), (-1, 1), (0, 3), (0, 4), (1, 5), (0, 7)))[PH]]
    def plant(s, x, y, z=19, pot='#5f86ad'):
        a, b = P(x, y, z); s.d.rectangle([a - 4, b - 6, a + 4, b], fill=pot, outline=INK)
        for i, j in ((-5, -10), (-2, -13), (1, -14), (4, -11), (-1, -9), (3, -8)): s.d.polygon([(a + i - 2, b + j + 3), (a + i, b + j - 2), (a + i + 2, b + j + 3)], fill='#4f9b3e' if i % 2 else '#74c04f', outline='#22502a')
    def books(s, x, y, cs=('#d9573c', '#f1e6d0', '#3f8a6b')):
        for i, c in enumerate(cs): s.box(x + i % 2, y, 19 + i * 3, 10, 13, 3, (c, mix(c, INK, .35), '#f1e6d0'))
    def lamp(s, x, y):
        a, b = P(x, y, 19); s.d.ellipse([a - 5, b - 3, a + 5, b + 2], fill='#e2622f', outline=INK); s.d.line([(a + 1, b - 2), (a + 3, b - 12), (a - 4, b - 18)], fill=INK, width=2)
        s.d.polygon([(a - 13, b - 13), (a - 9, b - 20), (a - 3, b - 20), (a - 4, b - 11)], fill='#ee7a3f', outline=INK)
        if s.on: s.d.line([(a - 11, b - 11), (a - 6, b - 10)], fill='#ffe9a8', width=2)

def chair(r):
    ch = ('#ee9a58', '#a34e30', '#c96a3c'); a, b = P(42, 42)
    r.d.ellipse([a - 17, b - 6, a + 17, b + 9], fill='#6b6772' if r.on else '#57535e')
    for x, y in ((33, 33), (33, 49), (49, 33)): r.box(x, y, 0, 2, 2, 7, ch)
    r.box(33, 33, 7, 18, 18, 2, ch); r.box(49, 49, 0, 2, 2, 7, ch)

CODE = [(14, 3, 12, '#1d5f86'), (11, 6, 18, '#f7f3d0'), (8, 6, 15, '#1d5f86'), (5, 3, 20, '#f7f3d0')]
def plan(r):
    r.desk(); r.screen(code=[(14, 3, 20, '#f7f3d0'), (11, 3, 22, '#1d5f86'), (8, 3, 18, '#1d5f86'), (5, 3, 21, '#1d5f86')]); r.keys(); r.books(3, 47); r.plant(6, 6); r.mug(17, 44); r.lamp(55, 11)
    r.box(30, 6, 19, 14, 10, 1, ('#f7f3e8', '#c9c2b0', '#ddd6c4')); r.d.line([P(37, 6, 20), P(37, 16, 20)], fill='#b8b09e')
def dev(r):
    r.desk(); r.screen(6, 24, 20, 23, 7, CODE); r.screen(32, 20, 16, 23, 7, CODE[1:]); r.keys(20); r.mug(16, 45, '#5f86ad')
    r.box(28, 4, 19, 11, 12, 15, ('#5a6480', '#333c5c', '#2c3350'))
    for i in range(3): a, b = P(39, 7, 30 - i * 4); r.d.line([a, b, a - 2, b + 1], fill='#6ff0a8' if r.on else '#59647e')
    r.plant(54, 10, 19, '#e2622f')
def art(r):
    r.desk(); r.screen(12, 28, 20, 23, 7, [(6, 4, 22, '#3f8a6b'), (7, 6, 18, '#3f8a6b'), (8, 8, 15, '#3f8a6b'), (12, 18, 20, '#f6c84c'), (13, 18, 20, '#f6c84c')])
    r.box(12, 18, 19, 8, 18, 1, ('#e6e2d8', '#8b8791', '#a8a4ae')); r.mug(16, 48, '#e88aa0'); r.plant(6, 6, 19, '#f4efe6')
    a, b = P(36, 11, 19); r.d.rectangle([a - 4, b - 8, a + 4, b], fill='#5f86ad', outline=INK)
    for i, c in ((-3, '#e2622f'), (0, '#f6c84c'), (3, '#3f8a6b')): r.d.line([(a + i, b - 9), (a + i * 2, b - 16)], fill=INK, width=1); r.d.rectangle([a + i * 2 - 1, b - 18, a + i * 2 + 1, b - 15], fill=c)
    r.lamp(55, 11)
def qa(r):
    r.desk(); r.screen(14, 28, 20, 23, 7, [(13, 4, 9, '#c9352b'), (10, 4, 20, '#f7f3d0'), (7, 4, 16, '#f7f3d0')]); r.keys(); r.books(3, 47, ('#4f6fa8', '#d9573c')); r.mug(17, 44); r.lamp(55, 11)
    a, b = P(38, 11, 19); r.d.line([(a + 3, b), (a + 8, b + 4)], fill='#8a3f28', width=3); r.d.ellipse([a - 6, b - 7, a + 5, b + 2], fill='#c9f2fa', outline=INK)
def user(r):
    r.desk(); r.screen(12, 30, 22, 23, 7, [(5, 3, 25, '#3f8a6b'), (6, 3, 25, '#3f8a6b'), (10, 10, 13, '#e2622f'), (11, 10, 13, '#e2622f'), (14, 18, 21, '#ffffff')])
    a, b = P(15, 28, 19); r.d.rectangle([a - 7, b - 3, a + 7, b + 2], fill='#f4efe6', outline=INK); r.d.point([(a - 4, b - 1), (a - 5, b), (a - 3, b), (a - 4, b + 1)], fill=INK); r.d.rectangle([a + 3, b - 1, a + 4, b], fill='#e2622f')
    r.mug(16, 48, '#74c04f'); r.plant(6, 6, 19, '#e2622f')
    r.box(34, 5, 19, 12, 12, 7, ('#e8b27c', '#a86b42', '#c98a58')); r.d.line([P(40, 5, 26), P(40, 17, 26)], fill='#f4efe6')
def lead(r):
    r.desk(); r.screen(12, 30, 21, 23, 7, [(14, 4, 25, '#f7f3d0'), (10, 4, 11, '#e2622f'), (9, 4, 11, '#e2622f'), (10, 14, 25, '#1d5f86'), (6, 4, 20, '#f7f3d0')]); r.keys(); r.mug(17, 46, '#e2622f'); r.plant(6, 6)
    r.box(32, 7, 19, 9, 10, 2, ('#f7f3e8', '#c9c2b0', '#ddd6c4')); r.lamp(55, 11)
def office():
    """빈 사무실: 바닥, 바깥벽, 창문, 통로에 놓인 물건"""
    r = Room(1); d = r.d
    r.poly([P(0, RY, -5), P(RX, RY, -5), P(RX, RY), P(0, RY)], '#4b4452'); r.poly([P(RX, 0, -5), P(RX, RY, -5), P(RX, RY), P(RX, 0)], '#5a5262')
    r.poly([P(0, 0), P(RX, 0), P(RX, RY), P(0, RY)], '#a39d96')
    for i in range(12, RX, 12): d.line([P(i, 0), P(i, RY)], fill='#9a948e')
    for i in range(12, RY, 12): d.line([P(0, i), P(RX, i)], fill='#9a948e')
    r.onL(0, 0, RY, RZ, '#b9b3a6'); r.onR(0, 0, RX, RZ, '#cbc5b7'); r.onL(0, 0, RY, 5, '#7d6a5e'); r.onR(0, 0, RX, 5, '#8c776a')
    for y in (26, 100, 174):                       # 왼쪽 벽 창문
        r.onL(y, 32, 40, 32, '#f4efe6'); r.onL(y + 3, 35, 16, 26, '#9fd4e6'); r.onL(y + 21, 35, 16, 26, '#9fd4e6')
        r.poly([P(0, y + 5, 59), P(0, y + 11, 59), P(0, y + 5, 45)], '#d3eef6', None); r.poly([P(0, y + 23, 59), P(0, y + 29, 59), P(0, y + 23, 45)], '#d3eef6', None)
    r.onR(44, 31, 62, 34, '#8f949a'); r.onR(47, 34, 56, 28, '#fbfaf5')                          # 화이트보드
    for k, (x, z, w, c) in enumerate(((31, 56, 20, '#3a72c8'), (31, 51, 30, '#7c8794'), (31, 46, 24, '#7c8794'), (62, 56, 14, '#c9382d'), (62, 51, 16, '#7c8794'), (31, 39, 40, '#3f9150'))): d.line([P(x + 20, 0, z), P(x + 20 + w, 0, z)], fill=c)
    for x, c in ((130, '#f2b05e'), (152, '#8fb8d8'), (174, '#c9a0b8')): r.onR(x, 40, 16, 18, '#a34e30'); r.onR(x + 2, 42, 12, 14, c)
    a, b = P(208, 0, 54); d.ellipse([a - 8, b - 10, a + 8, b + 9], fill='#f7f3e8', outline=INK); d.line([(a, b - 6), (a, b), (a + 4, b + 3)], fill=INK)
    r.onR(268, 0, 28, 58, '#8a3f28'); r.onR(271, 0, 22, 55, '#c96a3c'); r.onR(275, 30, 14, 18, '#9fd4e6'); a, b = P(290, 0, 24); d.rectangle([a - 1, b - 1, a + 1, b + 1], fill='#f6d87a', outline=INK)
    top = ('#e8e4d6', '#a9a79a', '#c2c0b1')
    r.box(-4, -4, RZ, 4, RY + 4, 3, top); r.box(0, -4, RZ, RX, 4, 3, top); r.box(-4, RY, -5, 4, 4, RZ + 8, ('#e8e4d6', '#4b4452', '#5a5262')); r.box(RX, -4, -5, 4, 4, RZ + 8, ('#e8e4d6', '#4b4452', '#5a5262'))
    def pot(x, y, c):
        a, b = P(x, y); d.ellipse([a - 9, b - 4, a + 9, b + 4], fill='#8c8680'); d.polygon([(a - 6, b - 10), (a + 6, b - 10), (a + 4, b + 1), (a - 4, b + 1)], fill=c, outline=INK)
        for i, j in ((-9, -17), (8, -18), (-6, -25), (5, -27), (-1, -31), (-3, -16), (4, -15)): d.polygon([(a - 1, b - 10), (a + i - 3, b + j + 2), (a + i, b + j - 3), (a + i + 3, b + j + 2), (a + 1, b - 10)], fill='#4f9b3e' if i % 2 else '#74c04f', outline='#22502a')
    r.box(226, 1, 0, 32, 10, 46, WOOD)                                                          # 책장
    for z in (4, 18, 32):
        r.onR(229, z, 26, 11, '#5b2f22', INK, 11)
        for k, c in enumerate(('#d9573c', '#f1e6d0', '#3f8a6b', '#4f6fa8', '#f0b040', '#d9573c', '#7c8794')): r.onR(230 + k * 3.5, z + 1, 2.5, 7 + (k * 5 + z) % 3, c, None, 11)
    r.box(308, 4, 0, 12, 12, 20, ('#f4f6f8', '#aab4c0', '#cdd5de')); a, b = P(314, 10, 20); d.rectangle([a - 5, b - 13, a + 5, b], fill='#8fd0ea', outline=INK); d.line([(a - 3, b - 11), (a - 3, b - 4)], fill='#d3eef6')   # 정수기
    r.box(4, 212, 0, 14, 20, 18, ('#dcdfe4', '#8b8f99', '#b4b8c1')); r.box(6, 215, 18, 9, 13, 1, ('#ffffff', '#c9c2b0', '#ddd6c4')); pot(10, 200, '#5f86ad')   # 복사기
    return r
ROOMS = dict(plan=plan, dev=dev, design=art, qa=qa, user=user, lead=lead)
office().im.save(f'{OUT}/office.png')
sheet = Image.new('RGBA', (len(ROOMS) * 134, 4 * 118))
for n, f in enumerate(ROOMS.values()):
    ox, oy = GX + n % 3 * STEP, GY + n // 3 * STEP
    CX, CY = X0 + ox - oy, Y0 + (ox + oy) // 2
    for row in range(4):
        PH = max(0, row - 1); r = Room(row > 0); f(r); chair(r)
        sheet.paste(r.im.crop((CX - 67, CY - 50, CX + 67, CY + 68)), (n * 134, row * 118))
sheet.save(f'{OUT}/rooms.png')
