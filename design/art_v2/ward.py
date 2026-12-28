"""「기억을 잃은 목격자」의 병실(ward)과 복도(hall). 320×180. places.py 와 같은 방식.
python ward.py [저장 폴더] -> ward_bg/fg.png, hall_bg/fg.png
가구를 옮기면 js/witness/places.js (막힌 곳·조사할 곳) 와 js/glow2d.js (빛나는 테두리) 도 같이 옮긴다.
"""
import random
import sys
from pathlib import Path

import numpy as np

import places as P
from places import H, W, Canvas, blob, box, hx, keep, light

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / 'game/frontend/assets'
WALL = ('#a9cfc6', '#c4e4db', '#86b3aa')
STEEL = ('#9fb0b8', '#cfdde2', '#6d7f8a')
SHEET = ('#e6eef0', '#fbffff', '#b9c9d2')


def floor(c, fy, a, b, line):
    for y in range(fy, H):
        for x in range(W):
            t = (x // 16 + (y - fy) // 12) % 2
            col = a if t else b
            if (y - fy) % 12 == 0 or x % 16 == 0:
                col = line
            c.a[y, x] = hx(col)


def wall(c, fy):
    for y in range(fy):
        for x in range(W):
            c.a[y, x] = hx('#b4d8cf' if y < 34 else '#7fb0a7')
    c.fill(c.rect(0, 33, W, 34), '#5e8f88'); c.fill(c.rect(0, 35, W, 35), '#9ccabf')      # 손잡이 띠
    c.fill(c.rect(0, fy - 4, W, fy - 1), '#3f6a68'); c.fill(c.rect(0, fy - 4, W, fy - 4), '#6fa39b')
    c.fill(c.rect(0, fy, W, fy + 1), '#355a5c')


def bed(c, x, y, blanket, plump):
    """머리가 벽 쪽인 침대. x,y = 머리판 왼쪽 위. 40×66"""
    box(c, x, y, x + 39, y + 9, STEEL)                                                    # 머리판
    c.fill(c.rect(x + 4, y + 3, x + 35, y + 6), '#7d929c')
    box(c, x + 1, y + 10, x + 38, y + 57, SHEET)                                          # 매트리스
    box(c, x + 7, y + 11, x + 32, y + 21, ('#f6fbfc', '#ffffff', '#c3d2da'))              # 베개
    c.fill(c.ell(x + 14, y + 13, x + 26, y + 19), '#dbe6eb')
    base, lite, shade = blanket
    box(c, x + 1, y + 27, x + 38, y + 57, blanket)
    c.fill(c.rect(x + 1, y + 27, x + 38, y + 30), '#f1f7f8'); c.fill(c.rect(x + 1, y + 31, x + 38, y + 31), shade)
    if plump:                                                                             # 젖혀 둔 이불
        c.shaded(c.poly([(x + 14, y + 27), (x + 39, y + 27), (x + 39, y + 45)]), '#f1f7f8', '#ffffff', '#b9c9d2')
    for k in range(3):
        c.fill(c.poly([(x + 6 + k * 11, y + 36), (x + 8 + k * 11, y + 36), (x + 5 + k * 11, y + 54), (x + 4 + k * 11, y + 54)]), shade)
        c.fill(c.rect(x + 9 + k * 11, y + 38, x + 9 + k * 11, y + 50), lite)
    for yy in (0, 1):                                                                     # 옆 난간
        for sx in (x - 2, x + 40):
            c.fill(c.rect(sx, y + 24, sx + 1, y + 44), '#cfdde2' if yy == 0 else '#8ea1ab')
    box(c, x, y + 58, x + 39, y + 64, STEEL)                                              # 발판
    c.fill(c.rect(x + 14, y + 60, x + 25, y + 62), '#f6fbfc'); c.fill(c.rect(x + 16, y + 61, x + 22, y + 61), '#3f6a68')
    c.fill(c.rect(x + 1, y + 65, x + 3, y + 67), '#39454e'); c.fill(c.rect(x + 36, y + 65, x + 38, y + 67), '#39454e')


def ward():
    random.seed(11)
    bg, fg = Canvas(W, H), Canvas(W, H)
    FY = 58
    floor(bg, FY, '#8fb3b0', '#86aaa8', '#749896'); wall(bg, FY)
    # 창문: 비 오는 밤 도시
    x0, y0, x1, y1 = 118, 5, 196, 44
    box(bg, x0, y0, x1, y1, STEEL)
    for y in range(y0 + 3, y1 - 2):
        k = (y - y0) / (y1 - y0)
        for x in range(x0 + 3, x1 - 2):
            bg.a[y, x] = hx('#142444' if k < .35 else '#1b3154' if k < .65 else '#26426a')
    x = x0 + 3
    while x < x1 - 3:                                                                     # 먼 건물
        w, h = random.randint(5, 11), random.randint(7, 20)
        bg.fill(bg.rect(x, y1 - 3 - h, min(x + w, x1 - 3), y1 - 3), random.choice(['#0f1b36', '#122140']))
        for wy in range(y1 - h, y1 - 4, 3):
            for wx in range(x + 1, min(x + w, x1 - 3), 2):
                if random.random() < .28:
                    bg.px(wx, wy, random.choice(['#ffd98a', '#e7a95c', '#7fb8d8']))
        x += w + 1
    bg.fill(bg.rect(156, y0, 158, y1), STEEL[0]); bg.fill(bg.rect(156, y0, 156, y1), STEEL[1])
    for _ in range(26):                                                                   # 유리에 맺힌 빗방울
        rx, ry = random.randint(x0 + 4, x1 - 4), random.randint(y0 + 4, y1 - 8)
        bg.fill(bg.rect(rx, ry, rx, ry + random.randint(1, 4)), '#6f93bf')
    box(bg, x0 - 3, y1 + 1, x1 + 3, y1 + 4, ('#cfe3de', '#eefaf6', '#8fb0a9'))
    box(bg, 176, 37, 183, y1, ('#d9896a', '#eaa588', '#a65f47')); bg.shaded(bg.ell(172, 27, 187, 38), '#4f8a5a', '#74ad6b', '#2c5550')   # 화분
    # 침대 머리맡 판과 등
    for bx in (30, 226):
        box(bg, bx - 4, 14, bx + 44, 30, ('#d9e9e4', '#f2fbf8', '#a3beb7'))
        box(bg, bx + 8, 16, bx + 32, 19, ('#fff3cf', '#fffdf0', '#e2cb92'))
        for k in range(3):
            bg.fill(bg.rect(bx + 2 + k * 7, 23, bx + 5 + k * 7, 26), ['#d9534f', '#4a8fc8', '#e7c35a'][k])
        bg.fill(bg.rect(bx + 30, 23, bx + 38, 27), '#8fa9a3')
    # 세면대 거울
    box(bg, 86, 9, 106, 33, STEEL); bg.fill(bg.rect(88, 11, 104, 31), '#5d86a0')
    bg.fill(bg.poly([(90, 30), (100, 12), (103, 12), (93, 30)]), '#9cc4d6'); bg.fill(bg.rect(88, 11, 104, 11), '#d5ecf3')
    box(bg, 83, 42, 109, 49, ('#eef6f6', '#ffffff', '#b2c7cb')); bg.fill(bg.rect(88, 44, 104, 46), '#a9c3ca')
    bg.fill(bg.rect(95, 37, 97, 43), '#8ea1ab'); bg.fill(bg.rect(95, 37, 100, 38), '#cfdde2')
    bg.fill(bg.rect(93, 50, 99, FY - 1), '#9fb0b8')
    # 사물함
    box(bg, 203, 12, 219, FY + 2, ('#7fa6b8', '#a3c6d4', '#56798c'))
    bg.fill(bg.rect(205, 35, 217, 35), '#56798c')
    for yy in (16, 18, 20, 39, 41):
        bg.fill(bg.rect(207, yy, 215, yy), '#5f8497')
    bg.fill(bg.rect(215, 27, 216, 30), '#e8f3f6'); bg.fill(bg.rect(215, 47, 216, 50), '#e8f3f6')
    # 문 (오른쪽)
    box(bg, 284, 10, 312, FY - 1, ('#d7c3a0', '#ecdcbd', '#a58f6c'))
    bg.fill(bg.rect(292, 16, 304, 32), '#2c4a5c'); bg.fill(bg.rect(293, 17, 296, 31), '#5f93a5')
    bg.fill(bg.rect(287, 34, 288, 44), '#e8f3f6'); bg.fill(bg.rect(286, 3, 310, 8), '#2f6d6a')
    for k, w in enumerate((3, 2, 4, 3)):
        bg.fill(bg.rect(290 + k * 5, 5, 289 + k * 5 + w, 6), '#d9fff0')
    # 침대 둘
    bed(fg, 30, 38, ('#6fb3b0', '#93d0ca', '#4b8a8b'), True)
    bed(fg, 226, 38, ('#d9b0a4', '#eccabf', '#a97f78'), False)
    # 링거대
    fg.fill(fg.rect(18, 24, 19, 92), '#cfdde2'); fg.fill(fg.rect(19, 24, 19, 92), '#8ea1ab'); fg.fill(fg.rect(13, 23, 24, 24), '#cfdde2')
    box(fg, 11, 27, 17, 40, ('#bfe8ee', '#f0ffff', '#7fb6c4')); fg.fill(fg.rect(12, 33, 16, 39), '#8fd3df'); fg.fill(fg.rect(14, 41, 14, 58), '#dff7fa')
    fg.fill(fg.rect(12, 92, 25, 93), '#6d7f8a'); fg.px(12, 94, '#39454e'); fg.px(25, 94, '#39454e')
    # 심박 모니터
    box(fg, 74, 60, 92, 74, ('#3a4a58', '#5b6f80', '#26323d')); fg.fill(fg.rect(76, 62, 90, 71), '#0b1f22')
    for k, v in enumerate([67, 67, 67, 66, 64, 69, 62, 68, 67, 67, 67, 66, 67, 67]):
        fg.px(76 + k, v, '#66f2b0')
    fg.px(88, 63, '#ffd76e'); fg.px(90, 73, '#ff5a5a')
    box(fg, 76, 76, 90, 98, ('#c6d6d6', '#e9f4f3', '#8fa6a8')); fg.fill(fg.rect(78, 86, 88, 86), '#8fa6a8'); fg.fill(fg.rect(81, 81, 85, 81), '#6d7f8a')
    # 충전기 줄 (협탁 위에서 늘어진다)
    fg.fill(fg.rect(87, 77, 88, 78), '#f6fbfc')
    for yy, xx in zip(range(78, 95), (91, 92, 92, 93, 93, 93, 92, 92, 91, 91, 91, 92, 93, 94, 95, 95, 96)):
        fg.px(xx, yy, '#f6fbfc')
    # 할머니 협탁과 귤
    box(fg, 272, 74, 286, 98, ('#c6d6d6', '#e9f4f3', '#8fa6a8')); fg.fill(fg.rect(274, 86, 284, 86), '#8fa6a8')
    for ox, oy in ((274, 70), (279, 70), (276, 67)):
        fg.shaded(fg.ell(ox, oy, ox + 5, oy + 4), '#f0943a', '#ffbd66', '#b9632a')
    # 탁자와 의자 (면회)
    box(fg, 136, 112, 180, 121, ('#c9a77c', '#e4c79e', '#9a7a54')); box(fg, 136, 122, 180, 126, ('#9a7a54', '#b08f66', '#735a3d'))
    fg.fill(fg.rect(138, 127, 140, 134), '#5d6d76'); fg.fill(fg.rect(176, 127, 178, 134), '#5d6d76')
    # 바닥에 비친 창
    lamp = .9 * blob(50, 26, 20, .8, 1) + .9 * blob(246, 26, 20, .8, 1)
    win = .4 * blob(157, 78, 26, .7, .8)
    tube = .42 * blob(158, 120, 60, .8, 1)
    door = .5 * blob(298, 60, 18)
    mon = .55 * blob(83, 68, 9)
    L = [(lamp, (.85, .7, .42), (.05, .035, .01)), (win, (.3, .55, 1.0), (.01, .03, .08)), (tube, (.5, .72, .72), (.01, .03, .03)),
         (door, (.8, .7, .45), (.04, .03, .01)), (mon, (.2, .9, .6), (0, .05, .03))]
    rb, rf = bg.a.copy(), fg.a.copy(); amb = (.38, .5, .6)
    light(bg, amb, L, .55); light(fg, amb, L, .55)
    keep(bg, rb, bg.rect(x0 + 3, y0 + 3, 155, y1 - 3) | (bg.rect(159, y0 + 3, x1 - 3, y1 - 3) & ~bg.rect(170, 26, 189, 44)) | bg.rect(38, 16, 62, 19) | bg.rect(234, 16, 258, 19))
    keep(fg, rf, fg.rect(76, 62, 90, 71))
    return bg, fg


def hall():
    random.seed(23)
    bg, fg = Canvas(W, H), Canvas(W, H)
    FY = 58
    floor(bg, FY, '#93a9b4', '#8a9fab', '#768c99'); wall(bg, FY)
    bg.fill(bg.rect(0, 104, W, 107), '#5fa39a'); bg.fill(bg.rect(0, 104, W, 104), '#86c8bc')           # 바닥 안내선
    # 302호 문
    box(bg, 22, 10, 50, FY - 1, ('#d7c3a0', '#ecdcbd', '#a58f6c'))
    bg.fill(bg.rect(30, 16, 42, 32), '#3f6a72'); bg.fill(bg.rect(31, 17, 34, 31), '#79b2b4'); bg.fill(bg.rect(46, 34, 47, 44), '#e8f3f6')
    box(bg, 55, 16, 68, 23, ('#2f6d6a', '#4b918b', '#1f4c4b')); P.text(bg, '2', 63, 17, '#d9fff0')
    bg.fill(bg.rect(56, 17, 58, 17), '#d9fff0'); bg.fill(bg.rect(58, 17, 58, 21), '#d9fff0'); bg.fill(bg.rect(56, 19, 58, 19), '#d9fff0'); bg.fill(bg.rect(56, 21, 58, 21), '#d9fff0')
    for yy in (17, 21):
        bg.fill(bg.rect(60, yy, 61, yy), '#d9fff0')
    bg.fill(bg.rect(60, 17, 60, 21), '#d9fff0'); bg.fill(bg.rect(61, 17, 61, 21), '#d9fff0')
    # 게시판
    box(bg, 78, 9, 116, 32, ('#a8794f', '#c99b6c', '#78532f'))
    for x, y, w, h, col in ((81, 12, 10, 14, '#fbf7ee'), (94, 11, 9, 9, '#ffe9a8'), (94, 22, 9, 8, '#cfe8f3'), (106, 13, 8, 15, '#fbf7ee')):
        bg.fill(bg.rect(x, y, x + w, y + h), col)
        for k in range(y + 3, y + h - 1, 2):
            bg.fill(bg.rect(x + 1, k, x + w - 2, k), '#9aa7a8')
        bg.px(x + w // 2, y, '#d9534f')
    # 벽시계
    bg.shaded(bg.ell(124, 9, 140, 25), '#e8f3f6', '#ffffff', '#8ea1ab'); bg.fill(bg.ell(126, 11, 138, 23), '#fbffff')
    bg.fill(bg.rect(132, 13, 132, 17), '#26323d'); bg.fill(bg.rect(128, 17, 132, 17), '#26323d'); bg.px(132, 12, '#d9534f')
    # 간호사실 창구
    box(bg, 150, 6, 234, 40, ('#dfeeea', '#f5fffb', '#a3beb7'))
    bg.fill(bg.rect(153, 13, 231, 38), '#214550'); bg.fill(bg.rect(153, 13, 231, 14), '#143038')
    bg.fill(bg.rect(158, 8, 200, 10), '#2f6d6a')
    for k in range(6):
        box(bg, 158 + k * 12, 18, 166 + k * 12, 29, (['#c94a3b', '#e7c35a', '#4a8fc8'][k % 3], '#f5fffb', '#143038'), outline=False)
    bg.fill(bg.rect(153, 31, 231, 31), '#5f93a5')
    box(bg, 206, 27, 222, 38, ('#26323d', '#3a4a58', '#141c23')); bg.fill(bg.rect(208, 29, 220, 36), '#7fd8e8'); bg.fill(bg.rect(210, 31, 217, 31), '#26606e'); bg.fill(bg.rect(210, 33, 214, 33), '#26606e')
    box(bg, 146, 41, 238, 45, ('#cfe3de', '#eefaf6', '#8fb0a9')); box(bg, 148, 46, 236, FY + 4, ('#8fbab2', '#acd4cb', '#668f89'))
    box(bg, 162, 38, 176, 42, ('#fbf7ee', '#ffffff', '#cfc5ae')); bg.fill(bg.rect(164, 40, 172, 40), '#5d6d76')
    # 자판기
    box(bg, 246, 10, 268, FY + 4, ('#2f6fae', '#5796d2', '#1f4b7a')); bg.fill(bg.rect(249, 14, 262, 36), '#102638')
    for j in range(3):
        for i in range(3):
            box(bg, 250 + i * 4, 16 + j * 7, 252 + i * 4, 20 + j * 7, (['#ffd76e', '#f4a3a0', '#9be0c0', '#8fe0ff'][(i + j) % 4], '#ffffff', '#46616f'), outline=False)
    bg.fill(bg.rect(249, 44, 262, 50), '#0b1a27'); bg.fill(bg.rect(265, 20, 266, 28), '#cfe8f3'); bg.px(265, 32, '#66f2b0')
    # 복도 끝 창
    box(bg, 280, 8, 312, 44, STEEL)
    for y in range(11, 42):
        for x in range(283, 310):
            bg.a[y, x] = hx('#142444' if y < 24 else '#1b3154')
    for _ in range(16):
        rx, ry = random.randint(284, 308), random.randint(12, 36); bg.fill(bg.rect(rx, ry, rx, ry + random.randint(1, 4)), '#6f93bf')
    bg.fill(bg.rect(295, 8, 297, 44), STEEL[0])
    # 줄의자 (fg) + 보온병 가방
    for k in range(4):
        cx = 170 + k * 22
        box(fg, cx, 124, cx + 18, 134, ('#4b8a8b', '#6fb3b0', '#346667')); box(fg, cx, 135, cx + 18, 140, ('#6fb3b0', '#93d0ca', '#4b8a8b'))
        fg.fill(fg.rect(cx + 2, 141, cx + 3, 147), '#5d6d76'); fg.fill(fg.rect(cx + 15, 141, cx + 16, 147), '#5d6d76')
    fg.fill(fg.rect(170, 141, 254, 141), '#8ea1ab')
    box(fg, 218, 124, 229, 138, ('#c9a45c', '#e6c784', '#94743a')); fg.fill(fg.rect(221, 120, 226, 120), '#94743a'); fg.fill(fg.rect(220, 121, 220, 124), '#94743a'); fg.fill(fg.rect(227, 121, 227, 124), '#94743a')
    fg.fill(fg.rect(221, 129, 226, 133), '#f6efe0')
    # 젖은 바닥
    for ox, oy, rx, ry in ((104, 140, 26, 9), (134, 148, 18, 6), (152, 155, 12, 4)):
        m = bg.ell(ox - rx, oy - ry, ox + rx, oy + ry)
        bg.a[m] = (bg.a[m] * .74 + np.array(hx('#5f86a8')) * .26).astype(np.uint8)
    # 조명
    tubes = sum(.6 * blob(x, 96, 34, 1, .9) for x in (60, 160, 260))
    st = .6 * blob(192, 26, 24, .7, 1.2); vend = .7 * blob(256, 40, 14, 1, .7); win = .5 * blob(296, 66, 18)
    L = [(tubes, (.55, .7, .72), (.015, .03, .035)), (st, (.5, .8, .8), (.01, .05, .05)), (vend, (.35, .6, 1.1), (.01, .04, .09)), (win, (.3, .5, 1), (0, .02, .07))]
    rb = bg.a.copy(); amb = (.36, .46, .58)
    light(bg, amb, L, .55); light(fg, amb, L, .55)
    keep(bg, rb, bg.rect(249, 14, 262, 36) | bg.rect(208, 29, 220, 36) | bg.rect(283, 11, 294, 41) | bg.rect(298, 11, 309, 41) | bg.rect(265, 32, 265, 32))
    return bg, fg


def food():
    """탁자 위 보온병 (강 씨가 온 뒤로만)"""
    c = Canvas(W, H)
    box(c, 153, 102, 160, 115, ('#c9584a', '#e6806f', '#8f3a32')); box(c, 154, 98, 159, 101, ('#e8e2d6', '#ffffff', '#a9a294'))
    c.fill(c.rect(154, 107, 159, 109), '#f6efe0'); box(c, 164, 112, 172, 115, ('#f6efe0', '#ffffff', '#cfc5ae'))
    light(c, (.62, .74, .8), [], .3)
    return c


def prints():
    """마르면서 떠오른 발자국 두 줄 (4장에서만 얹는다)"""
    c = Canvas(W, H)
    for k in range(7):                                                                    # 굵은 줄 셋: 의자 앞까지
        x, y = 92 + k * 20, 150 + (k % 2) * 6 - k // 3
        c.a[c.ell(x, y, x + 9, y + 5)] = (38, 62, 92, 150)
        for j in (2, 4, 7):
            c.a[y + 1:y + 5, x + j] = (190, 214, 226, 190)
    for k in range(4):                                                                    # 물결무늬: 계단 쪽으로
        x, y = 70 - k * 16, 132 + (k % 2) * 6
        c.a[c.ell(x, y, x + 8, y + 5)] = (38, 62, 92, 120)
        for j in range(1, 8):
            c.a[y + 2 + j % 2, x + j] = (170, 196, 212, 150)
    return c


if __name__ == '__main__':
    for n, f in (('ward', ward), ('hall', hall)):
        b, g = f(); b.save(OUT / f'{n}_bg.png'); g.save(OUT / f'{n}_fg.png')
    prints().save(OUT / 'hall_prints.png'); food().save(OUT / 'ward_food.png')
