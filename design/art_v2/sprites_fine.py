"""(옛 크기: 80도트. 지금 게임에 든 것은 sprites_tall.py 가 뽑는다)
걷는 캐릭터 시트를 큰 원본에서 바로 뽑는다 → game/frontend/assets/spr_<id>_fine.png (칸 60×85, 3×3)

예전 시트(_hi 48×68 → _sm 36×51)는 두 번 줄여서 눈·안경·사원증이 뭉개졌다. 이 시트는 한 번에 뽑고,
게임은 인물만 방보다 두 배 촘촘하게(1280×720 기준 1:1) 그린다. 그래서 작아져도 얼굴이 또렷하다.

python sprites_fine.py [저장 폴더]
크기를 바꾸면 game/frontend/js/office3d/actors.js 의 CW·CH, scenes/OfficeScene.js 의 sprOf 도 같이 바꾼다.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import extras_final as extras
from sprites_ai import convert_hi

HERE = Path(__file__).parent
ASSETS = HERE.parent.parent / 'game' / 'frontend' / 'assets'
TALL, FW, FH = 80, 60, 85      # 제일 큰 자세의 키, 칸 너비, 칸 높이
MAIN = {'det': 'det_v2', 'sua': 'sua', 'boss': 'boss_v2', 'sunja': 'sunja_v2', 'jiho': 'jiho_v2', 'jaekyung': 'jaekyung_v2', 'yeoreum': 'yeoreum', 'sodam': 'sodam'}
EXTRAS = ['guard', 'kim', 'owner', 'doyun', 'sera', 'mansu', 'hyesuk', 'eunchan', 'boksun']


def tidy(cell, keep_green):
    """초록 배경이 묻은 가장자리 점과, 몸에서 떨어진 부스러기를 지운다"""
    a = np.array(cell)
    for _ in range(2):
        al = a[..., 3] > 0
        inner = nd.binary_erosion(al, np.ones((3, 3)))
        r, g, b = (a[..., k].astype(int) for k in range(3))
        green = (g > r + 14) & (g > b + 14)
        if keep_green:           # 앞치마가 초록이라 둘레에 초록이 거의 없는 점만
            near = nd.uniform_filter((green & al).astype(float), 5) * 25
            green &= near <= 6
        a[al & ~inner & green, 3] = 0
    lab, n = nd.label(a[..., 3] > 0, np.ones((3, 3)))
    if n > 1:
        size = nd.sum(a[..., 3] > 0, lab, range(1, n + 1))
        for i, s in enumerate(size, 1):
            if s < 12:
                a[lab == i, 3] = 0
    a[a[..., 3] == 0] = 0
    return Image.fromarray(a)


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS
    extras.HI_H, extras.HI_FW, extras.HI_FH = TALL, FW, FH
    for cid in [*MAIN, *EXTRAS]:
        green = cid == 'sunja'
        if cid in MAIN:
            sheet = convert_hi(f'{MAIN[cid]}.png', th=TALL, fw=FW, fh=FH, keep_green=green)
        else:
            sheet = extras.stand_sheet(np.array(Image.open(HERE / 'sprites_ai' / f'{cid}_stand.png').convert('RGB')))
        for y in range(3):
            for x in range(3):
                box = (x * FW, y * FH, (x + 1) * FW, (y + 1) * FH)
                sheet.paste(tidy(sheet.crop(box), green), box[:2])
        p = out / f'spr_{cid}_fine.png'
        sheet.save(p)
        a = np.array(sheet)[..., 3]
        edge = [bool(a[:, x * FW].any() or a[:, (x + 1) * FW - 1].any()) for x in range(3)]
        print(p.name, sheet.size, '칸 옆이 잘림' if any(edge) else '')


if __name__ == '__main__':
    main()
