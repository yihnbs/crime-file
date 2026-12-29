"""기억 장면 (640×360). scenes/ 의 원본에서 ✦ 를 지우고 줄인다. python memories.py [저장 폴더] -> m1~m8, end_*.png

w_phone, w_end_visitor, w_end_bruise 는 이야기와 안 맞아 쓰지 않는다. 이름 끝에 2 가 붙은, 다시 그린 그림을 쓴다.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import wm
from extras_final import HERE, WM_STAND

W, H = 640, 360
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / 'game/frontend/assets/witness'
T = wm.template(HERE / 'out' / 'Gemini_Generated_Image_pr9cjipr9cjipr9c.png', *WM_STAND)


def clean(name):
    """✦ 를 지운 원본. 없으면 None"""
    p = HERE / 'scenes' / f'{name}.png'
    if not p.exists():
        return None
    a = np.array(Image.open(p).convert('RGB'))
    h, w = a.shape[:2]
    if (w, h) == (1344, 756):
        _, y, x = wm.locate(a, T, range(h - 160, h - 60), range(w - 160, w - 60)); a = wm.unblend(a, T, y, x).astype(np.uint8); print(name, '✦', y, x)
    return Image.fromarray(a)


def fit(im, box=None, few=True):
    """box(원본 좌표 x, y, 폭)를 16:9 로 잘라 640×360 으로. 색을 줄여 도트를 또렷하게"""
    w, h = im.size
    x, y, bw = box or (0, 0, w)
    im = im.crop((x, y, x + bw, y + round(bw * 9 / 16))).resize((W, H), Image.BOX if bw >= W else Image.NEAREST)
    return im.quantize(96, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB') if few else im


def rough(im, box, k=4):
    """크게 당겨 쓸 때: 도트 한 칸을 k 픽셀로 맞춘다"""
    x, y, bw = box
    s = im.crop((x, y, x + bw, y + round(bw * 9 / 16))).resize((W // k, H // k), Image.BOX).quantize(40, dither=Image.NONE).convert('RGB')
    return s.resize((W, H), Image.NEAREST)


def gloom(im):
    """핏기 없는 색으로. 누구 손인지, 무엇을 하는 손인지 한눈에 안 보이게"""
    a = np.array(im).astype(float); g = a.mean(axis=2, keepdims=True); a = (g * .62 + a * .38) * np.array([.74, .86, 1.0])
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    roof, fight, hold, hood = (clean(n) for n in ('w_roof', 'w_fight', 'w_hold', 'w_extra_hood'))
    cx, cy, cw = 0, 75, 1344                                              # 두건 그림은 위아래 까만 띠를 뺀다
    art = {
        'm1': fit(roof), 'm2': fit(fight), 'm7': fit(hold), 'm6': rough(hold, (330, 330, 360), 2), 'm3': gloom(rough(hold, (632, 296, 176), 4)),
        'm8a': fit(hood.crop((150, 78, 150 + 1066, 678))),
    }
    art['m5'] = fit(clean('w_button')); art['m8'] = fit(clean('w_shoe'), (330, 268, 800))
    art['m4'] = fit(clean('w_phone2'), (140, 60, 1064))                                                 # 휴대폰은 글자가 읽히게 당긴다
    art['end_visitor'] = fit(Image.open(HERE / 'scenes/w_end_visitor2.png').convert('RGB'), (0, 20, 1262))    # ✦ 는 잘라 낸다
    art['end_bruise'] = fit(Image.open(HERE / 'scenes/w_end_bruise2.png').convert('RGB'), (0, 126, 1120), few=False)   # 멍이 글 줄에 안 가리게 위로. 색을 줄이면 보라색이 죽는다
    for k, im in art.items():
        im.save(OUT / f'{k}.png')


if __name__ == '__main__':
    main()
