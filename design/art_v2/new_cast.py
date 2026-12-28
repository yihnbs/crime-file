"""「기억을 잃은 목격자」와 「수상한 마을」 인물 그림 (2026-12-28, 1024 상반신 2×2 · 걷는 3×3 · 1248×832 서 있는 3칸)

원본은 interro/orig, sprites_ai/orig 에 있다. 오른쪽 아래 ✦ 표시를 지워 interro, sprites_ai 에 두고 상반신을 게임용으로 뽑는다.
작은 전신은 sprites_fine.py 가 뽑는다.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import wm
from extras_final import ASSETS, HERE, WM_BUST, WM_STAND
from sprites_ai import convert_bust

BUSTS = ['yeoreum', 'dain', 'doyun', 'sera', 'mansu', 'sodam', 'hyesuk', 'eunchan', 'boksun']
WALK = ['yeoreum', 'sodam']
STAND = ['doyun', 'sera', 'mansu', 'hyesuk', 'eunchan', 'boksun']


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS
    T = wm.template(HERE / 'out' / 'Gemini_Generated_Image_pr9cjipr9cjipr9c.png', *WM_STAND)
    jobs = [('interro', b, WM_BUST) for b in BUSTS] + [('sprites_ai', w, WM_BUST) for w in WALK] + [('sprites_ai', f'{s}_stand', WM_STAND) for s in STAND]
    for d, name, at in jobs:
        a = np.array(Image.open(HERE / d / 'orig' / f'{name}.png').convert('RGB'))
        Image.fromarray(wm.unblend(a, T, *at).astype(np.uint8)).save(HERE / d / f'{name}.png')
    for b in BUSTS:
        sheet, fw, fh = convert_bust(b, s=2.25); sheet.save(out / f'bust_{b}.png'); print(b, fw, fh)


if __name__ == '__main__':
    main()
