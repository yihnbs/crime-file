"""「수상한 마을」 어른 네 명과 장면 네 장을 게임용으로 뽑는다 (원본: 사건/수상한_마을/추가_그림)

옷이 초록인 두 사람은 배경이 분홍이다. 색을 통째로 뒤집으면 분홍이 초록이 되니까, 뒤집어서 같은 도구로 뽑고 다시 뒤집는다.
python village_more.py <원본 폴더> <저장 폴더>"""
import sys; sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent)); sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
from PIL import Image
import wm
import sprites_head as H
import steps
from sprites_ai import convert_bust
HERE = Path(__file__).parent; SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2]); wm.N = 96; M = 160
HEAD = {'jeongsik': 41, 'gapsu': 41, 'suncheol': 41, 'malsuk': 44}; PINK = {'jeongsik', 'gapsu'}
SCENES = ['v_bell', 'v_bags', 'v_table', 'v_door']


def clean(name, T, flip=False):
    a = np.array(Image.open(SRC / f'{name}.png').convert('RGB')); h, w = a.shape[:2]; a = wm.unblend(a, T, h - M, w - M).astype(np.uint8)
    return Image.fromarray(255 - a if flip else a).resize((w // 2, h // 2), Image.BOX)


def back(im):
    a = np.array(im); a[..., :3] = np.where(a[..., 3:] > 0, 255 - a[..., :3], 0); return Image.fromarray(a)


def cane(im):
    """걷는 칸에서 다리만 옮기다 갈라진 지팡이를 선 자세의 것으로 되돌린다"""
    a = np.array(im); leg = steps.LEG.get('malsuk', 14)
    for row, sl in enumerate([slice(0, 18), slice(41, 60), slice(41, 60)]):
        y = slice((row + 1) * 85 - leg - 3, (row + 1) * 85)
        for col in (1, 2): a[y, col * 60 + sl.start:col * 60 + sl.stop] = a[y, sl]
    return Image.fromarray(a)


if __name__ == '__main__':
    im = Image.open(SRC / 'malsuk_stand.png'); T = wm.template(SRC / 'malsuk_stand.png', im.height - M, im.width - M)
    for p in SCENES: clean(p, T).save(HERE / 'scenes' / f'{p}.png')
    for c in HEAD:
        f = c in PINK; A, B = HERE / 'interro' / f'{c}.png', HERE / 'sprites_ai' / f'{c}_stand.png'
        clean(c, T, f).save(A); clean(f'{c}_stand', T, f).save(B)
        sheet, fw, fh = convert_bust(c, s=2.25); H.HEAD[c] = HEAD[c]; spr = H.sheet(c)
        if f: sheet, spr = back(sheet), back(spr); clean(c, T).save(A); clean(f'{c}_stand', T).save(B)
        sheet.save(OUT / f'bust_{c}.png'); walk = steps.sheet(spr, c); (cane(walk) if c == 'malsuk' else walk).save(OUT / f'spr_{c}_fine.png'); print(c, fw, fh)
