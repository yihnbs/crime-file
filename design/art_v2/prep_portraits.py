"""portraits_ai/ 원본(1024, 단색 회색 배경) -> portraits_game/<id>.png (512, 투명 배경).
- 배경 제거: 테두리와 이어진 회색 영역만 지움
- 오른쪽 아래 반짝이 워터마크: 주변 색(중앙값)으로 메꿈
- 형사는 얼굴이 크게 잡혀 있어 다른 인물과 머리 위치가 맞도록 축소
python3 prep_portraits.py
"""
import os
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, DST = os.path.join(HERE, 'portraits_ai'), os.path.join(HERE, 'portraits_game')
os.makedirs(DST, exist_ok=True)

MAP = {'baek_basic': 'sua_normal', 'baek_cold': 'sua_cold', 'baek_nervous': 'sua_nervous', 'baek_sad': 'sua_sad',
       'detective_basic': 'det_normal', 'detective_sharp': 'det_sharp', 'detective_surprised': 'det_surprise',
       'detective_thinking': 'det_think',
       'kang_smile': 'boss_normal', 'kang_forced': 'boss_sweat', 'kang_anger': 'boss_angry',
       'moon_apathetic': 'jiho_normal', 'moon_irritated': 'jiho_annoyed', 'moon_panicked': 'jiho_sweat',
       'oh_warm': 'sunja_normal', 'oh_anxious': 'sunja_worried', 'oh_tears': 'sunja_sad',
       'yoon_calm': 'jaegyeong_normal'}


def remove_watermark(a):
    """Sparkle sits in the bottom-right ~150px. Replace pixels clearly lighter than their surroundings."""
    y0, x0 = a.shape[0] - 160, a.shape[1] - 160
    reg = a[y0:, x0:].astype(np.float32)
    med = np.stack([ndimage.median_filter(reg[:, :, k], size=61) for k in range(3)], 2)
    lum, mlum = reg.mean(2), med.mean(2)
    sat = reg.max(2) - reg.min(2)
    m = (lum - mlum > 4) & (sat < 40)
    m = ndimage.binary_opening(m, iterations=1)
    m = ndimage.binary_dilation(m, iterations=6)
    reg[m] = med[m]
    a[y0:, x0:] = reg.astype(a.dtype)
    return a


def cutout(a):
    bgc = np.median(np.concatenate([a[:8].reshape(-1, 3), a[:, :8].reshape(-1, 3)]), 0)
    diff = np.abs(a.astype(np.int16) - bgc).max(2)
    sat = a.max(2).astype(np.int16) - a.min(2)
    lab, _ = ndimage.label((diff < 16) & (sat < 14))
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = ndimage.binary_opening(np.isin(lab, list(border)), iterations=1)
    fg = ndimage.binary_fill_holes(~bg)
    lab2, n = ndimage.label(fg)
    if n > 1:
        fg = lab2 == (np.argmax(ndimage.sum(fg, lab2, range(1, n + 1))) + 1)
    return fg


def main():
    out, tops = {}, {}
    for src, dst in MAP.items():
        a = np.array(Image.open(os.path.join(SRC, src + '.png')).convert('RGB'))
        fg = cutout(a)
        a = remove_watermark(a)
        fg = ndimage.binary_erosion(fg, iterations=1)
        alpha = Image.fromarray((fg * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))
        im = Image.fromarray(a).convert('RGBA'); im.putalpha(alpha)
        out[dst], tops[dst] = im, int(np.where(fg.any(1))[0].min())
    T = int(np.median([v for k, v in tops.items() if not k.startswith('det')]))
    for dst, im in out.items():
        if dst.startswith('det'):
            s = (1024 - T) / (1024 - tops[dst])
            small = im.resize((round(1024 * s), round(1024 * s)), Image.LANCZOS)
            im = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
            im.paste(small, ((1024 - small.width) // 2, 1024 - small.height), small)
        im.resize((512, 512), Image.LANCZOS).save(os.path.join(DST, dst + '.png'))
    print('ok', len(out))


if __name__ == '__main__':
    main()
