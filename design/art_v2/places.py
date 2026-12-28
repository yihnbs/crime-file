"""1층 로비(밤, 차가운 대리석)와 24시 한우국밥(따뜻한 형광등). 320x180.
python places.py -> out/lobby_bg.png, lobby_fg.png, gukbap_bg.png, gukbap_fg.png, preview_places.png

bg 는 바닥·벽, fg 는 앞에 서는 가구(책상, 계산대, 테이블 …). 게임에서 fg 를 가구마다 잘라
그 가구의 바닥 y 를 깊이로 써서, 인물이 가구 뒤에 서면 가려지고 앞에 서면 앞에 보인다.
가구 영역은 FURNITURE 에 적어 두고 게임(js/places.js)에도 같은 숫자를 쓴다.
"""
import os, sys, random
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'art_scripts'))
from px import Canvas, hx  # noqa: E402

W, H = 320, 180
OUT = os.path.join(os.path.dirname(__file__), 'out')
os.makedirs(OUT, exist_ok=True)
O = '#14111c'

FONT = {
    'B': ['110', '101', '110', '101', '110'], 'R': ['110', '101', '110', '101', '101'],
    'I': ['111', '010', '010', '010', '111'], 'D': ['110', '101', '101', '101', '110'],
    'G': ['011', '100', '101', '101', '011'], 'E': ['111', '100', '110', '100', '111'],
    'P': ['110', '101', '110', '100', '100'], 'A': ['010', '101', '111', '101', '101'],
    'Y': ['101', '101', '010', '010', '010'], 'X': ['101', '101', '010', '101', '101'],
    'T': ['111', '010', '010', '010', '010'], 'F': ['111', '100', '110', '100', '100'],
    '2': ['110', '001', '010', '100', '111'], '1': ['010', '110', '010', '010', '111'],
    '4': ['101', '101', '111', '001', '001'], ' ': ['000'] * 5,
}


def text(c, s, x, y, col):
    for ch in s:
        for j, row in enumerate(FONT[ch]):
            for i, b in enumerate(row):
                if b == '1':
                    c.px(x + i, y + j, col)
        x += 4


def box(c, x0, y0, x1, y1, ramp, outline=True, sw=1):
    base, light, shade = ramp
    c.shaded(c.rect(x0, y0, x1, y1), base, light, shade, shade_w=sw)
    if outline:
        for x in range(x0 - 1, x1 + 2):
            c.px(x, y0 - 1, O); c.px(x, y1 + 1, O)
        for y in range(y0, y1 + 1):
            c.px(x0 - 1, y, O); c.px(x1 + 1, y, O)


yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def blob(cx, cy, r, sx=1.0, sy=1.0):
    return np.exp(-(((xx - cx) * sx) ** 2 + ((yy - cy) * sy) ** 2) / (2 * r ** 2))


def light(c, amb, lights, vig=0.5):
    a = c.a[:, :, :3].astype(np.float32) / 255.0
    out = a * np.array(amb, np.float32)
    for L, tint, glow in lights:
        out += a * L[..., None] * np.array(tint, np.float32) + L[..., None] * np.array(glow, np.float32)
    v = 1 - vig * (((xx - W / 2) / (W / 2)) ** 2 * 0.6 + ((yy - H / 2) / (H / 2)) ** 2 * 0.9) / 1.5
    out *= v[..., None]
    c.a[:, :, :3] = np.clip(out * 255, 0, 255).astype(np.uint8)


def keep(c, raw, m):
    """조명 뒤에도 밝게 남아야 하는 픽셀 (화면, LED, 간판)"""
    c.a[m] = raw[m]


def plant(c, x, y):
    box(c, x - 6, y - 9, x + 6, y, ('#b0654a', '#cd8460', '#7d4235'))
    leaves = [(-7, -16, 5), (5, -17, 5), (0, -22, 6), (-4, -27, 4), (5, -26, 4), (0, -14, 5)]
    for dx, dy, r in leaves:
        c.shaded(c.ell(x + dx - r, y + dy - r, x + dx + r, y + dy + r), '#4f8a5a', '#74ad6b', '#2c5550')


def save(c, name):
    c.save(f'{OUT}/{name}.png')


# ======================================================================== 로비
def lobby():
    random.seed(3)
    bg, fg = Canvas(W, H), Canvas(W, H)
    FY = 58
    # 바닥: 큰 대리석 타일
    for y in range(FY, H):
        for x in range(W):
            tx, ty = x // 20, (y - FY) // 14
            base = hx('#7d8196') if (tx + ty) % 2 == 0 else hx('#727689')
            if (y - FY) % 14 == 0 or x % 20 == 0:
                base = hx('#5c6074')
            elif (x * 5 + y * 11) % 37 == 0:
                base = hx('#8e93a8')
            bg.a[y, x] = base
    # 바닥 반사 줄
    for y in range(FY + 4, H, 14):
        for x in range(W):
            if (x + y) % 9 == 0:
                bg.px(x, y, '#9aa0b6')
    # 벽: 대리석
    bg.fill(bg.rect(0, 0, W - 1, FY - 1), '#5a5d72')
    for _ in range(260):
        x, y = random.randint(0, W - 1), random.randint(0, FY - 8)
        for k in range(random.randint(2, 6)):
            bg.px(x + k, y + (k // 2), '#676a80')
    bg.fill(bg.rect(0, FY - 5, W - 1, FY - 1), '#3d3f52')
    bg.fill(bg.rect(0, FY - 5, W - 1, FY - 5), '#6f7288')
    bg.fill(bg.rect(0, FY, W - 1, FY + 1), '#3a3c4e')
    # 엘리베이터 두 대
    for ex in (14, 46):
        box(bg, ex, 16, ex + 26, FY - 6, ('#9aa0b4', '#c3c8d8', '#6d7286'))
        bg.fill(bg.rect(ex + 13, 16, ex + 13, FY - 6), '#565a6e')
        bg.fill(bg.rect(ex + 9, 8, ex + 17, 12), '#1a1a26')
        bg.fill(bg.rect(ex + 11, 9, ex + 15, 11), '#ff7a4a')
        bg.px(ex + 29, 34, '#ffd76e'); bg.px(ex + 29, 37, '#9aa0b4')
    # 우편함
    box(bg, 80, 22, 104, 44, ('#8f7a5c', '#b39a74', '#6a5840'))
    for j in range(3):
        for i in range(3):
            bg.fill(bg.rect(82 + i * 8, 24 + j * 7, 87 + i * 8, 28 + j * 7), '#5e4c36')
            bg.px(84 + i * 8, 26 + j * 7, '#d6c39a')
    bg.fill(bg.rect(98, 38, 101, 41), '#efe6d2')   # 12층 칸 봉투
    # 로고 벽
    box(bg, 112, 8, 208, 46, ('#2c2a36', '#3e3b4c', '#1d1b25'))
    text(bg, 'BRIDGEPAY', 142, 22, '#e7b64c')
    bg.fill(bg.rect(142, 30, 176, 30), '#a8742c')
    for x in range(118, 204, 12):
        bg.px(x, 12, '#ffe08a')                    # 천장 다운라이트 점
    # 비상구
    box(bg, 268, 22, 292, FY - 6, ('#6b7a73', '#8a9a92', '#4c5853'))
    bg.fill(bg.rect(270, 24, 290, FY - 6), '#58665f')
    bg.fill(bg.rect(286, 34, 288, 36), '#c9c9c9')
    bg.fill(bg.rect(271, 24, 272, FY - 6), '#1c2622')          # 살짝 열린 틈
    bg.fill(bg.rect(272, 12, 288, 18), '#1e8f4e')
    text(bg, 'EXIT', 273, 13, '#d9ffe8')
    # 자판기
    box(fg, 298, 20, 314, 62, ('#c8443f', '#e0625a', '#8e2a2a'))
    fg.fill(fg.rect(300, 23, 312, 38), '#1f2238')
    for j in range(3):
        for i in range(3):
            fg.px(302 + i * 4, 26 + j * 4, ['#ffd76e', '#8fe0ff', '#f4a3a0'][(i + j) % 3])
    fg.fill(fg.rect(301, 44, 311, 47), '#20141a')
    fg.px(311, 40, '#ff5a5a')
    # 화환 두 개 (이젤)
    for wx, cols in ((222, ('#f3f0ea', '#ffd76e', '#f4a3a0')), (246, ('#f3f0ea', '#f4a3a0', '#ffe08a'))):
        fg.fill(fg.rect(wx - 1, 60, wx, 80), '#6e4636')
        fg.fill(fg.rect(wx - 7, 79, wx - 6, 82), '#6e4636'); fg.fill(fg.rect(wx + 6, 79, wx + 7, 82), '#6e4636')
        ring = fg.ell(wx - 10, 44, wx + 10, 64) & ~fg.ell(wx - 5, 49, wx + 5, 59)
        fg.fill(ring, cols[0])
        for k in range(60):
            a = k / 60 * 6.283
            fg.px(int(wx + 8 * np.cos(a)), int(54 + 8 * np.sin(a)), cols[1 + k % 2])
        fg.fill(fg.rect(wx - 3, 62, wx - 2, 76), '#e05555'); fg.fill(fg.rect(wx + 2, 62, wx + 3, 76), '#e05555')
    # 경비 데스크 (fg) : 윗면 100~110, 앞면 111~121
    box(fg, 38, 98, 112, 108, ('#3b3f55', '#50556f', '#2a2d3e'))
    box(fg, 38, 109, 112, 120, ('#2a2d3e', '#33374b', '#1f2130'))
    fg.fill(fg.rect(40, 112, 110, 112), '#e7b64c')                          # 금색 띠
    for i, mx in enumerate((42, 58)):                                       # CCTV 모니터 두 대
        box(fg, mx, 86, mx + 13, 96, ('#262636', '#34344a', '#1a1a26'))
        fg.fill(fg.rect(mx + 1, 87, mx + 12, 95), '#2a6d9a')
        fg.fill(fg.rect(mx + 6, 87, mx + 7, 95), '#1d4f73'); fg.fill(fg.rect(mx + 1, 91, mx + 12, 91), '#1d4f73')
        fg.fill(fg.rect(mx + 5, 97, mx + 8, 98), '#262636')
    box(fg, 96, 101, 106, 105, ('#6e4a3a', '#875c47', '#4f3329'))          # 라디오
    fg.fill(fg.rect(98, 102, 101, 104), '#2a1d18'); fg.px(104, 102, '#ffd76e')
    fg.fill(fg.rect(84, 101, 90, 104), '#efe6d2')                           # 근무일지
    box(fg, 116, 108, 124, 120, ('#565a6e', '#7b8196', '#3e4152'))         # 휴지통
    fg.px(118, 107, '#c9d3e8'); fg.px(121, 106, '#d9d2b8'); fg.px(119, 106, '#c9d3e8')
    # 대기 소파 + 화분
    box(fg, 228, 128, 288, 134, ('#3d4b6e', '#52638f', '#2b3550'))
    box(fg, 228, 135, 288, 144, ('#33405e', '#46577f', '#232c44'))
    fg.fill(fg.rect(258, 135, 258, 144), '#232c44')
    plant(fg, 302, 150)
    # 정문 (회전문) : 아래쪽 가운데
    bg.fill(bg.rect(128, 164, 192, 179), '#1b2a44')
    for x in range(128, 193, 8):
        bg.fill(bg.rect(x, 164, x, 179), '#9fb3d1')
    bg.fill(bg.rect(128, 164, 192, 164), '#c3d2ea')
    bg.fill(bg.ell(146, 162, 174, 182) & bg.rect(0, 164, W, H), '#2b3d5e')
    bg.fill(bg.rect(159, 164, 160, 179), '#c3d2ea')
    for x in range(132, 190, 11):
        bg.px(x, 170, '#ffe08a')                                            # 바깥 가로등
    # 조명
    lamps = [(118 + i * 12, 14) for i in range(8)]
    down = sum(0.12 * blob(x, 26, 10, 1, 0.6) for x, _ in lamps)
    desk = 0.9 * blob(52, 100, 16, 1, 1.2)                                  # 모니터 불빛
    exitg = 0.55 * blob(280, 22, 14)
    vend = 0.7 * blob(306, 50, 14, 1, 0.8)
    street = 0.7 * blob(160, 182, 26, 0.7, 1.2)
    logo = 0.35 * blob(160, 26, 30, 0.6, 1.2)
    lights = [(down + logo, (0.9, 0.75, 0.45), (0.05, 0.035, 0.0)), (desk, (0.4, 0.8, 1.1), (0.02, 0.06, 0.1)),
              (exitg, (0.2, 0.9, 0.45), (0.0, 0.06, 0.02)), (vend, (1.0, 0.45, 0.4), (0.06, 0.01, 0.01)),
              (street, (0.55, 0.7, 1.1), (0.03, 0.05, 0.1))]
    raw_b, raw_f = bg.a.copy(), fg.a.copy()
    light(bg, (0.42, 0.46, 0.66), lights); light(fg, (0.42, 0.46, 0.66), lights)
    keep(bg, raw_b, bg.rect(273, 13, 288, 17) | bg.rect(142, 22, 176, 26))
    for ex in (14, 46):
        keep(bg, raw_b, bg.rect(ex + 11, 9, ex + 15, 11))
    keep(fg, raw_f, fg.rect(43, 87, 55, 95) | fg.rect(59, 87, 71, 95) | fg.rect(300, 23, 312, 38) | fg.rect(311, 40, 311, 40))
    save(bg, 'lobby_bg'); save(fg, 'lobby_fg')
    return bg, fg


# ======================================================================== 국밥집
def gukbap():
    random.seed(5)
    bg, fg = Canvas(W, H), Canvas(W, H)
    FY = 62
    # 바닥: 낡은 갈색 장판
    for y in range(FY, H):
        for x in range(W):
            base = hx('#8a6a4c') if ((y - FY) // 9) % 2 == 0 else hx('#81623f')
            if (y - FY) % 9 == 0:
                base = hx('#6b5034')
            elif (x * 13 + y * 7) % 23 == 0:
                base = hx('#977657')
            bg.a[y, x] = base
    for _ in range(40):                                                     # 얼룩
        x, y = random.randint(0, W - 3), random.randint(FY + 2, H - 3)
        bg.fill(bg.rect(x, y, x + random.randint(1, 3), y), '#735637')
    # 벽: 위는 미색 타일, 아래는 나무 판
    for y in range(0, FY):
        for x in range(W):
            c = hx('#e9dcc0') if y < 40 else hx('#a7744e')
            if y < 40 and (x % 10 == 0 or y % 10 == 0):
                c = hx('#d4c4a3')
            if y >= 40 and x % 6 == 0:
                c = hx('#8e6141')
            bg.a[y, x] = c
    bg.fill(bg.rect(0, 39, W - 1, 40), '#6e4636')
    bg.fill(bg.rect(0, FY - 2, W - 1, FY - 1), '#5a3a28')
    # 주방 창 + 육수 솥
    box(bg, 8, 10, 70, 46, ('#5a4a3e', '#6e5a4c', '#3e3229'))
    bg.fill(bg.rect(10, 12, 68, 44), '#2e2620')
    bg.fill(bg.rect(10, 12, 68, 13), '#c94a3b')                             # 천 가림막
    for x in range(10, 69, 6):
        bg.fill(bg.rect(x, 14, x + 3, 18), '#c94a3b')
    bg.shaded(bg.ell(22, 26, 56, 46) & bg.rect(0, 30, W, 46), '#9aa0b4', '#c3c8d8', '#6d7286')
    bg.fill(bg.ell(24, 26, 54, 34), '#5a3a22')
    bg.fill(bg.ell(28, 27, 50, 32), '#c8a16a')
    box(bg, 4, 46, 74, 52, ('#b9b2a4', '#d8d2c4', '#8f897c'))               # 내놓는 선반
    # 화장실 문
    box(bg, 78, 18, 96, FY - 3, ('#7d8c94', '#9aaab2', '#5d6a71'))
    bg.fill(bg.rect(83, 24, 91, 30), '#e9e2d0'); bg.px(87, 27, '#3a6ea8'); bg.px(86, 27, '#c94a3b')
    bg.px(93, 40, '#e7b64c')
    # 메뉴판
    for i, mx in enumerate(range(102, 170, 17)):
        box(bg, mx, 8, mx + 14, 30, ('#f6efe0', '#ffffff', '#cfc5ae'))
        bg.fill(bg.rect(mx + 3, 11, mx + 11, 12), '#2a1d18')
        bg.fill(bg.rect(mx + 3, 15, mx + 9, 15), '#2a1d18')
        bg.fill(bg.rect(mx + 3, 22, mx + 11, 23), '#c94a3b')
        bg.fill(bg.rect(mx + 3, 26, mx + 8, 26), '#6b5034')
    # TV
    box(bg, 176, 8, 208, 28, ('#262636', '#34344a', '#1a1a26'))
    bg.fill(bg.rect(178, 10, 206, 26), '#3f6fa8')
    bg.fill(bg.rect(178, 21, 206, 24), '#c94a3b'); bg.fill(bg.rect(180, 22, 200, 23), '#f6efe0')
    bg.fill(bg.ell(186, 12, 196, 22) & bg.rect(0, 12, W, 21), '#2a2d3e')     # 인터뷰하는 사람
    bg.fill(bg.ell(188, 12, 194, 17), '#f0c9a8')
    bg.fill(bg.rect(190, 28, 194, 34), '#262636')
    # 달력
    box(bg, 214, 16, 228, 36, ('#fbf7ee', '#ffffff', '#d8d0bd'))
    bg.fill(bg.rect(214, 16, 228, 19), '#c94a3b')
    for j in range(4):
        for i in range(5):
            bg.px(216 + i * 3, 22 + j * 3, '#8a7f6a')
    for k in range(12):
        a = k / 12 * 6.283
        bg.px(int(222 + 2.2 * np.cos(a)), int(31 + 2.2 * np.sin(a)), '#e0302a')
    # 2층 계단 (오른쪽 위)
    for k in range(8):
        y0 = FY - 4 - k * 6
        box(bg, 282 + k * 2, y0 - 4, 316, y0, ('#8a5c3a', '#a7744e', '#6b4429'), outline=False)
        bg.fill(bg.rect(282 + k * 2, y0, 316, y0), '#5a3a28')
    bg.fill(bg.rect(278, 4, 280, FY - 2), '#6e4636')
    box(bg, 262, 6, 276, 14, ('#2a1d18', '#3e2c24', '#1c130f'))
    text(bg, '2F', 266, 8, '#ffe08a')
    # 계산대 (fg) : 윗면 72~79, 앞면 80~89
    box(fg, 230, 72, 276, 79, ('#b9865f', '#d6a27a', '#8a5c3a'))
    box(fg, 230, 80, 276, 89, ('#8a5c3a', '#9e6b47', '#6b4429'))
    box(fg, 236, 64, 248, 72, ('#262636', '#34344a', '#1a1a26'))            # 포스기
    fg.fill(fg.rect(237, 65, 247, 70), '#5cc28a')
    box(fg, 254, 70, 264, 75, ('#f6efe0', '#ffffff', '#cfc5ae'))            # 쿠폰함
    fg.px(256, 72, '#c94a3b'); fg.px(259, 72, '#c94a3b'); fg.px(262, 72, '#c94a3b')
    box(fg, 268, 68, 273, 76, ('#c94a3b', '#e0625a', '#8e2a2a'))            # 이쑤시개·박하사탕
    # 테이블 5개 + 의자
    TABLES = [(28, 100), (108, 100), (188, 100), (28, 140), (188, 140)]
    for i, (tx, ty) in enumerate(TABLES):
        for sx in (tx + 6, tx + 26):
            for sy in (ty - 7, ty + 16):
                fg.shaded(fg.ell(sx - 4, sy - 2, sx + 4, sy + 3), '#c94a3b', '#e0625a', '#8e2a2a')
                fg.fill(fg.rect(sx - 1, sy + 3, sx + 1, sy + 5), '#565a6e')
        box(fg, tx, ty, tx + 34, ty + 9, ('#c8a16a', '#e0bd88', '#9a7448'))
        box(fg, tx, ty + 10, tx + 34, ty + 13, ('#8a6a4c', '#9a7a5c', '#6b5034'))
        fg.fill(fg.rect(tx + 2, ty + 14, tx + 3, ty + 16), '#565a6e'); fg.fill(fg.rect(tx + 31, ty + 14, tx + 32, ty + 16), '#565a6e')
        box(fg, tx + 28, ty + 1, tx + 32, ty + 6, ('#9aa0b4', '#c3c8d8', '#6d7286'))  # 수저통
        if i in (2, 4):                                                     # 국밥 그릇
            fg.shaded(fg.ell(tx + 8, ty + 1, tx + 18, ty + 7), '#2a2420', '#3e3530', '#1a1612')
            fg.fill(fg.ell(tx + 10, ty + 2, tx + 16, ty + 5), '#d9b47a')
            fg.fill(fg.rect(tx + 20, ty + 3, tx + 25, ty + 3), '#c3c8d8')
            fg.fill(fg.ell(tx + 4, ty + 3, tx + 8, ty + 7), '#e8e2d6'); fg.fill(fg.rect(tx + 5, ty + 4, tx + 7, ty + 5), '#d9543b')
    # 셀프 반찬대
    box(fg, 296, 96, 314, 128, ('#b9b2a4', '#d8d2c4', '#8f897c'))
    for j, col in enumerate(('#d9543b', '#6aa84f', '#e7c35a')):
        fg.fill(fg.rect(299, 99 + j * 9, 311, 104 + j * 9), col)
    # 입구 (아래 가운데) : 유리문 + 종
    bg.fill(bg.rect(140, 166, 180, 179), '#2b3d5e')
    bg.fill(bg.rect(140, 166, 180, 166), '#c3d2ea')
    bg.fill(bg.rect(160, 166, 160, 179), '#9fb3d1')
    bg.px(156, 172, '#e7b64c'); bg.px(164, 172, '#e7b64c')
    for x in range(144, 178, 9):
        bg.px(x, 175, '#8fd4ff')
    # 조명
    tubes = sum(0.55 * blob(x, 90, 34, 1, 0.8) for x in (60, 160, 260))
    tv = 0.4 * blob(192, 20, 12)
    kitchen = 0.5 * blob(40, 30, 22, 0.8, 1)
    door = 0.4 * blob(160, 180, 18)
    lights = [(tubes, (0.85, 0.75, 0.55), (0.06, 0.05, 0.03)), (tv, (0.4, 0.6, 1.0), (0.02, 0.03, 0.08)),
              (kitchen, (1.0, 0.7, 0.4), (0.08, 0.04, 0.0)), (door, (0.5, 0.65, 1.0), (0.02, 0.04, 0.09))]
    raw_b, raw_f = bg.a.copy(), fg.a.copy()
    light(bg, (0.6, 0.55, 0.5), lights, 0.55); light(fg, (0.6, 0.55, 0.5), lights, 0.55)
    keep(bg, raw_b, bg.rect(178, 10, 206, 26) | bg.rect(266, 8, 274, 12))
    keep(fg, raw_f, fg.rect(237, 65, 247, 70))
    save(bg, 'gukbap_bg'); save(fg, 'gukbap_fg')
    return bg, fg


if __name__ == '__main__':
    lb, lf = lobby()
    gb, gf = gukbap()
    pv = Image.new('RGBA', (W, H * 2 + 4), '#000')
    for i, (b, f) in enumerate(((lb, lf), (gb, gf))):
        im = Image.fromarray(b.a, 'RGBA'); im.alpha_composite(Image.fromarray(f.a, 'RGBA'))
        pv.paste(im, (0, i * (H + 4)))
    pv.resize((W * 3, (H * 2 + 4) * 3), Image.NEAREST).save(f'{OUT}/preview_places.png')
    print('ok')
