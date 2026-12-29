"""현황판의 사무실을 도트로 그린다. office.png 는 빈 사무실, 나머지는 같은 크기로 겹치는 직원 자리 (1 은 일할 때, 0 은 쉴 때).
쓰는 법: python 방_그리기.py 나올폴더"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
OUT = sys.argv[1]; W, H, S, WALL = 510, 340, 64, 48
RX, RY, RZ, X0, Y0, GAP, STEP = 296, 202, 74, 208, 82, 22, 94     # 사무실 크기, 맨 뒤 모서리가 찍히는 점, 벽과 자리 사이, 자리 간격
CX, CY, DOWN = X0, Y0, 0                                        # 지금 그리는 자리의 모서리. DOWN 은 벽 장식을 낮추는 만큼
INK = '#2b2530'
def P(x, y, z=0): return (round(CX + x - y), round(CY + (x + y) / 2 - z + DOWN))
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
    def shell(s):
        on = s.on; a, b = ('#8f949a', '#a1a5a8') if on else ('#7d7a80', '#89868b')
        s.poly([P(0, 0), P(S, 0), P(S, S), P(0, S)], '#8b8790' if on else '#74707a', '#69656f')
        s.onL(0, 0, S, WALL, a); s.onR(0, 0, S, WALL, b)
        if on:   # 모니터 빛
            s.onL(4, 0, 52, 40, '#8fc3cf', None); s.onR(0, 0, 40, 36, '#a5dbe4', None); s.onR(0, 0, 24, 28, '#b8f0f7', None)
        s.box(-3, -3, WALL, 3, S + 3, 3, ('#d8d6c6', '#a9a79a', '#c2c0b1')); s.box(0, -3, WALL, S, 3, 3, ('#d8d6c6', '#a9a79a', '#c2c0b1'))
        s.box(-3, S, 0, 3, 3, WALL + 3, ('#d8d6c6', '#4b4452', '#5a5262')); s.box(S, -3, 0, 3, 3, WALL + 3, ('#d8d6c6', '#4b4452', '#5a5262'))
    def desk(s):
        global DOWN
        DOWN = 0; T = 19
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
            for zz, a, b, c in code: s.d.line([P(x, y + a, z + zz), P(x, y + b, z + zz)], fill=c)
    def keys(s, y=16, x=12):
        s.box(x, y, 19, 6, 17, 1, ('#5f86ad', '#2f3d5c', '#38496b')); s.d.line([P(x + 2, y + 2, 20), P(x + 2, y + 14, 20)], fill='#86aed2'); s.d.line([P(x + 4, y + 2, 20), P(x + 4, y + 14, 20)], fill='#86aed2')
    def mug(s, x, y, c='#f4efe6'):
        a, b = P(x, y, 19); s.d.rectangle([a - 3, b - 6, a + 3, b], fill=c, outline=INK); s.d.rectangle([a + 4, b - 5, a + 5, b - 2], outline=INK); s.d.line([a - 2, b - 5, a + 2, b - 5], fill='#5b2f22')
        if s.on: [s.im.putpixel((a + i, b - 9 - j), (255, 255, 255, 255)) for i, j in ((-1, 0), (0, 1), (0, 2), (-1, 3), (-1, 4), (1, 6))]
    def plant(s, x, y, z=19, pot='#5f86ad'):
        a, b = P(x, y, z); s.d.rectangle([a - 4, b - 6, a + 4, b], fill=pot, outline=INK)
        for i, j in ((-5, -10), (-2, -13), (1, -14), (4, -11), (-1, -9), (3, -8)): s.d.polygon([(a + i - 2, b + j + 3), (a + i, b + j - 2), (a + i + 2, b + j + 3)], fill='#4f9b3e' if i % 2 else '#74c04f', outline='#22502a')
    def books(s, x, y, cs=('#d9573c', '#f1e6d0', '#3f8a6b')):
        for i, c in enumerate(cs): s.box(x + i % 2, y, 19 + i * 3, 10, 13, 3, (c, mix(c, INK, .35), '#f1e6d0'))
    def lamp(s, x, y):
        a, b = P(x, y, 19); s.d.ellipse([a - 5, b - 3, a + 5, b + 2], fill='#e2622f', outline=INK); s.d.line([(a + 1, b - 2), (a + 3, b - 12), (a - 4, b - 18)], fill=INK, width=2)
        s.d.polygon([(a - 13, b - 13), (a - 9, b - 20), (a - 3, b - 20), (a - 4, b - 11)], fill='#ee7a3f', outline=INK)
        if s.on: s.d.line([(a - 11, b - 11), (a - 6, b - 10)], fill='#ffe9a8', width=2)
    def note(s, x, z, w=9, h=13, c='#f4efe6', ln='#7c8794', n=4):
        s.onR(x, z, w, h, c)
        for i in range(n): s.d.line([P(x + 2, 0, z + h - 3 - i * 2.6), P(x + w - 2 - i % 2 * 2, 0, z + h - 3 - i * 2.6)], fill=ln)
        a, b = P(x + 1, 0, z + h); s.d.rectangle([a, b, a + 1, b + 1], fill='#e2622f')
    def frameL(s, y, z, d, h, c): s.onL(y, z, d, h, '#a34e30'); s.onL(y + 2, z + 2, d - 4, h - 4, c)

CAST = Image.open(Path(__file__).parent / '캐릭터/직원.png')     # 출처는 캐릭터/출처.md
def person(r, n):
    ch = ('#ee9a58', '#a34e30', '#c96a3c'); a, b = P(42, 42)
    r.d.ellipse([a - 20, b - 6, a + 20, b + 11], fill='#6b6772' if r.on else '#57535e')
    for x, y in ((31, 31), (31, 51), (51, 31)): r.box(x, y, 0, 2, 2, 7, ch)
    r.box(31, 31, 7, 22, 22, 2, ch); r.box(51, 51, 0, 2, 2, 7, ch)
    m = CAST.crop((n * 32, 64 * r.on, n * 32 + 32, 64 * r.on + 64)); m = m.crop(m.getbbox())
    r.im.alpha_composite(m, (a - m.width // 2, b - m.height + 1))

CODE = [(14, 3, 12, '#1d5f86'), (11, 6, 18, '#f7f3d0'), (8, 6, 15, '#1d5f86'), (5, 3, 20, '#f7f3d0')]
def plan(r):
    r.frameL(12, 40, 14, 14, '#d9c08a'); r.frameL(34, 40, 18, 13, '#f4efe6')
    for i, c in enumerate(('#f6d87a', '#f1a6a0', '#a6d6c0', '#f4efe6', '#f6d87a', '#a9c6ee')): r.note(10 + i % 3 * 14, 41 - i // 3 * 12, 10, 9, c, '#7a6a60', 2)
    r.desk(); r.screen(); r.keys(); r.books(3, 47); r.plant(6, 6); r.mug(17, 44); r.lamp(55, 11)
    r.box(30, 6, 19, 14, 10, 1, ('#f7f3e8', '#c9c2b0', '#ddd6c4')); r.d.line([P(37, 6, 20), P(37, 16, 20)], fill='#b8b09e')
def dev(r):
    r.frameL(38, 42, 14, 12, '#2c3350'); r.note(44, 34); r.note(28, 40, 11, 12, '#a9c6ee', '#39435f', 3)
    r.desk(); r.screen(6, 24, 20, 23, 7, CODE); r.screen(32, 20, 16, 23, 7, CODE[1:]); r.keys(20); r.mug(16, 45, '#5f86ad')
    r.box(28, 4, 19, 11, 12, 15, ('#5a6480', '#333c5c', '#2c3350'))
    for i in range(3): a, b = P(39, 7, 30 - i * 4); r.d.line([a, b, a - 2, b + 1], fill='#6ff0a8' if r.on else '#59647e')
    r.plant(54, 10, 19, '#e2622f')
def art(r):
    r.frameL(10, 38, 18, 16, '#f2b05e'); r.poly([P(0, 13, 41), P(0, 25, 41), P(0, 18, 50)], '#3f8a6b', None); r.frameL(36, 40, 15, 13, '#8f7fd0')
    for i, c in enumerate(('#e2622f', '#f6c84c', '#3f8a6b', '#4f93d0', '#8f5fc0', '#e88aa0')): r.onR(12 + i % 3 * 9, 42 - i // 3 * 9, 8, 8, c)
    r.note(46, 34, 11, 14, '#f4efe6', '#e2622f', 2)
    r.desk(); r.screen(12, 28, 20, 23, 7, [(6, 4, 22, '#3f8a6b'), (7, 6, 18, '#3f8a6b'), (8, 8, 15, '#3f8a6b'), (12, 18, 20, '#f6c84c'), (13, 18, 20, '#f6c84c')])
    r.box(12, 18, 19, 8, 18, 1, ('#e6e2d8', '#8b8791', '#a8a4ae')); r.mug(16, 48, '#e88aa0'); r.plant(6, 6, 19, '#f4efe6')
    a, b = P(36, 11, 19); r.d.rectangle([a - 4, b - 8, a + 4, b], fill='#5f86ad', outline=INK)
    for i, c in ((-3, '#e2622f'), (0, '#f6c84c'), (3, '#3f8a6b')): r.d.line([(a + i, b - 9), (a + i * 2, b - 16)], fill=INK, width=1); r.d.rectangle([a + i * 2 - 1, b - 18, a + i * 2 + 1, b - 15], fill=c)
    r.lamp(55, 11)
def qa(r):
    r.frameL(12, 40, 16, 14, '#f4efe6'); r.frameL(38, 40, 13, 13, '#e6b7a8')
    r.onR(12, 26, 24, 27, '#a34e30'); r.onR(14, 28, 20, 23, '#f7f3e8')
    for i in range(4):
        z = 46 - i * 5; r.onR(16, z, 3, 3, '#ffffff'); r.d.line([P(22, 0, z + 1), P(31, 0, z + 1)], fill='#7c8794')
        if i < 3: a, b = P(17, 0, z + 1); r.d.line([(a - 1, b), (a, b + 1), (a + 3, b - 4)], fill='#c9352b')
    r.note(46, 34, 10, 13, '#f6d87a')
    r.desk(); r.screen(14, 28, 20, 23, 7, [(13, 4, 9, '#c9352b'), (10, 4, 20, '#f7f3d0'), (7, 4, 16, '#f7f3d0')]); r.keys(); r.books(3, 47, ('#4f6fa8', '#d9573c')); r.mug(17, 44); r.lamp(55, 11)
    a, b = P(38, 11, 19); r.d.line([(a + 3, b), (a + 8, b + 4)], fill='#8a3f28', width=3); r.d.ellipse([a - 6, b - 7, a + 5, b + 2], fill='#c9f2fa', outline=INK)
def user(r):
    r.frameL(12, 38, 18, 16, '#74c04f'); r.frameL(38, 40, 13, 13, '#f6d87a')
    r.onR(14, 28, 20, 25, '#f6c84c')
    a, b = P(24, 0, 41); r.d.line([(a - 3, b - 5), (a, b - 7), (a + 3, b - 3), (a, b), (a, b + 3)], fill=INK, width=2); r.d.rectangle([a - 1, b + 7, a + 1, b + 8], fill=INK)
    r.note(44, 34, 12, 14, '#f4efe6', '#8f5fc0', 3)
    r.desk(); r.screen(12, 30, 22, 23, 7, [(5, 3, 25, '#3f8a6b'), (6, 3, 25, '#3f8a6b'), (10, 10, 13, '#e2622f'), (11, 10, 13, '#e2622f'), (14, 18, 21, '#ffffff')])
    a, b = P(15, 28, 19); r.d.rectangle([a - 7, b - 3, a + 7, b + 2], fill='#f4efe6', outline=INK); r.d.point([(a - 4, b - 1), (a - 5, b), (a - 3, b), (a - 4, b + 1)], fill=INK); r.d.rectangle([a + 3, b - 1, a + 4, b], fill='#e2622f')
    r.mug(16, 48, '#74c04f'); r.plant(6, 6, 19, '#e2622f')
    r.box(34, 5, 19, 12, 12, 7, ('#e8b27c', '#a86b42', '#c98a58')); r.d.line([P(40, 5, 26), P(40, 17, 26)], fill='#f4efe6')
def lead(r):
    r.frameL(12, 40, 14, 14, '#f4efe6'); a, b = P(0, 44, 47); r.d.ellipse([a - 6, b - 8, a + 6, b + 7], fill='#f7f3e8', outline=INK); r.d.line([(a, b - 5), (a, b), (a + 3, b + 2)], fill=INK)
    r.onR(10, 25, 46, 28, '#a34e30'); r.onR(12, 27, 42, 24, '#dcb27c')
    for x, z, c in ((15, 40, '#f4efe6'), (28, 37, '#f6d87a'), (42, 41, '#a9c6ee'), (19, 29, '#f1a6a0'), (36, 28, '#f4efe6')): r.onR(x, z, 8, 8, c)
    r.d.line([P(19, 0, 47), P(32, 0, 44), P(46, 0, 48), P(40, 0, 35), P(23, 0, 36)], fill='#d6352b')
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
    for y in (18, 76, 134):                       # 왼쪽 벽 창문
        r.onL(y, 32, 40, 32, '#f4efe6'); r.onL(y + 3, 35, 16, 26, '#9fd4e6'); r.onL(y + 21, 35, 16, 26, '#9fd4e6')
        r.poly([P(0, y + 5, 59), P(0, y + 11, 59), P(0, y + 5, 45)], '#d3eef6', None); r.poly([P(0, y + 23, 59), P(0, y + 29, 59), P(0, y + 23, 45)], '#d3eef6', None)
    r.onR(24, 31, 62, 34, '#8f949a'); r.onR(27, 34, 56, 28, '#fbfaf5')                          # 화이트보드
    for k, (x, z, w, c) in enumerate(((31, 56, 20, '#3a72c8'), (31, 51, 30, '#7c8794'), (31, 46, 24, '#7c8794'), (62, 56, 14, '#c9382d'), (62, 51, 16, '#7c8794'), (31, 39, 40, '#3f9150'))): d.line([P(x, 0, z), P(x + w, 0, z)], fill=c)
    for x, c in ((104, '#f2b05e'), (126, '#8fb8d8'), (148, '#c9a0b8')): r.onR(x, 40, 16, 18, '#a34e30'); r.onR(x + 2, 42, 12, 14, c)
    a, b = P(184, 0, 52); d.ellipse([a - 8, b - 10, a + 8, b + 9], fill='#f7f3e8', outline=INK); d.line([(a, b - 6), (a, b), (a + 4, b + 3)], fill=INK)
    r.onR(226, 0, 28, 58, '#8a3f28'); r.onR(229, 0, 22, 55, '#c96a3c'); r.onR(233, 30, 14, 18, '#9fd4e6'); a, b = P(248, 0, 24); d.rectangle([a - 1, b - 1, a + 1, b + 1], fill='#f6d87a', outline=INK)
    top = ('#e8e4d6', '#a9a79a', '#c2c0b1')
    r.box(-4, -4, RZ, 4, RY + 4, 3, top); r.box(0, -4, RZ, RX, 4, 3, top); r.box(-4, RY, -5, 4, 4, RZ + 8, ('#e8e4d6', '#4b4452', '#5a5262')); r.box(RX, -4, -5, 4, 4, RZ + 8, ('#e8e4d6', '#4b4452', '#5a5262'))
    def pot(x, y, c):
        a, b = P(x, y); d.ellipse([a - 9, b - 4, a + 9, b + 4], fill='#8c8680'); d.polygon([(a - 6, b - 10), (a + 6, b - 10), (a + 4, b + 1), (a - 4, b + 1)], fill=c, outline=INK)
        for i, j in ((-9, -17), (8, -18), (-6, -25), (5, -27), (-1, -31), (-3, -16), (4, -15)): d.polygon([(a - 1, b - 10), (a + i - 3, b + j + 2), (a + i, b + j - 3), (a + i + 3, b + j + 2), (a + 1, b - 10)], fill='#4f9b3e' if i % 2 else '#74c04f', outline='#22502a')
    r.box(270, 4, 0, 12, 12, 20, ('#f4f6f8', '#aab4c0', '#cdd5de')); a, b = P(276, 10, 20); d.rectangle([a - 5, b - 13, a + 5, b], fill='#8fd0ea', outline=INK); d.line([(a - 3, b - 11), (a - 3, b - 4)], fill='#d3eef6')   # 정수기
    r.box(4, 168, 0, 14, 20, 18, ('#dcdfe4', '#8b8f99', '#b4b8c1')); r.box(6, 171, 18, 9, 13, 1, ('#ffffff', '#c9c2b0', '#ddd6c4')); pot(9, 156, '#5f86ad')   # 복사기
    pot(286, 194, '#e2622f')
    return r
ROOMS = dict(plan=plan, dev=dev, design=art, qa=qa, user=user, lead=lead)
office().im.save(f'{OUT}/office.png')
for n, (k, f) in enumerate(ROOMS.items()):
    ox, oy = GAP + n % 3 * STEP, GAP + n // 3 * STEP
    for on in (0, 1):
        CX, CY = X0 + ox - oy, Y0 + (ox + oy) // 2
        r = Room(on); r.shell(); DOWN = 11; f(r); DOWN = 0; person(r, n); r.im.save(f'{OUT}/{k}{on}.png')
