"""맵 캐릭터 도트 v2: 손으로 찍은 픽셀 템플릿.

프레임 16×24, 시트 48×72 (행: 아래/옆(오른쪽)/위, 열: 서기/걸음A/걸음B).
왼쪽 보기는 게임에서 옆 행을 좌우 반전한다. 외곽선은 자동(px.Canvas.outline).
템플릿 글자: '.' 투명, 나머지는 팔레트 글자 (인물마다 색이 다름).
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'art_scripts'))
from px import Canvas, hx  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), 'out')
O = '#16121e'

BASE = {  # 모든 인물 공통
    'S': '#f8d3b4', 's': '#e2a98c', 'W': '#ffffff', 'E': '#2a1d2c', 'B': '#f4a3a0', 'm': '#c66f6a',
}

# ------------------------------------------------------------------ 얼굴 (피부 + 눈)
FACE = {
    'down': [
        "................",
        "................",
        "................",
        "................",
        "....SSSSSSSS....",
        "...SSSSSSSSSS...",
        "...SSSSSSSSSS...",
        "...S##SSSS##S...",
        "...S##SSSS##S...",
        "...BSSSSmSSSB...",
        "....SSSSSSSS....",
        "......ssss......",
    ],
    'side': [
        "................",
        "................",
        "................",
        "................",
        "....SSSSSSSS....",
        "....SSSSSSSSS...",
        "....SSSSSSSSSS..",
        "....SSSSSS##SS..",
        "....SSSSSS##SSS.",
        "....SSSSSSSSBS..",
        ".....SSSSSSSm...",
        "......sss.......",
    ],
}
EYES = {  # '#' 2×2 자리에 들어갈 모양 (위줄, 아랫줄)
    'normal': ("EW", "EE"),
    'smile': ("SS", "EE"),
    'sleepy': ("EE", "EE"),
    'stern': ("EW", "EE"),
}
EYES_SIDE = {'normal': ("EW", "EE"), 'smile': ("SS", "EE"), 'sleepy': ("EE", "EE"), 'stern': ("EW", "EE")}

# 머리 실루엣 (뒤통수, 위에서 볼 때)
HEAD_UP = [
    "................",
    ".....HHHHHH.....",
    "....HHhhHHHH....",
    "...HHhhHHHHHH...",
    "...HHHHHHHHHH...",
    "...HHHHHHHHHH...",
    "...HHHHHHHHHH...",
    "...HHHHHHHHHH...",
    "...HHHHHHHHHH...",
    "...KHHHHHHHHK...",
    "....KHHHHHHK....",
    "......ssss......",
]

# ------------------------------------------------------------------ 인물별 머리카락 (앞)
HAIR = {
    'det': {
        'down': [
            "................",
            ".....HHHhHH.....",
            "....HHHhhHHH....",
            "...HHHhhHHHHH...",
            "...HHHHHHHHHHH..",
            "...HHSSHHHHHH...",
            "...HSSSSSSSHH...",
        ],
        'side': [
            "................",
            ".....HHHHH......",
            "....HHHhhHH.....",
            "...HHHHHhhHHH...",
            "...HHHHHHHHHHH..",
            "...HHHHHHHSSHH..",
            "...HHHHHSSSSSH..",
            "...HHHsS........",
            "...HHHHS........",
            "....HH..........",
        ],
    },
    'sua': {
        'down': [
            "................",
            ".....HHHHHH.....",
            "....HhHHHHhH....",
            "...HhHHHHHHhH...",
            "...HHHHHHHHHH...",
            "...HHHSHHSHHH...",
            "...HHSSSSSSHH...",
            "...H........H...",
            "...H........H...",
            "...H........H...",
            "...HH......HH...",
        ],
        'side': [
            "................",
            ".....HHHHH......",
            "....HHhhhHH.....",
            "...HHHhhHHHHH...",
            "...HHHHHHHHHHH..",
            "...HHHHHHHSHHH..",
            "...HHHHHHSSSSH..",
            "...HHHsS........",
            "...HHHHS........",
            "...HHHH.........",
            "...HHHH.........",
        ],
    },
    'boss': {
        'down': [
            "................",
            ".....HHhhHH.....",
            "....HHhhhHHH....",
            "...HHHhhgHHHH...",
            "...HHHHHHHHHH...",
            "...HHSSSSSSHH...",
            "...HSddSSddSH...",
        ],
        'side': [
            "................",
            ".....HHhhH......",
            "....HHHhhhHH....",
            "...HHHHHhhgHH...",
            "...HHHHHHHHHHH..",
            "...HHHHHSSSSSH..",
            "...HHHHSSSSddS..",
            "...HHHsS........",
            "...HHHHS........",
        ],
    },
    'sunja': {
        'down': [
            ".....h....h.....",
            "...hHHHhHHHH....",
            "..hHHHHHHHhHH...",
            "..HHhHHHHHHHHh..",
            "..HHHHHHhHHHHH..",
            "..HHHSSSSSSHHH..",
            "..hHSSSSSSSSHh..",
            "..H..........H..",
            "..h..........h..",
        ],
        'side': [
            ".....h..........",
            "...hHHHhHHH.....",
            "..hHHHHHHHhHH...",
            "..HHhHHHHHHHHh..",
            "..HHHHHHhHHHHH..",
            "..HHHHHHHSSSHH..",
            "..hHHHHSSSSSSH..",
            "..HHHHsS........",
            "..hHHHHS........",
            "...hH...........",
        ],
    },
    'jiho': {
        'down': [
            "...h...h..h.....",
            "....HhHHhHHh....",
            "...HHHHHHHHHH...",
            "...HHhHHHhHHH...",
            "..HHHHHHHHHHHH..",
            "...HSHHSHHSHH...",
            "...HSSSSSSSSH...",
        ],
        'side': [
            "....h..h........",
            ".....HhHHhH.....",
            "...HHHHHHHHHh...",
            "..HHHhHHHhHHHH..",
            "..HHHHHHHHHHHHH.",
            "...HHHHHHSHHSH..",
            "...HHHHHSSSSSH..",
            "...HHHsS........",
            "...HHHHS........",
        ],
    },
}
# 긴 머리: 몸 뒤로 내려오는 부분 (몸보다 먼저 그림)
HAIR_BACK = {
    'sua': {
        'down': ["", "", "", "", "", "", "..HHHHHHHHHHHH..", "..HHHHHHHHHHHH..", "..HHHHHHHHHHHH..",
                 "..HHHHHHHHHHHH..", "..HHHHHHHHHHHH..", "..HHHHHHHHHHHH..", "..HHHHHHHHHHHH..",
                 "..HHH......HHH..", "..hHH......HHh..", "...h........h..."],
        'side': ["", "", "", "", "", "", "", "..HHHH..........", "..HHHHH.........", "..HHHHH.........",
                 "..HHHHH.........", "..HHHHH.........", "..HHHHH.........", "..HHHH..........",
                 "..hHHH..........", "...hH..........."],
        'up': ["", "", "", "", "", "", "", "", "", "...HHHHHHHHHH...", "...HHHHHHHHHH...", "....HHHHHHHH....",
               "....HHHHHHHH....", "....HHHhHHHH....", "....HHHHHHHH....", ".....hHHHHh.....", "......hhhh......"],
    },
}
# 위에서 볼 때 덧그림
HAIR_UP_EXTRA = {
    'sunja': [".....h....h.....", "...hHHHhHHHH....", "..hHHHHHHHhHH...", "..HHhHHHHHHHHh..",
              "..HHHHHHhHHHHH..", "..HHHHHHHHHHHH..", "..hHHhHHHHHHHh..", "..HHHHHHHHhHHH..",
              "..hHHHHHHHHHHh..", "...HHHHHHHHHH..."],
    'jiho': ["...h...h..h.....", "....HhHHhHHh....", "...HHHHHHHHHH...", "..HHHhHHHhHHHH..",
             "..HHHHHHHHHHHH.."],
    'boss': ["................", ".....HHhhHH.....", "....HHhhhHHH....", "...HHHhhgHHHH..."],
}

# ------------------------------------------------------------------ 몸 (행 12~19)
BODY = {
    'det': {
        'down': [
            "....CLIAAILc....",
            "...cCLLAALCCc...",
            "...cCCLAACCCc...",
            "...cCCCAACCCc...",
            "...cbbbbbbbbc...",
            "...SCCCccCCCS...",
            "....CCCccCCC....",
            "....cCCccCCc....",
        ],
        'up': [
            "....cCCCCCCc....",
            "...cCLCCCCCCc...",
            "...cCLCCCCCCc...",
            "...cCCCCCCCCc...",
            "...cbbbbbbbbc...",
            "...SCCCccCCCS...",
            "....CCCccCCC....",
            "....cCCccCCc....",
        ],
        'side': [
            ".....cCCCI......",
            ".....CCCCLC.....",
            ".....CCCCLC.....",
            ".....CCCCLC.....",
            ".....bbbbbb.....",
            ".....CCCCCC.....",
            ".....CCCCCC.....",
            ".....cCCCCc.....",
        ],
    },
    'sua': {
        'down': [
            "....CAWWWWAC....",
            "...cCLAWWACCc...",
            "...cCLCaaCCCc...",
            "...cCLCaaCCCc...",
            "...cCLCCCCCCc...",
            "...SPPPPPPPPS...",
            "....PPPPPPPP....",
            "....pPPPPPPp....",
        ],
        'up': [
            "....cCCCCCCc....",
            "...cCCCCCCCCc...",
            "...cCCCCCCCCc...",
            "...cCCCCCCCCc...",
            "...cCCCCCCCCc...",
            "...SPPPPPPPPS...",
            "....PPPPPPPP....",
            "....pPPPPPPp....",
        ],
        'side': [
            ".....CCCCW......",
            ".....CCCCAC.....",
            ".....CCCCaC.....",
            ".....CCCCLC.....",
            ".....CCCCCC.....",
            ".....PPPPPP.....",
            ".....PPPPPP.....",
            ".....pPPPPp.....",
        ],
    },
    'boss': {
        'down': [
            "....CCIIIICC....",
            "...cCLIIIILCc...",
            "...cCLLIILLCc...",
            "...cCCLIILCCc...",
            "...cCCCIICCCc...",
            "...SCCCCCCCCS...",
            "....CCCccCCC....",
            "....PPPPPPPP....",
        ],
        'up': [
            "....cCCCCCCc....",
            "...cCCCCCCCCc...",
            "...cCCCCCCCCc...",
            "...cCCCCCCCCc...",
            "...cCCCCCCCCc...",
            "...SCCCCCCCCS...",
            "....CCCccCCC....",
            "....PPPPPPPP....",
        ],
        'side': [
            ".....cCCCI......",
            ".....CCCCLI.....",
            ".....CCCCCL.....",
            ".....CCCCCC.....",
            ".....CCCCCC.....",
            ".....CCCCCC.....",
            ".....CCCCCC.....",
            ".....PPPPPP.....",
        ],
    },
    'sunja': {
        'down': [
            "....CCLLLLCC....",
            "...cCAAAAAACc...",
            "...cCAaAAaACc...",
            "...cCAAAAAACc...",
            "...caaaaaaaac...",
            "...SAAAAAAAAS...",
            "....AAAaAAAA....",
            "....aAAAAAAa....",
        ],
        'up': [
            "....cCCCCCCc....",
            "...cCaCCCCaCc...",
            "...cCCaCCaCCc...",
            "...cCCCaaCCCc...",
            "...caaaaaaaac...",
            "...SCCCaaCCCS...",
            "....CCaCCaCC....",
            "....cCCCCCCc....",
        ],
        'side': [
            ".....cCCCC......",
            ".....CCCCAA.....",
            ".....CCCCAA.....",
            ".....CCCCAA.....",
            ".....aaaaaa.....",
            ".....CCCCAA.....",
            ".....CCCCAA.....",
            ".....cCCCAa.....",
        ],
    },
    'jiho': {
        'down': [
            "...aAACCCCAAa...",
            "...cCLCICICCc...",
            "...cCLCICICCc...",
            "...cCLCCCCCCc...",
            "...cCddddddCc...",
            "...SCddddddCS...",
            "....CCCCCCCC....",
            "....cccccccc....",
        ],
        'up': [
            "....ccCCCCcc....",
            "...cCcccccCCc...",
            "...cCCccccCCc...",
            "...cCCCCCCCCc...",
            "...cCCCCCCCCc...",
            "...SCCCCCCCCS...",
            "....CCCCCCCC....",
            "....cccccccc....",
        ],
        'side': [
            ".....ccAAC......",
            ".....cCAACC.....",
            ".....CCCCLC.....",
            ".....CCCCLC.....",
            ".....CCCCdd.....",
            ".....CCCCdd.....",
            ".....CCCCCC.....",
            ".....cccccc.....",
        ],
    },
}

# 다리 (행 20~23). P 바지, p 먼 쪽 다리, F 신발
LEGS = {
    'down': [
        ["....PPP..PPP....", ".....PP..PP.....", ".....PP..PP.....", "....FFF..FFF...."],
        ["....PPP..PPP....", ".....PP..PP.....", ".....PP..FF.....", "....FFF........."],
        ["....PPP..PPP....", ".....PP..PP.....", ".....FF..PP.....", ".........FFF...."],
    ],
    'side': [
        [".....PPPPPP.....", "......PPPP......", "......PPP.......", "......FFFF......"],
        [".....PPPPPP.....", ".....pp..PP.....", "....pp....PP....", "...FF......FFF.."],
        [".....PPPPPP.....", ".....PP..pp.....", "....PP....pp....", "...FF......FF..."],
    ],
}
LEGS['up'] = LEGS['down']

CHARS = {
    'det': dict(eyes='normal', pal={'H': '#2b2633', 'h': '#4b4258', 'K': '#1c1822', 'C': '#c39a63', 'c': '#8f6c43',
                                    'L': '#ddb984', 'I': '#efebe2', 'A': '#8a3d3d', 'b': '#6a4e30',
                                    'P': '#2f3044', 'p': '#22222f', 'F': '#3b2a23'}),
    'sua': dict(eyes='normal', pal={'H': '#4d3329', 'h': '#74503f', 'K': '#311f1a', 'C': '#efe3c8', 'c': '#c7b590',
                                    'L': '#fffaf0', 'W': '#ffffff', 'A': '#3f7fd0', 'a': '#f1f1f6',
                                    'P': '#39446a', 'p': '#2a3250', 'F': '#2a2a34'}),
    'boss': dict(eyes='stern', pal={'H': '#25252d', 'h': '#45455a', 'g': '#8a8a99', 'K': '#17171d', 'd': '#25252d',
                                    'C': '#2f3d63', 'c': '#1f2944', 'L': '#4a5c91', 'I': '#17171d',
                                    'P': '#262f4c', 'p': '#1b2238', 'F': '#121216'}),
    'sunja': dict(eyes='smile', pal={'H': '#8d7d72', 'h': '#b5a79c', 'K': '#665a52', 'C': '#93c6e2', 'c': '#5f93b3',
                                     'L': '#c4e3f3', 'A': '#62a067', 'a': '#3f6e47',
                                     'P': '#5f6b7a', 'p': '#4a5462', 'F': '#3a3a44'}),
    'jiho': dict(eyes='sleepy', pal={'H': '#3b3138', 'h': '#5e4d57', 'K': '#251e23', 'C': '#8d9099', 'c': '#646771',
                                     'L': '#adb0b9', 'I': '#e4e4ea', 'A': '#dc4642', 'a': '#8e2a2a', 'd': '#767983',
                                     'P': '#2e3242', 'p': '#222533', 'F': '#ececf0'}),
}


def stamp(c, rows, pal, y0=0, x0=0):
    for j, row in enumerate(rows):
        if not row:
            continue
        assert len(row) == 16, (row, len(row))
        for i, ch in enumerate(row):
            if ch == '.' or ch == '#':
                continue
            col = pal.get(ch) or BASE.get(ch)
            if col is None:
                raise KeyError(ch)
            c.px(x0 + i, y0 + j, col)


def eyes(c, view, style, bob):
    top, bot = (EYES if view == 'down' else EYES_SIDE)[style]
    rows = FACE[view]
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == '#':
                # 각 눈의 왼쪽 위 칸 기준 오프셋
                k = 0 if row[i - 1] != '#' else 1
                src = top if rows[j - 1][i] != '#' else bot
                col = {'W': '#ffffff', 'E': '#2a1d2c', 'S': BASE['S']}[src[k]]
                c.px(i, j + bob, col)


def frame(name, view, f):
    d = CHARS[name]
    pal = d['pal']
    c = Canvas(16, 24)
    bob = 1 if f else 0
    back = HAIR_BACK.get(name, {}).get(view)
    if back:
        stamp(c, back, pal, bob)
    # 다리
    legs = LEGS[view][f]
    if view == 'side':
        stamp(c, legs, pal | {'p': pal['p']}, 20)
    else:
        stamp(c, legs, pal, 20)
    # 몸
    stamp(c, BODY[name][view if view != 'side' else 'side'], pal, 12 + bob)
    if view == 'side':  # 팔 (걸을 때 앞뒤로)
        ax = {0: 7, 1: 8, 2: 6}[f]
        for y in range(13, 17):
            c.px(ax, y + bob, pal['c'])
        c.px(ax, 17 + bob, BASE['S'])
    # 머리
    if view == 'up':
        stamp(c, HEAD_UP, pal, bob)
        if name in HAIR_UP_EXTRA:
            stamp(c, HAIR_UP_EXTRA[name], pal, bob)
        if back:  # 긴 머리는 등 위로
            stamp(c, HAIR_BACK[name]['up'], pal, bob)
    else:
        stamp(c, FACE[view], pal, bob)
        eyes(c, view, d['eyes'], bob)
        stamp(c, HAIR[name][view], pal, bob)
    c.outline(O)
    return c.a


def sheet(name):
    rows = [np.concatenate([frame(name, v, f) for f in range(3)], axis=1) for v in ('down', 'side', 'up')]
    return Image.fromarray(np.concatenate(rows, axis=0), 'RGBA')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    sheets = {n: sheet(n) for n in CHARS}
    for n, im in sheets.items():
        im.save(f'{OUT}/spr_{n}.png')
    W = 48 * len(sheets) + 8 * (len(sheets) + 1)
    pv = Image.new('RGBA', (W, 72 + 16), '#e9e4f0')
    for i, im in enumerate(sheets.values()):
        pv.paste(im, (8 + i * 56, 8), im)
    pv.resize((pv.width * 6, pv.height * 6), Image.NEAREST).save(f'{OUT}/preview_sprite_sheets.png')
    print('ok')
