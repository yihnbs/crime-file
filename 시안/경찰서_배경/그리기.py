"""밤의 경찰서 사무실 배경 시안 두 가지 + 대화창 미리보기.  python 그리기.py  (게임 파일은 읽기만 한다)

심문실(js/scenes/InterroScene.js)처럼 640×360 도트를 1칸씩 그린다. 번지는 선 없음.
재질마다 색 계단 6칸(0 밤 · 2 안 비춘 곳 · 5 스탠드 바로 아래)을 두고, 스탠드 빛을 계산해 계단을 고른다(도트 섞기)."""
import base64, io, random, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).parent
W, H = 640, 360
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16
BAY = np.tile(BAYER, (H // 4, W // 4))

# ------------------------------------------------------------------ 색 계단
def hx(s): return tuple(int(s[i:i+2], 16) for i in (0, 2, 4))
RAMPS = {
    'ink':    '04060f 04060f 04060f 070918 0d0b18 150f1a',
    'wall':   '080c1e 0f1531 161e40 242547 3d3046 5c4248',
    'wall2':  '070a19 0c112a 121935 1f1f3d 33293d 4c3840',
    'floor':  '05070f 090d1f 0e142c 191a30 2c2332 423138',
    'wood':   '0b0917 160f22 24182d 432a32 6e4535 a06b3d',
    'woodd':  '070610 0e0a18 171022 291b28 45292c 65402f',
    'metal':  '0b1024 17203f 26325a 3f4668 686276 a0907e',
    'paper':  '2a3052 454e78 6a74a0 a19a9c d8c49a fbeab8',
    'folder': '1c1a30 2e2a42 494052 7a5f4c b0884f e0b566',
    'shirt':  '131a36 232d55 394673 696a84 a89a90 e4ceaa',
    'jacket': '080a18 10152c 19213f 2a2b45 453a4a 66504e',
    'tie':    '10091a 1d0d20 33122a 501a2e 7c2a32 a8423a',
    'skin':   '150f20 271a2c 422a38 6b3f40 9c6248 cf9262',
    'hair':   '05060e 0a0c1a 121628 1f2032 342d38 4c4044',
    'grey':   '1c2038 2e3452 474e70 686a82 948c8c c4b6a0',
    'leather':'06070f 0c0e1c 141829 222337 3a2e3c 543e42',
    'glass':  '0b1130 111a44 182558 182558 1e2c62 253468',
    'frame':  '05070f 0b0f22 121833 222443 3a2f43 55404a',
    'shade':  '06130f 0c2320 12342f 1a463a 2a5c45 3d7a54',
    'board':  '130f1e 1e1728 2c2132 45302f 694735 8d623d',
    'mug':    '121a38 1f2c58 2f4278 525a80 857a82 bda88c',
}
# 빛을 안 타는 색 (창밖, 전구, 창가의 테두리 빛)
FLAT = {'sky0': '141f4c', 'sky1': '1c2a5e', 'sky2': '263870', 'city': '0c1234', 'city2': '111943', 'win': 'ffdf94', 'win2': 'a3b8ea', 'rain': '5f74b4', 'drop': 'a3b8ea',
        'rim': '4f66ab', 'rim2': '8ea3dc', 'bulb': 'fff6d0', 'lampin': 'ffdf94', 'red': 'ff4d55', 'glint': 'cfd6e8', 'steam': '6a6f94'}
NAMES = list(RAMPS) + list(FLAT)
ID = {n: i for i, n in enumerate(NAMES)}
LUT = np.array([[hx(c) for c in RAMPS[n].split()] for n in RAMPS] + [[hx(FLAT[n])] * 6 for n in FLAT], np.uint8)

class Canvas:
    def __init__(s):
        s.m = Image.new('L', (W, H), ID['wall']); s.b = Image.new('F', (W, H), 0.0)      # 재질, 밝기 더하기
        s.dm, s.db = ImageDraw.Draw(s.m), ImageDraw.Draw(s.b)
    def poly(s, mat, pts, b=0.0):
        pts = [(round(x), round(y)) for x, y in pts]; s.dm.polygon(pts, fill=ID[mat]); s.db.polygon(pts, fill=float(b))
    def rect(s, mat, x0, y0, x1, y1, b=0.0): s.poly(mat, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], b)
    def line(s, mat, pts, w=1, b=0.0):
        pts = [(round(x), round(y)) for x, y in pts]; s.dm.line(pts, fill=ID[mat], width=w); s.db.line(pts, fill=float(b), width=w)
    def oval(s, mat, cx, cy, rx, ry, b=0.0):
        box = (round(cx - rx), round(cy - ry), round(cx + rx), round(cy + ry)); s.dm.ellipse(box, fill=ID[mat]); s.db.ellipse(box, fill=float(b))
    def dot(s, mat, x, y, b=0.0): s.rect(mat, round(x), round(y), round(x), round(y), b)
    def shape(s, mat, pts, b=0.0, edge='ink'):
        """테두리 있는 면"""
        s.poly(mat, pts, b)
        if edge: s.line(edge, list(pts) + [pts[0]])
    def render(s, light):
        m = np.array(s.m); v = light + np.array(s.b)
        lv = np.clip(np.floor(v + BAY), 0, 5).astype(int)
        return Image.fromarray(LUT[m, lv])

# ------------------------------------------------------------------ 빛
YY, XX = np.mgrid[0:H, 0:W].astype(float)
def glow(cx, cy, rx, ry, k): return k * np.clip(1 - np.sqrt(((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2), 0, 1)
def cone(x, y, lx, rx, by, k):
    """전등 갓 (x,y) 에서 아래 lx~rx 로 퍼지는 빛"""
    t = np.clip((YY - y) / (by - y), 0, 1)
    l = x - 14 + (lx - x + 14) * t; r = x + 14 + (rx - x - 14) * t
    inside = np.clip((np.minimum(XX - l, r - XX) + 24) / 70, 0, 1)
    return k * inside * (YY >= y) * np.clip(1.25 - t * .6, 0, 1) * np.clip((by + 80 - YY) / 80, 0, 1)

# ------------------------------------------------------------------ 공통 물건
def window(c, x0, y0, x1, y1, panes, seed=3, blind=0):
    r = random.Random(seed)
    c.rect('frame', x0 - 7, y0 - 7, x1 + 7, y1 + 7)
    c.rect('sky0', x0, y0, x1, y1)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            t = (y - y0) / (y1 - y0) * 2 + BAYER[y & 3, x & 3]
            c.dot(['sky0', 'sky1', 'sky2'][min(2, int(t))], x, y)
    # 건너편 건물 두 겹과 켜진 창
    for layer, mat, lo, hi, gap in ((0, 'city2', .22, .62, 0), (1, 'city', .48, .80, 3)):
        x = x0
        while x < x1:
            w = r.randint(22, 46); top = int(y0 + (y1 - y0) * r.uniform(lo, hi))
            c.rect(mat, x, top, min(x + w, x1), y1)
            if r.random() < .4: c.rect(mat, x + w // 3, top - 7, min(x + w // 3 + 6, x1), top)
            for wy in range(top + 5, y1 - 4, 9):
                for wx in range(x + 4, min(x + w - 3, x1 - 2), 7):
                    if r.random() < (.09 if layer == 0 else .15): c.rect('win' if r.random() < .6 else 'win2', wx, wy, wx + 1, wy + 2)
            x += w + gap + 1
    # 빗줄기: 비스듬한 짧은 선
    for _ in range(int((x1 - x0) * (y1 - y0) / 260)):
        x = r.randint(x0, x1); y = r.randint(y0, y1); n = r.randint(5, 13)
        for i in range(n):
            px, py = x - i // 3, y + i
            if x0 <= px <= x1 and py <= y1: c.dot('rain', px, py)
    # 유리에 맺혀 흐르는 물방울
    for _ in range((x1 - x0) // 8):
        x = r.randint(x0 + 2, x1 - 2); y = r.randint(y0 + 4, y1 - 4)
        c.dot('drop', x, y); c.dot('rain', x, y - 1)
        if r.random() < .25:
            for i in range(2, r.randint(8, 22)):
                if y - i > y0: c.dot('rain', x + (1 if i % 7 > 4 else 0), y - i)
    for i in range(1, panes):
        x = x0 + (x1 - x0) * i // panes
        c.rect('frame', x - 2, y0, x + 2, y1); c.rect('rim', x - 2, y0, x - 2, y1)
    if blind:
        for y in range(y0, y0 + blind, 6): c.rect('metal', x0, y, x1, y + 2, -.5); c.rect('ink', x0, y + 3, x1, y + 3)
        c.rect('metal', x0, y0 + blind, x1, y0 + blind + 3, .3)
        c.line('frame', [(x1 - 18, y0 + blind), (x1 - 18, y0 + blind + 34)]); c.rect('metal', x1 - 20, y0 + blind + 34, x1 - 17, y0 + blind + 39)
    c.rect('rim', x0 - 1, y1 + 1, x1 + 1, y1 + 1)
    c.shape('frame', [(x0 - 12, y1 + 8), (x1 + 12, y1 + 8), (x1 + 16, y1 + 15), (x0 - 16, y1 + 15)], .6)

def corkboard(c, x0, y0, x1, y1, seed=5):
    r = random.Random(seed)
    c.shape('frame', [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    c.rect('board', x0 + 4, y0 + 4, x1 - 4, y1 - 4)
    for _ in range(int((x1 - x0) * (y1 - y0) / 18)): c.dot('board', r.randint(x0 + 5, x1 - 5), r.randint(y0 + 5, y1 - 5), r.choice((-1, 1)))
    y = y0 + 10
    while y < y1 - 22:
        x = x0 + 9
        while x < x1 - 20:
            w, h = r.randint(15, 24), r.randint(17, 25); sk = r.choice((-2, -1, 0, 1, 2))
            w = min(w, x1 - 8 - x); h = min(h, y1 - 8 - y)
            c.poly('ink', [(x + 2, y + 2), (x + w + 2, y + 2 + sk), (x + w - sk + 2, y + h + 2 + sk), (x - sk + 2, y + h + 2)])
            c.poly('paper', [(x, y), (x + w, y + sk), (x + w - sk, y + h + sk), (x - sk, y + h)], -.4)
            for ly in range(y + 6, y + h - 3, 4): c.line('paper', [(x + 3, ly), (x + w - r.randint(3, 8), ly + sk // 2)], 1, -2)
            c.rect('tie', x + w // 2 - 1, y - 1, x + w // 2 + 1, y + 1, 1.2)
            x += w + r.randint(5, 10)
        y += 31

def stack(c, x, y, w, n, seed, d=12, sk=6, lift=0):
    """서류 더미. (x,y) = 맨 아래 앞 왼쪽 모서리, d = 윗면 깊이, sk = 안쪽으로 밀리는 정도"""
    r = random.Random(seed)
    c.poly('ink', [(x - 3, y + 2), (x + w + 6, y + 2), (x + w + sk + 6, y - d + 2), (x + sk - 3, y - d + 2)], -1)
    for i in range(n):
        dx = r.randint(-3, 3); top = y - (i + 1) * 4
        mat = 'folder' if r.random() < .3 else 'paper'
        c.rect(mat, x + dx, top, x + dx + w, top + 3, -.6 + lift); c.rect('ink', x + dx, top + 4, x + dx + w, top + 4)
        c.poly(mat, [(x + dx + w, top), (x + dx + w + sk, top - d), (x + dx + w + sk, top - d + 3), (x + dx + w, top + 3)], -1.4)
    top = y - n * 4 - 1
    face = [(x, top), (x + w, top), (x + w + sk, top - d), (x + sk, top - d)]
    c.shape('paper', face, .2 + lift)
    for k in (.25, .45, .65): c.line('paper', [(x + 6 + sk * k, top - d * k), (x + w * r.uniform(.5, .85) + sk * k, top - d * k)], 1, -1.6)
    c.poly('folder', [(x + w - 14 + sk, top - d), (x + w - 2 + sk, top - d), (x + w - 4 + sk, top - d - 3), (x + w - 12 + sk, top - d - 3)], 0)

def cup(c, x, y, h=17):
    c.poly('ink', [(x - 9, y), (x + 12, y - 2), (x + 10, y + 3), (x - 8, y + 3)])
    c.shape('paper', [(x - 8, y - h), (x + 8, y - h), (x + 6, y), (x - 6, y)], -.6)
    c.shape('folder', [(x - 7, y - h + 6), (x + 7, y - h + 6), (x + 6, y - 5), (x - 6, y - 5)], -.4)
    c.shape('paper', [(x - 9, y - h - 3), (x + 9, y - h - 3), (x + 9, y - h), (x - 9, y - h)], .4)

def mug(c, x, y):
    c.poly('ink', [(x - 12, y - 1), (x + 17, y - 3), (x + 15, y + 4), (x - 10, y + 4)])
    c.line('mug', [(x + 9, y - 16), (x + 16, y - 15), (x + 16, y - 7), (x + 9, y - 5)], 3, .4)
    c.shape('mug', [(x - 11, y - 21), (x + 11, y - 21), (x + 10, y - 1), (x + 6, y + 2), (x - 6, y + 2), (x - 10, y - 1)], .5)
    c.oval('mug', x, y - 21, 11, 3, 1.6); c.oval('woodd', x, y - 21, 8, 2)

def steam(c, x, y):
    for i in range(20):
        dx = round(2.5 * np.sin(i / 3.2))
        if i % 5 != 4: c.dot('steam', x + dx, y - i)
        if 6 < i < 16 and i % 3: c.dot('steam', x + 6 - dx, y - i + 2)

def lamp(c, base, joint, head, aim=-1, s=1.0):
    """목이 꺾이는 책상 스탠드. head = 갓 꼭대기, aim = 갓이 벌어지는 쪽"""
    bx, by = base; hx_, hy = head
    c.oval('ink', bx + 3, by + 3, 25 * s, 7 * s)
    c.oval('metal', bx, by, 23 * s, 7 * s, -.6); c.oval('metal', bx, by - 3 * s, 20 * s, 5 * s, .4)
    for a, b in ((( bx, by - 4), joint), (joint, (hx_, hy))):
        c.line('ink', [a, b], max(3, round(7 * s))); c.line('metal', [a, b], max(1, round(3 * s)), .6)
    c.oval('metal', *joint, 5 * s, 5 * s, .8); c.oval('ink', *joint, 1.5, 1.5)
    k = aim
    hood = [(hx_ - 9 * s * k, hy - 6 * s), (hx_ + 10 * s * k, hy - 9 * s), (hx_ + 37 * s * k, hy + 14 * s), (hx_ - 9 * s * k, hy + 26 * s)]
    c.shape('shade', hood, .2)
    c.line('shade', [hood[0], hood[1], hood[2]], 2, 2)
    mx, my = (hood[2][0] + hood[3][0]) / 2, (hood[2][1] + hood[3][1]) / 2
    open_ = [hood[2], (mx + 5 * s * k, my + 5 * s), hood[3], (mx - 2 * s * k, my - 5 * s)]
    c.shape('lampin', open_, edge='ink'); c.oval('bulb', mx + 1 * k, my, 7 * s, 4 * s)

# ------------------------------------------------------------------ A안: 책상 너머 마주 앉은 선배
def senior_front(c):
    cx = 318
    # 의자 등받이
    c.shape('leather', [(232, 224), (228, 112), (240, 92), (270, 86), (366, 86), (396, 92), (408, 112), (404, 224)])
    c.line('leather', [(240, 98), (270, 93), (366, 93), (396, 98)], 2, 1.4)
    for x in (246, 390): c.line('ink', [(x, 100), (x, 224)], 2)
    # 몸통: 셔츠. 넓고 처진 어깨
    torso = [(299, 122), (272, 130), (250, 138), (238, 154), (232, 188), (240, 226), (398, 226), (406, 188), (398, 152), (386, 138), (364, 130), (339, 122)]
    c.shape('shirt', torso, -.3)
    # 셔츠 그늘과 주름
    c.poly('shirt', [(233, 188), (240, 160), (256, 150), (262, 226), (241, 226)], -1.3)
    c.poly('shirt', [(404, 188), (396, 158), (384, 150), (376, 226), (397, 226)], -.9)
    for p in ([(262, 150), (270, 176), (264, 204)], [(378, 150), (368, 178), (372, 204)], [(292, 190), (304, 204)], [(352, 186), (340, 204)], [(280, 212), (300, 218)]):
        c.line('shirt', p, 1, -1.5)
    c.line('ink', [(262, 152), (260, 186), (266, 204)], 1); c.line('ink', [(376, 152), (379, 186), (372, 204)], 1)
    # 어깨 멜빵 대신 단추선과 가슴 주머니
    c.line('shirt', [(cx + 5, 160), (cx + 6, 222)], 1, -1.4)
    for y in (184, 202): c.rect('shirt', cx + 8, y, cx + 9, y + 1, 1.5)
    c.line('shirt', [(350, 166), (374, 164), (373, 184), (362, 188), (351, 185), (350, 166)], 1, -1.3)
    c.rect('ink', 366, 157, 368, 167); c.rect('metal', 366, 156, 368, 158, 1)
    # 목
    c.shape('skin', [(303, 102), (335, 102), (337, 126), (319, 140), (301, 126)], -1.0)
    # 풀린 깃: 넓게 벌어져 목이 보인다
    c.shape('skin', [(304, 120), (336, 120), (321, 154)], -.5, None)
    c.shape('shirt', [(301, 116), (305, 125), (309, 146), (295, 142), (288, 126)], .5)
    c.shape('shirt', [(337, 116), (334, 125), (333, 148), (345, 141), (351, 126)], .2)
    # 느슨하게 내려온 넥타이: 깃 밑에서 나온 끈, 한참 내려와 비뚤어진 매듭
    for strap in ([(306, 134), (309, 130), (323, 156), (317, 159)], [(333, 133), (335, 138), (330, 159), (325, 156)]):
        c.shape('tie', strap, -.1)
    c.shape('tie', [(316, 155), (332, 159), (327, 171), (317, 167)], .4)
    c.shape('tie', [(317, 167), (327, 171), (335, 208), (326, 221), (316, 209)], -.1)
    c.line('tie', [(320, 173), (328, 209)], 1, 1.2)
    # 얼굴: 각진 턱, 벗겨진 이마
    head = [(296, 54), (300, 42), (310, 35), (326, 34), (338, 40), (343, 52), (343, 72), (340, 92), (332, 106), (322, 112), (312, 112), (303, 105), (297, 92), (295, 72)]
    c.oval('skin', 293, 78, 5, 10, -.8); c.oval('skin', 345, 78, 5, 10, -.3)
    c.shape('skin', head, -.9)
    # 눈 위는 그늘
    c.poly('skin', [(296, 60), (343, 60), (343, 64), (296, 64)], -1.5)
    c.poly('skin', [(296, 64), (343, 64), (343, 82), (326, 80), (320, 74), (313, 80), (296, 82)], -2.1)
    c.line('ink', [(301, 68), (313, 70)], 3); c.line('ink', [(326, 70), (338, 68)], 3)          # 눈썹
    c.rect('ink', 303, 75, 312, 76); c.rect('ink', 327, 75, 336, 76)                            # 반쯤 감긴 눈
    c.dot('grey', 309, 75, .6); c.dot('grey', 332, 75, .6)
    c.line('skin', [(303, 81), (312, 82)], 1, -.3); c.line('skin', [(327, 82), (336, 81)], 1, -.3)  # 눈 밑
    # 코
    c.poly('skin', [(319, 74), (322, 74), (326, 92), (321, 94)], -.2)
    c.line('ink', [(317, 93), (320, 95), (326, 93)], 1)
    # 입과 팔자 주름, 수염 자국
    c.line('skin', [(312, 95), (308, 103)], 1, -2.2); c.line('skin', [(329, 95), (333, 102)], 1, -2.2)
    c.line('ink', [(311, 102), (316, 101), (324, 101), (329, 103)], 1)
    c.line('skin', [(315, 105), (324, 105)], 1, -.2)
    r = random.Random(9)
    for _ in range(190):
        x, y = r.randint(299, 340), r.randint(92, 111)
        if c.m.getpixel((x, y)) == ID['skin']: c.dot('hair', x, y, .8)
    c.line('skin', [(306, 51), (316, 49), (330, 50)], 1, -2); c.line('skin', [(309, 57), (329, 56)], 1, -2)     # 이마 주름
    # 머리칼: 옆과 뒤는 남고 위는 성글다, 귀밑은 희끗
    c.shape('hair', [(295, 74), (290, 66), (290, 50), (297, 39), (309, 30), (326, 29), (340, 35), (348, 48), (348, 66), (343, 76), (341, 58), (336, 46), (329, 43), (322, 40), (314, 44), (305, 44), (299, 54), (297, 66)], .2)
    for p in ([(304, 36), (318, 33), (331, 37)], [(309, 40), (322, 37)], [(293, 52), (298, 43)]): c.line('hair', p, 1, 1.6)
    for x, y in ((293, 68), (294, 64), (292, 60), (296, 70), (345, 68), (344, 63), (346, 58), (342, 72)):
        c.line('grey', [(x, y), (x + 1, y - 3)], 1, -.6)
    # 창에서 들어오는 푸른 테두리 빛
    c.line('rim2', [(297, 39), (309, 30), (326, 29), (340, 35), (348, 48), (348, 66)])
    c.line('rim', [(290, 66), (290, 50), (297, 39)])
    c.line('rim', [(299, 122), (272, 130), (250, 138), (238, 154), (232, 188)]); c.line('rim2', [(339, 122), (364, 130), (386, 138), (398, 152), (406, 188)])

def arms_front(c):
    """책상에 올린 두 팔과 깍지 낀 손 (책상 윗면 뒤에 그린다)"""
    for pts in ([(236, 196), (300, 206), (298, 224), (240, 225), (222, 214)], [(402, 196), (338, 206), (340, 224), (398, 225), (416, 214)]):
        c.poly('ink', [(x, y + 4) for x, y in pts], -.4)
    for m, b in ((1, .1), (-1, -.2)):                      # 1 = 왼팔, -1 = 오른팔 (가운데 319 에서 뒤집기)
        P = lambda pts: [(319 - m * (319 - x), y) for x, y in pts]
        upper = P([(252, 142), (240, 152), (231, 180), (221, 208), (226, 218), (244, 220), (256, 204), (262, 176), (263, 152)])
        c.poly('shirt', upper, b)
        c.line('ink', P([(252, 142), (240, 152), (231, 180), (221, 208), (226, 218), (244, 220)]))
        c.line('ink', P([(263, 156), (262, 176), (256, 196)]))
        fore = P([(222, 208), (244, 196), (268, 198), (296, 204), (296, 221), (262, 224), (232, 222)])
        c.poly('shirt', fore, b + .2)
        c.line('ink', P([(244, 196), (268, 198), (296, 204), (296, 221), (262, 224), (232, 222), (222, 212)]))
        for p in ([(236, 204), (248, 210)], [(240, 214), (254, 214)], [(238, 176), (250, 186)], [(234, 188), (244, 196)]):
            c.line('shirt', P(p), 1, b - 1.6)
        c.shape('shirt', P([(280, 200), (290, 202), (289, 223), (279, 222)]), b + 1.0)            # 걷어 올린 소매
        c.shape('skin', P([(290, 204), (306, 205), (308, 219), (289, 220)]), -.4)
    c.line('rim', [(252, 142), (240, 152), (231, 180), (221, 208)]); c.line('rim2', [(386, 142), (398, 152), (407, 180), (417, 208)])
    # 깍지 낀 손: 위로 솟은 손가락 마디, 엇갈린 손가락, 맞댄 엄지
    hands = [(299, 208), (304, 203), (309, 201), (312, 197), (317, 200), (321, 196), (326, 200), (330, 198), (334, 204), (340, 209), (340, 217), (332, 222), (308, 222), (299, 216)]
    k = lambda pts: [(319 + (x - 319) * 1.18, 211 + (y - 211) * 1.18) for x, y in pts]
    c.shape('skin', k(hands), 0)
    for x, y in ((308, 202), (316, 200), (324, 200)):
        c.line('ink', k([(x + 1, y), (x + 4, y + 6), (x + 6, y + 13)])); c.line('skin', k([(x + 3, y + 1), (x + 7, y + 11)]), 2, 1.0)
    c.line('ink', k([(300, 213), (308, 211), (316, 214)])); c.line('ink', k([(339, 213), (331, 211), (323, 214)]))
    c.line('ink', k([(319, 214), (319, 221)]))
    c.rect('metal', 348, 208, 351, 220, 1.4)                                                     # 손목시계

def scene_a():
    c = Canvas()
    c.rect('wall', 0, 0, 639, 210)
    for y in (150, 151): c.rect('wall', 0, y, 639, y, -1 if y == 150 else .5)
    c.rect('wall2', 0, 152, 639, 210)
    for x in range(20, 640, 40): c.rect('wall2', x, 153, x, 210, -.8)
    window(c, 182, 10, 456, 132, 3, seed=4, blind=20)
    corkboard(c, 40, 26, 156, 118)
    # 왼쪽: 서류함 위의 상자
    c.shape('metal', [(20, 132), (128, 132), (128, 200), (20, 200)], -.7)
    for x in (22, 76):
        for y in (136, 164):
            c.shape('metal', [(x, y), (x + 50, y), (x + 50, y + 26), (x, y + 26)], -.5); c.rect('paper', x + 18, y + 6, x + 32, y + 11, -1); c.rect('ink', x + 19, y + 17, x + 31, y + 18)
    for x, y, w, h in ((28, 112, 40, 20), (72, 118, 46, 14), (80, 106, 34, 12)):
        c.shape('folder', [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], -1.1); c.rect('paper', x + 8, y + 4, x + 20, y + 8, -1.4)
    # 오른쪽: 옷걸이에 걸린 낡은 재킷
    c.line('frame', [(540, 34), (540, 200)], 5, .5); c.line('frame', [(522, 40), (540, 50), (558, 40)], 3, 1)
    c.line('rim', [(538, 33), (538, 200)]); c.line('rim', [(522, 39), (538, 48)]); c.line('rim', [(543, 48), (558, 39)]); c.oval('metal', 540, 32, 3, 3, 1.5)
    for x in (524, 556): c.line('frame', [(540, 190), (x, 201)], 3, 1); c.line('rim', [(538, 189), (x, 199)])
    coat = [(534, 50), (548, 50), (564, 60), (572, 92), (578, 160), (566, 164), (560, 112), (560, 178), (520, 176), (522, 110), (514, 160), (503, 156), (510, 88), (518, 60)]
    c.shape('jacket', coat, 1.0); c.line('rim', [(564, 60), (572, 92), (578, 160)]); c.line('jacket', [(541, 62), (538, 176)], 1, -1.4); c.shape('jacket', [(530, 52), (541, 76), (552, 52), (548, 70), (541, 88), (533, 70)], 1.2)
    for p in ([(522, 130), (534, 128)], [(546, 128), (558, 130)]): c.line('jacket', p, 1, 1.4)
    senior_front(c)
    # 책상: 눈높이 지평선 y=96, 소실점 (318, 96)
    far, near = 196, 372; vx, vy = 318, 96
    spread = lambda x: vx + (x - vx) * (near - vy) / (far - vy)
    top = [(92, far), (548, far), (spread(548), near), (spread(92), near)]
    c.shape('wood', top, -.3)
    r = random.Random(2)
    for x in range(104, 548, 24):
        x += r.randint(-7, 7)
        for t0, t1 in ((0, .35), (.45, 1)):
            f = lambda t: (x + (spread(x) - x) * t, far + (near - far) * t)
            c.line('wood', [f(t0), f(t1)], 1, r.choice((-1.0, -.8, .4)))
    c.line('wood', [(92, far), (548, far)], 2, 1.2); c.line('ink', [(92, far - 1), (548, far - 1)])
    # 책상 유리판 가장자리, 컵 자국
    for cx_, cy_ in ((232, 250), (452, 262)):
        c.dm.ellipse((cx_ - 13, cy_ - 6, cx_ + 13, cy_ + 6), outline=ID['woodd'])
    arms_front(c)
    # 서류 더미
    stack(c, 112, 224, 66, 11, 1, sk=9, d=14)
    stack(c, 182, 213, 40, 4, 8, sk=5, d=10)
    stack(c, 100, 280, 74, 4, 3, sk=14, d=22)
    stack(c, 508, 242, 52, 6, 6, sk=-7, d=15)
    # 펼친 사건 파일
    c.poly('ink', [(246, 239), (392, 236), (412, 284), (232, 287)], -.6)
    c.shape('folder', [(244, 234), (390, 231), (408, 279), (230, 282)], -.3)
    c.shape('paper', [(250, 237), (314, 236), (312, 276), (240, 278)], 0); c.shape('paper', [(320, 236), (384, 235), (398, 274), (320, 276)], -.3)
    for y in range(244, 273, 6):
        c.line('paper', [(256 - (y - 237) // 5, y), (304 - (y % 4) * 3, y - 1)], 1, -2); c.line('paper', [(326, y - 1), (372 - (y % 5) * 4, y - 2)], 1, -2)
    c.line('ink', [(352, 257), (392, 269)], 3); c.line('metal', [(352, 256), (391, 268)], 1, 1)
    mug(c, 436, 232); steam(c, 433, 207)
    lamp(c, (482, 220), (516, 140), (466, 96), aim=-1)
    light = np.full((H, W), 1.35)
    light += glow(318, 60, 300, 190, .45)                     # 창의 푸른 빛
    light += cone(446, 114, 205, 500, 232, 1.5)
    light += glow(392, 224, 230, 100, 2.3) + glow(440, 134, 120, 112, 1.3)
    light -= np.clip((np.abs(XX - 320) - 210) / 110, 0, 1) * 1.0 + np.clip((YY - 270) / 90, 0, 1) * .8
    m = np.array(c.m)
    # 얼굴은 그늘: 갓이 가려 눈 위로는 빛이 덜 든다
    face = np.isin(m, [ID['skin'], ID['hair']]) & (YY < 108) & (np.abs(XX - 318) < 45)
    light[face] = np.minimum(light[face] + np.clip((YY[face] - 80) / 16, 0, 1) * .8, 3.1 - np.clip((90 - YY[face]) / 30, 0, 1) * .8 + (XX[face] > 326) * .6)
    return c.render(light)

# ------------------------------------------------------------------ B안: 창가의 선배, 빈 책상들
VX, VY = 236, 92                       # 소실점 (앉은 눈높이)
def proj(X, Y, Z):
    """X 옆, Y 바닥에서의 높이, Z 거리 → 화면. 눈높이 120, 초점 300"""
    return (VX + X * 300 / Z, VY + (120 - Y) * 300 / Z)

def desk3(c, X0, X1, Z0, Z1, h=76, b=0.0, monitor=True, papers=0, seed=0):
    r = random.Random(seed); P = proj
    top = [P(X0, h, Z0), P(X1, h, Z0), P(X1, h, Z1), P(X0, h, Z1)]
    # 바닥 그림자
    c.poly('floor', [P(X0 - 8, 0, Z0 - 8), P(X1 + 8, 0, Z0 - 8), P(X1 + 8, 0, Z1), P(X0 - 8, 0, Z1)], -1)
    for X, Z in ((X0 + 3, Z1 - 4), (X1 - 3, Z1 - 4)): c.line('frame', [P(X, h, Z), P(X, 0, Z)], max(2, int(900 / Z)), .4)
    side = X1 if (X0 + X1) < 0 else X0
    c.shape('woodd', [P(side, h, Z0), P(side, h, Z1), P(side, 0, Z1), P(side, 0, Z0)], b - .5)
    c.shape('wood', [P(X0, h - 4, Z0), P(X1, h - 4, Z0), P(X1, h - 22, Z0), P(X0, h - 22, Z0)], b - .9)
    dx = X0 + (X1 - X0) * .62
    c.shape('woodd', [P(dx, h - 4, Z0), P(X1, h - 4, Z0), P(X1, 0, Z0), P(dx, 0, Z0)], b)
    for y in (h - 26, h - 48): 
        c.line('ink', [P(dx, y, Z0), P(X1, y, Z0)]); c.line('metal', [P(dx + (X1 - dx) * .35, y + 11, Z0), P(dx + (X1 - dx) * .65, y + 11, Z0)], 2, .5)
    c.shape('woodd', [P(X0, h - 22, Z0), P(X0 + 7, h - 22, Z0), P(X0 + 7, 0, Z0), P(X0, 0, Z0)], b)
    c.shape('wood', top, b)
    c.shape('wood', [top[0], top[1], (top[1][0], top[1][1] + max(2, 1200 / Z0)), (top[0][0], top[0][1] + max(2, 1200 / Z0))], b + .5)
    if monitor:
        mx = X0 + (X1 - X0) * r.uniform(.28, .42); z = Z0 + (Z1 - Z0) * .65
        c.line('frame', [P(mx, h, z), P(mx, h + 12, z)], max(2, int(1200 / z)), .5)
        c.poly('ink', [P(mx - 14, h, z), P(mx + 14, h, z), P(mx + 10, h, z - 8), P(mx - 10, h, z - 8)])
        c.shape('frame', [P(mx - 30, h + 48, z), P(mx + 30, h + 48, z), P(mx + 30, h + 11, z), P(mx - 30, h + 11, z)], .9)
        c.poly('glass', [P(mx - 26, h + 44, z), P(mx + 26, h + 44, z), P(mx + 26, h + 16, z), P(mx - 26, h + 16, z)], -1.6)
        c.line('rim', [P(mx - 22, h + 34, z), P(mx - 15, h + 41, z)]); c.line('rim', [P(mx - 22, h + 26, z), P(mx - 9, h + 39, z)])
    for i in range(papers):
        px = r.uniform(X0 + 12, X1 - 22); pz = r.uniform(Z0 + 8, Z1 - 12); ph = r.randint(2, 7) * 3
        c.shape('paper', [P(px, h + ph, pz), P(px + 18, h + ph, pz), P(px + 18, h, pz), P(px, h, pz)], b - 1)
        for y in range(3, ph, 3): c.line('ink', [P(px, h + y, pz), P(px + 18, h + y, pz)])
        c.shape('folder' if i % 2 else 'paper', [P(px, h + ph, pz), P(px + 18, h + ph, pz), P(px + 19, h + ph, pz + 14), P(px + 1, h + ph, pz + 14)], b - .2)

def chair3(c, X, Z, turn=0):
    P = proj; t = 1 if turn >= 0 else -1
    c.line('ink', [P(X, 14, Z), P(X, 46, Z)], max(3, int(1500 / Z)))
    for dx, dz in ((-20, 0), (20, 0), (-12, -14), (14, 12)):
        c.line('frame', [P(X, 14, Z), P(X + dx, 3, Z + dz)], max(2, int(700 / Z)), .8); x, y = P(X + dx, 3, Z + dz); c.oval('ink', x, y + 1, 450 / Z, 400 / Z)
    c.shape('leather', [P(X - 22, 52, Z - 14), P(X + 22, 52, Z - 14), P(X + 22, 44, Z - 14), P(X - 22, 44, Z - 14)], .4)
    c.line('frame', [P(X + turn, 52, Z - 14), P(X + turn, 66, Z - 16)], max(2, int(900 / Z)), .6)
    w = 21
    pts = [P(X + turn - w, 104, Z - 18), P(X + turn - w + 6, 110, Z - 18), P(X + turn + w - 6, 110 + turn / 3, Z - 18), P(X + turn + w, 104 + turn / 3, Z - 18), P(X + turn + w - 3, 64, Z - 18), P(X + turn - w + 3, 64, Z - 18)]
    c.shape('leather', pts, .5); c.line('leather', [pts[1], pts[2]], 2, 1.6)

def senior_side(c):
    """창가에 서서 왼쪽을 보는 옆모습. 화면 좌표로 바로 그린다"""
    ox, oy = 430, 36
    def S(pts): return [(ox + x, oy + y) for x, y in pts]
    # 발 밑 그림자
    c.oval('floor', ox + 27, oy + 215, 32, 4, -1.3)
    # 뒷다리, 앞다리, 구두
    c.shape('jacket', S([(24, 116), (48, 116), (50, 160), (52, 207), (38, 208), (32, 162), (24, 140)]), -.6)
    c.shape('jacket', S([(14, 114), (38, 118), (33, 160), (31, 209), (16, 209), (14, 160), (11, 134)]), .2)
    c.line('jacket', S([(22, 130), (21, 200)]), 1, 1.0)
    c.shape('leather', S([(16, 208), (31, 208), (31, 216), (2, 216), (3, 212)]), .6)
    c.shape('leather', S([(38, 207), (52, 206), (54, 214), (30, 215), (31, 211)]), 0)
    # 몸통: 배가 조금 나오고 등이 굽었다
    torso = S([(18, 36), (32, 33), (43, 37), (52, 50), (56, 70), (53, 94), (48, 117), (13, 116), (7, 100), (8, 84), (12, 66), (12, 48)])
    c.shape('shirt', torso, -.2)
    c.poly('shirt', S([(36, 40), (43, 38), (51, 50), (55, 70), (52, 94), (47, 115), (34, 115), (38, 80)]), -1.0)
    c.shape('jacket', S([(9, 112), (49, 112), (48, 120), (10, 119)]), .8)                                  # 허리띠
    c.rect('metal', ox + 13, oy + 113, ox + 17, oy + 118, 1.5)
    for p in ([(14, 100), (26, 108)], [(12, 82), (22, 90)], [(44, 98), (36, 110)]): c.line('shirt', S(p), 1, -1.5)
    # 느슨한 넥타이: 깃에서 떨어져 앞으로 늘어진다
    c.shape('tie', S([(13, 46), (19, 48), (17, 56), (11, 54)]), .6)
    c.shape('tie', S([(11, 54), (17, 56), (10, 94), (5, 101), (4, 90)]), .4)
    # 목
    c.shape('skin', S([(21, 24), (36, 22), (37, 38), (23, 42), (19, 34)]), -.6)
    # 옆얼굴: 이마, 눈두덩, 코, 입, 턱
    head = S([(23, -2), (32, -6), (42, -3), (47, 5), (47, 16), (42, 24), (33, 27), (27, 31), (18, 33), (14, 30), (16, 26), (14, 24), (16, 22), (14, 20), (8, 18), (10, 15), (14, 9), (13, 6), (17, 1)])
    c.shape('skin', head, .1)
    c.poly('skin', S([(14, 6), (29, 8), (27, 12), (22, 16), (15, 14)]), -.7); c.poly('skin', S([(14, 7), (25, 8), (21, 12), (15, 12)]), -1.5)                                         # 그늘진 눈가
    c.line('ink', S([(14, 7), (23, 6)]), 2); c.line('ink', S([(17, 11), (20, 11)]))
    c.line('ink', S([(15, 24), (21, 23)]))
    r = random.Random(4)
    for _ in range(60):
        x, y = ox + r.randint(14, 34), oy + r.randint(22, 33)
        if c.m.getpixel((x, y)) == ID['skin']: c.dot('hair', x, y, 1)
    c.oval('skin', ox + 35, oy + 13, 4, 6, -.6); c.line('ink', S([(34, 10), (37, 12), (35, 16)]))           # 귀
    c.shape('hair', S([(21, -1), (26, -7), (37, -9), (46, -4), (51, 6), (50, 17), (44, 26), (41, 22), (42, 12), (38, 6), (31, 7), (30, 14), (28, 4), (29, -1)]), .3)
    for p in ([(26, -4), (36, -6), (44, -2)], [(31, 0), (41, 1)]): c.line('hair', S(p), 1, 1.5)
    for x, y in ((31, 9), (32, 13), (30, 6), (44, 20), (46, 15)): c.line('grey', S([(x, y), (x + 2, y - 2)]), 1, -.4)
    # 깃
    c.shape('shirt', S([(17, 34), (23, 40), (29, 36), (24, 50), (14, 44)]), .7)
    c.shape('shirt', S([(36, 30), (40, 38), (30, 43), (27, 37)]), .1)
    # 팔: 종이컵을 가슴께로
    c.shape('shirt', S([(27, 45), (40, 48), (44, 70), (40, 87), (30, 90), (27, 70), (25, 56)]), .3)
    c.shape('shirt', S([(38, 80), (33, 92), (6, 78), (10, 68)]), .5)
    c.shape('shirt', S([(10, 67), (16, 69), (12, 82), (6, 79)]), 1.2)
    c.line('shirt', S([(30, 56), (38, 80)]), 1, -1.4)
    c.shape('paper', S([(-7, 53), (7, 53), (5, 74), (-5, 74)]), .2)
    c.shape('folder', S([(-6, 59), (6, 59), (5, 66), (-5, 66)]), .5)
    c.shape('paper', S([(-8, 49), (8, 49), (8, 53), (-8, 53)]), .7)                 # 뚜껑
    c.shape('skin', S([(-3, 66), (4, 64), (11, 68), (9, 77), (1, 78), (-5, 73)]), .3)
    for y in (70, 74): c.line('ink', S([(-4, y), (3, y - 1)]))
    steam(c, ox - 1, oy + 45)
    # 창에서 받는 푸른 테두리
    c.line('rim2', S([(26, -8), (37, -10), (47, -5), (52, 6), (51, 17), (45, 27)]))
    c.line('rim2', S([(38, 29), (43, 36), (53, 50), (57, 70), (54, 94), (50, 112)]))
    for y in range(124, 200, 14): c.line('rim', S([(49 + (y - 116) // 30, y), (49 + (y - 108) // 30, y + 6)]))

def scene_b():
    c = Canvas(); P = proj
    ZB = 560; XL, XR = -360, 640; CEIL = 176
    c.rect('wall', 0, 0, 639, 359)
    fy = P(0, 0, ZB)[1]
    c.rect('floor', 0, fy, 639, 359)
    for X in range(-600, 801, 60): c.line('floor', [P(X, 0, ZB), P(X, 0, 190)], 1, -.9)
    for Z in (500, 430, 365, 305, 250, 205): c.rect('floor', 0, P(0, 0, Z)[1], 639, P(0, 0, Z)[1], -.9)
    # 천장과 꺼진 형광등
    cy = P(0, CEIL, ZB)[1]
    c.poly('wall2', [(0, 0), (639, 0), (639, cy), (0, cy)], -.8); c.line('ink', [(0, cy), (639, cy)], 2)
    # 왼쪽 벽: 문, 게시판
    lx = P(XL, 0, ZB)[0]
    def L(Y, Z): return P(XL, Y, Z)
    c.shape('wall2', [(lx, P(0, CEIL, ZB)[1]), (lx, fy), L(0, 200), L(CEIL + 40, 200)], -.2)
    c.shape('frame', [L(150, 500), L(150, 420), L(0, 420), L(0, 500)], .5)
    c.shape('wood', [L(143, 492), L(143, 428), L(0, 428), L(0, 492)], -.9)
    c.shape('glass', [L(130, 476), L(130, 444), L(96, 444), L(96, 476)], -.3); c.line('metal', [L(68, 438), L(62, 438)], 3, 1)
    corkboard(c, int(lx) + 14, 56, int(lx) + 74, 122, seed=12)
    # 창: 뒷벽 대부분
    window(c, 214, 22, 560, 150, 4, seed=8, blind=14)
    # 창 아래 방열판과 서류함
    for x in range(232, 556, 7): c.rect('metal', x, 168, x + 3, fy - 3, -1.3)
    c.shape('metal', [(150, 114), (196, 114), (196, fy), (150, fy)], -.8)
    for y in (119, 141, 163): c.shape('metal', [(154, y), (192, y), (192, y + 18), (154, y + 18)], -.4); c.rect('ink', 167, y + 7, 179, y + 8)
    stack(c, 154, 113, 30, 4, 21, d=6, sk=3)
    c.shape('metal', [(584, 86), (632, 86), (632, fy + 4), (584, fy + 4)], -.8)
    for y in (92, 122, 152): c.shape('metal', [(588, y), (628, y), (628, y + 26), (588, y + 26)], -.5); c.rect('paper', 600, y + 6, 616, y + 10, -1.3)
    stack(c, 588, 85, 34, 6, 22, d=6, sk=3)
    # 뒷줄 빈 책상
    desk3(c, -292, -140, 430, 500, papers=2, seed=3); chair3(c, -214, 424, -6)
    desk3(c, -88, 64, 430, 500, papers=1, seed=7); chair3(c, -2, 420, 8)
    senior_side(c)
    # 불 켜진 책상 (선배 것)
    desk3(c, -44, 116, 300, 370, papers=0, monitor=False, seed=1)
    stack(c, 189, 140, 34, 8, 31, d=8, sk=5, lift=-.6); stack(c, 232, 137, 26, 3, 32, d=6, sk=3, lift=-.6)
    stack(c, 325, 138, 30, 5, 33, d=7, sk=-3, lift=-.9)
    c.shape('paper', [(268, 135), (300, 134), (304, 141), (266, 142)], .2); c.shape('paper', [(296, 138), (318, 137), (322, 142), (298, 143)], 0)
    cup(c, 252, 143, 11)
    lamp(c, (356, 138), (374, 100), (344, 76), aim=-1, s=.72)
    # 앞줄
    desk3(c, -194, -62, 252, 322, papers=3, seed=11)
    desk3(c, 262, 376, 262, 332, papers=2, seed=15)
    light = np.full((H, W), 1.6)
    light += glow(462, 120, 90, 170, .5)
    light += glow(400, 110, 320, 170, .55)
    light += glow(400, 205, 230, 70, .5)                        # 창빛이 바닥에
    light += cone(330, 90, 216, 392, 150, 1.6)
    light += glow(306, 138, 150, 72, 2.4) + glow(322, 100, 120, 100, 1.2) + glow(318, 200, 140, 60, .8)
    light += glow(410, 90, 80, 120, 1.3)                        # 선배 얼굴과 앞가슴에 닿는 스탠드
    light -= np.clip((np.abs(XX - 330) - 220) / 120, 0, 1) * .8 + np.clip((YY - 280) / 90, 0, 1) * .7
    return c.render(light)

# ------------------------------------------------------------------ 대화창 미리보기: 게임의 kit.css · ui.css 를 그대로 걸고 크롬으로 찍는다 (1280×720)
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
ARROW = ['#########', '.#######.', '..#####..', '...###...', '....#....']      # js/ui/kit.js 의 next

def preview(name):
    css = HERE.parents[1] / 'game/frontend/css'
    nxt = Image.new('RGBA', (9, 5))
    for y, row in enumerate(ARROW):
        for x, ch in enumerate(row):
            if ch == '#': nxt.putpixel((x, y), (163, 184, 234, 255))
    buf = io.BytesIO(); nxt.save(buf, 'PNG'); art = base64.b64encode(buf.getvalue()).decode()
    html = f'''<!DOCTYPE html><meta charset="utf-8">
<link rel="stylesheet" href="{(css / 'kit.css').as_uri()}"><link rel="stylesheet" href="{(css / 'ui.css').as_uri()}">
<style>#stage {{ width: 1280px }} body {{ display: block }} #bg {{ position: absolute; inset: 0; width: 100%; height: 100%; image-rendering: pixelated }}
.ico.next {{ --art: url(data:image/png;base64,{art}); --iw: 9; --ih: 5 }} #dialog .next {{ animation: none }}</style>
<div id="stage"><img id="bg" src="{(HERE / f'경찰서_{name}.png').as_uri()}"><div id="dialog"><div class="box slab">
<div class="name">선배</div><div class="text">왔냐. 그래서, 오늘은 누굴 부를까.</div><i class="next ico"></i></div></div></div>'''
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / 'p.html'; page.write_text(html, encoding='utf-8')
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1', '--allow-file-access-from-files',
                        f'--user-data-dir={tmp}/profile', '--window-size=1280,720', '--virtual-time-budget=3000', f'--screenshot={HERE / f"미리보기_{name}.png"}', page.as_uri()],
                       check=True, capture_output=True, timeout=60)

if __name__ == '__main__':
    for n, fn in (('A', scene_a), ('B', scene_b)):
        img = fn()
        assert img.size == (W, H) and img.mode == 'RGB'
        img.save(HERE / f'경찰서_{n}.png'); preview(n)
        print(n, len(img.getcolors(10000)), '색')
