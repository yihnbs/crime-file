"""조연 3명(경비원·사장·김주임) 최종 도트.

- 전신: Gemini 3포즈(정면·옆(오른쪽)·뒤) 한 장 → 48×68 3×3 시트 (행: 아래/옆/위, 같은 포즈를 3칸에 복사)
- 초상화: interro/<id>.png 의 ✦ 워터마크를 지운 뒤 4표정 시트로
원본은 sprites_ai/orig, interro/orig 에 남긴다.
"""
import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import wm
from sprites_ai import key_mask, clean, despill, convert_bust, HI_H, HI_FW, HI_FH

HERE = Path(__file__).parent
ASSETS = HERE.parent.parent / 'game' / 'frontend' / 'assets'
DL = Path.home() / 'Downloads'
SRC = {'guard': 'Gemini_Generated_Image_pr9cjipr9cjipr9c.png',
       'owner': 'Gemini_Generated_Image_pr9cjipr9cjipr9c-2.png',
       'kim': 'Gemini_Generated_Image_pr9cjipr9cjipr9c-3.png'}
WM_STAND = (688, 1104)        # 1248×832 그림의 ✦ 왼쪽 위
WM_BUST = (880, 880)          # 1024×1024 초상화의 ✦ 왼쪽 위
POSES = ['down', 'side', 'up']


def stand_sheet(a):
    mask = key_mask(a)
    H, W = mask.shape
    cells = []
    for j in range(3):
        cm = mask[:, j * W // 3:(j + 1) * W // 3].copy()
        lab, n = nd.label(cm)
        big = np.argmax(nd.sum(cm, lab, range(1, n + 1))) + 1   # 가장 큰 덩어리 = 사람
        cm = lab == big
        ys, xs = np.where(cm)
        cells.append((a[:, j * W // 3:(j + 1) * W // 3], cm, ys.min(), ys.max() + 1, (xs.min() + xs.max() + 1) / 2))
    s = max(c[3] - c[2] for c in cells) / HI_H
    sheet = Image.new('RGBA', (HI_FW * 3, HI_FH * 3))
    for row, (ca, cm, y0, y1, cx) in enumerate(cells):
        yy = (y1 - (np.arange(HI_FH)[::-1] + 0.5) * s).astype(int)
        xx = (cx + (np.arange(HI_FW) - HI_FW / 2 + 0.5) * s).astype(int)
        out = np.zeros((HI_FH, HI_FW, 4), np.uint8)
        for r_, y in enumerate(yy):
            if y < 1 or y >= ca.shape[0] - 1:
                continue
            for c_, x in enumerate(xx):
                if x < 1 or x >= ca.shape[1] - 1:
                    continue
                mk = cm[y - 1:y + 2, x - 1:x + 2].reshape(-1)
                if mk.mean() < 0.5:
                    continue
                out[r_, c_, :3] = np.median(ca[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3)[mk], 0)
                out[r_, c_, 3] = 255
        out = Image.fromarray(clean(despill(out)))
        for col in range(3):
            sheet.paste(out, (col * HI_FW, row * HI_FH))
    return sheet


def main():
    T = wm.template(DL / SRC['guard'], *WM_STAND)
    (HERE / 'sprites_ai' / 'orig').mkdir(exist_ok=True)
    (HERE / 'interro' / 'orig').mkdir(exist_ok=True)
    for cid, name in SRC.items():
        # 전신
        raw = HERE / 'sprites_ai' / 'orig' / f'{cid}_stand.png'
        if not raw.exists():
            shutil.copy(DL / name, raw)
        a = wm.unblend(np.array(Image.open(raw).convert('RGB')), T, *WM_STAND).astype(np.uint8)
        Image.fromarray(a).save(HERE / 'sprites_ai' / f'{cid}_stand.png')
        stand_sheet(a).save(ASSETS / f'spr_{cid}_hi.png')
        # 초상화
        bo = HERE / 'interro' / 'orig' / f'{cid}.png'
        if not bo.exists():
            shutil.copy(HERE / 'interro' / f'{cid}.png', bo)
        b = wm.unblend(np.array(Image.open(bo).convert('RGB')), T, *WM_BUST).astype(np.uint8)
        Image.fromarray(b).save(HERE / 'interro' / f'{cid}.png')
        sheet, fw, fh = convert_bust(cid, s=2.25)
        sheet.save(ASSETS / f'bust_{cid}.png')
        print(cid, 'bust', fw, fh)


if __name__ == '__main__':
    main()
