"""맵 캐릭터 도트: 16×24, 시트 48×72 (행: 아래/옆(오른쪽)/위, 열: 서기/왼발/오른발).
왼쪽 보기는 게임에서 옆 행을 좌우 반전해서 쓴다.
옷 색은 초상화 일러스트와 맞춘다. 눈은 검은 2px + 흰 하이라이트(치비).
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'art_scripts'))
from px import Canvas  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), 'out')
O = '#14111c'
SK = ('#f6cfae', '#fde2c8', '#dba184')
BLUSH = '#f2a19a'
EYE = '#231a26'

CHARS = {
    'det': dict(hair=('#2b2430', '#43384d', '#1a1520'), style='short',
                top=('#b8925e', '#d4ad76', '#8a6a42'), inner='#eeeae0', coat=True,
                bottom='#2e2e40', shoe='#3a2a24'),
    'sua': dict(hair=('#4a3128', '#6a4a3a', '#2f1e19'), style='long',
                top=('#efe3c8', '#fbf4e2', '#c9b896'), inner='#f7f4ee', coat=False,
                bottom='#3a4566', shoe='#2a2a34', lanyard='#3f7fd0'),
    'boss': dict(hair=('#2a2a32', '#4a4a58', '#17171d'), style='slick',
                 top=('#2f3d63', '#45578a', '#1f2944'), inner='#1b1b22', coat=True,
                 bottom='#26304e', shoe='#151519'),
    'sunja': dict(hair=('#8a7a70', '#ab9d92', '#625650'), style='perm',
                  top=('#8fc3e0', '#b8ddf0', '#5f93b3'), inner='#8fc3e0', coat=False,
                  bottom='#5f6b7a', shoe='#3a3a44', apron=('#5f9a63', '#7fbb7f', '#3f6e47')),
    'jiho': dict(hair=('#3a3036', '#56484f', '#221c20'), style='messy',
                 top=('#8a8d96', '#a9acb5', '#62656e'), inner='#8a8d96', coat=False,
                 bottom='#2e3240', shoe='#e8e8ec', phones='#d8433f'),
}

# 걷기: (왼다리 y끝, 오른다리 y끝, 몸 들썩, 팔 흔들기)
FRAMES = [(22, 22, 0, 0), (23, 21, 1, 1), (21, 23, 1, -1)]


def legs(c, d, f, side):
    ly, ry, _, _ = FRAMES[f]
    if side:
        # 옆모습: 다리 두 개가 앞뒤로 벌어진다
        if f == 0:
            c.fill(c.rect(7, 20, 8, 22), d['bottom']); c.fill(c.rect(7, 23, 9, 23), d['shoe'])
        else:
            a, b = (5, 9) if f == 1 else (9, 5)
            c.fill(c.rect(a, 20, a + 1, 22), d['bottom']); c.fill(c.rect(a, 23, a + 2, 23), d['shoe'])
            c.fill(c.rect(b, 20, b + 1, 21), d['bottom']); c.fill(c.rect(b, 22, b + 2, 22), d['shoe'])
        return
    c.fill(c.rect(5, 20, 6, ly - 1), d['bottom']); c.fill(c.rect(5, ly, 6, ly), d['shoe'])
    c.fill(c.rect(9, 20, 10, ry - 1), d['bottom']); c.fill(c.rect(9, ry, 10, ry), d['shoe'])


def body(c, d, f, view, bob):
    T = d['top']
    y0 = 12 + bob
    if view == 'side':
        c.shaded(c.rect(5, y0, 10, 20), T[0], T[1], T[2])
        sw = FRAMES[f][3]
        c.fill(c.rect(7 + sw, y0 + 1, 8 + sw, y0 + 6), T[2])                    # 팔
        c.fill(c.rect(7 + sw, y0 + 7, 8 + sw, y0 + 7), SK[2])
        if d.get('apron'):
            c.fill(c.rect(9, y0 + 2, 10, 19), d['apron'][0])
        if d.get('coat'):
            c.fill(c.rect(10, y0, 10, y0 + 2), d['inner'])
        return
    c.shaded(c.rect(4, y0, 11, 20), T[0], T[1], T[2])
    sw = FRAMES[f][3]
    c.fill(c.rect(3, y0 + 1 - sw, 3, y0 + 6 - sw), T[2]); c.fill(c.rect(12, y0 + 1 + sw, 12, y0 + 6 + sw), T[2])
    c.px(3, y0 + 7 - sw, SK[2]); c.px(12, y0 + 7 + sw, SK[2])
    if view == 'up':
        if d.get('apron'):
            c.fill(c.rect(4, y0 + 3, 11, y0 + 3), d['apron'][2])                # 앞치마 끈
        if d['style'] == 'messy':
            c.fill(c.rect(5, y0, 10, y0 + 2), T[2])                             # 후드
        return
    if d.get('coat'):
        c.fill(c.rect(7, y0, 8, 20), T[2]); c.fill(c.rect(7, y0, 8, y0 + 2), d['inner'])
        c.fill(c.rect(4, y0 + 5, 11, y0 + 5), T[2])                             # 벨트선
    if d.get('apron'):
        A = d['apron']
        c.shaded(c.rect(5, y0 + 3, 10, 20), A[0], A[1], A[2])
        c.fill(c.rect(6, y0, 6, y0 + 2), A[0]); c.fill(c.rect(9, y0, 9, y0 + 2), A[0])
    if d.get('lanyard'):
        c.pxs([(5, y0), (6, y0 + 1), (7, y0 + 2), (10, y0), (9, y0 + 1), (8, y0 + 2)], d['lanyard'])
        c.fill(c.rect(7, y0 + 3, 8, y0 + 4), '#f4f4f8')                         # 사원증
    if d['style'] == 'messy':
        c.fill(c.rect(6, y0, 9, y0), T[2]); c.pxs([(7, y0 + 1), (8, y0 + 3)], '#dcdce2')  # 후드 끈


def head(c, d, view, bob):
    H = d['hair']
    y = bob
    st = d['style']
    if view == 'up':
        c.shaded(c.ell(3, 1 + y, 12, 11 + y), H[0], H[1], H[2])
        if st == 'long':
            c.shaded(c.rect(4, 8 + y, 11, 15 + y), H[0], H[1], H[2])
        if st == 'perm':
            c.pxs([(4, 4 + y), (7, 2 + y), (10, 5 + y), (6, 8 + y), (9, 9 + y)], H[1])
        if d.get('phones'):
            c.fill(c.rect(3, 12 + y, 12, 12 + y), d['phones'])
        return
    c.shaded(c.ell(3, 1 + y, 12, 11 + y), SK[0], SK[1], SK[2])
    # 앞머리/모자 모양
    if view == 'down':
        cap = c.ell(2, 0 + y, 13, 9 + y) & c.rect(0, 0, 15, 4 + y)
        c.shaded(cap, H[0], H[1], H[2])
        c.fill(c.rect(3, 4 + y, 3, 8 + y), H[0]); c.fill(c.rect(12, 4 + y, 12, 8 + y), H[2])
        if st in ('short', 'messy'):
            c.pxs([(5, 5 + y), (9, 5 + y)], H[0])
        if st == 'messy':
            c.pxs([(4, 0 + y), (8, -1 + y if y else 0), (11, 0 + y), (6, 5 + y), (10, 5 + y)], H[1])
        if st == 'slick':
            c.pxs([(9, 4 + y), (10, 4 + y), (11, 5 + y)], H[0]); c.px(5, 2 + y, H[1]); c.px(6, 2 + y, H[1])
        if st == 'long':
            c.pxs([(6, 5 + y), (7, 5 + y), (10, 5 + y)], H[0])
        if st == 'perm':
            c.pxs([(3, 3 + y), (5, 1 + y), (8, 1 + y), (11, 2 + y), (12, 4 + y), (2, 5 + y)], H[1])
        # 치비 눈: 검은 2px 세로 + 흰 점
        for ex in (5, 9):
            c.fill(c.rect(ex, 7 + y, ex + 1, 8 + y), EYE); c.px(ex, 7 + y, '#ffffff')
        c.pxs([(4, 9 + y), (11, 9 + y)], BLUSH)
        if d.get('phones'):
            c.fill(c.rect(3, 12 + y, 12, 12 + y), d['phones']); c.fill(c.rect(3, 11 + y, 4, 12 + y), d['phones'])
            c.fill(c.rect(11, 11 + y, 12, 12 + y), d['phones'])
    else:  # side (오른쪽 보기)
        cap = (c.ell(2, 0 + y, 13, 9 + y) & c.rect(0, 0, 15, 4 + y)) | c.rect(3, 3 + y, 6, 9 + y)
        c.shaded(cap, H[0], H[1], H[2])
        c.px(7, 6 + y, H[2])                                                     # 귀 옆 머리선
        if st == 'messy':
            c.pxs([(4, 0 + y), (9, 0 + y), (12, 1 + y)], H[1])
        if st == 'perm':
            c.pxs([(3, 2 + y), (6, 1 + y), (10, 1 + y), (2, 6 + y)], H[1])
        if st == 'slick':
            c.pxs([(11, 4 + y), (12, 5 + y)], H[0])
        c.fill(c.rect(10, 7 + y, 11, 8 + y), EYE); c.px(10, 7 + y, '#ffffff')
        c.px(11, 9 + y, BLUSH)
        if d.get('phones'):
            c.fill(c.ell(5, 9 + y, 8, 12 + y), d['phones'])


def frame(name, view, f):
    d = CHARS[name]
    c = Canvas(16, 24)
    bob = 0  # 머리 들썩은 몸 위치만 움직이면 어색해서, 걷기 프레임에서 몸 전체를 1px 내린다
    _, _, down, _ = FRAMES[f]
    if d['style'] == 'long' and view != 'up':   # 긴 머리는 몸보다 먼저 (뒤에)
        H = d['hair']
        back = (c.rect(3, 4, 12, 15) if view == 'down' else c.rect(3, 4, 7, 16))
        c.shaded(back, H[0], H[1], H[2])
    legs(c, d, f, view == 'side')
    body(c, d, f, view, 0)
    head(c, d, view, 0)
    c.outline(O)
    if down:  # 발이 땅에 닿는 순간 살짝 낮아진다 (다리 제외 전체 1px)
        a = c.a.copy()
        top = np.zeros_like(a); top[1:20] = a[0:19]
        c.a[0:20] = top[0:20]
    return c.a


def sheet(name):
    rows = []
    for view in ('down', 'side', 'up'):
        rows.append(np.concatenate([frame(name, view, f) for f in range(3)], axis=1))
    return Image.fromarray(np.concatenate(rows, axis=0), 'RGBA')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    sheets = {n: sheet(n) for n in CHARS}
    for n, im in sheets.items():
        im.save(f'{OUT}/spr_{n}.png')
    # 미리보기 1: 시트 모음 (흰 배경, 6배)
    W = 48 * len(sheets) + 8 * (len(sheets) + 1)
    pv = Image.new('RGBA', (W, 72 + 16), '#e9e4f0')
    for i, im in enumerate(sheets.values()):
        pv.paste(im, (8 + i * 56, 8), im)
    pv.resize((pv.width * 6, pv.height * 6), Image.NEAREST).save(f'{OUT}/preview_sprite_sheets.png')
    # 미리보기 2: 밤 사무실 위 5명
    comp = Image.open(f'{OUT}/office_bg.png').convert('RGBA')
    spots = {'det': (148, 136, 'down', 0), 'sua': (100, 120, 'side', 1), 'boss': (230, 120, 'down', 0),
             'sunja': (40, 132, 'side', 2), 'jiho': (190, 140, 'up', 0)}
    rowi = {'down': 0, 'side': 1, 'up': 2}
    for n, (x, y, v, f) in spots.items():
        sp = sheets[n].crop((f * 16, rowi[v] * 24, f * 16 + 16, rowi[v] * 24 + 24))
        spa = np.array(sp).astype(np.float32); spa[:, :, :3] *= np.array([0.80, 0.82, 0.95])
        sp = Image.fromarray(spa.clip(0, 255).astype(np.uint8))
        comp.paste(sp, (x, y), sp)
    comp = Image.alpha_composite(comp, Image.open(f'{OUT}/office_fg.png'))
    comp.resize((comp.width * 4, comp.height * 4), Image.NEAREST).save(f'{OUT}/preview_sprites.png')
    print('ok')
