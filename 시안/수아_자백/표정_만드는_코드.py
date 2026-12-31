"""수아가 우는 표정(다섯째 칸)을 만들어 bust_sua.png 끝에 붙인다. 여러 번 돌려도 같다.

우는 초상화(portraits/sua_sad.png)의 눈, 눈물, 입을 도트 얼굴의 눈과 입 자리에 맞춰 줄이고, 살색을 맞춰 옮긴다.
실행: python design/art_v2/sua_cry.py   (game 폴더에서)
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ART = Path(__file__).parents[2] / "frontend/assets"
W, H = 169, 200
K = 39 / 89                         # 두 눈 사이: 도트 39칸, 초상화 89칸
EYE_P, EYE_B = (255, 211), (85, 67)      # 두 눈의 한가운데


def cry(sheet: Image.Image) -> Image.Image:
    base = np.array(sheet.crop((2 * W, 0, 3 * W, H))).astype(float)
    face = Image.open(ART / "portraits/sua_sad.png").convert("RGB")
    x0, y0 = EYE_P[0] - EYE_B[0] / K, EYE_P[1] - EYE_B[1] / K
    small = np.array(face.resize((W, H), Image.Resampling.BOX, box=(x0, y0, x0 + W / K, min(512, y0 + H / K)))).astype(float)

    # 얼굴 안쪽: 코에서 이어지는 살색에, 눈과 입 자리를 메운 것
    skin = (base[..., 0] > 205) & (base[..., 1] > 145) & (base[..., 2] > 115)
    skin[104:] = skin[:58] = False
    lab, _ = ndimage.label(skin)
    inside = lab == lab[80, 85]
    inside[60:74, 54:76] = inside[60:74, 94:116] = True
    inside = ndimage.binary_fill_holes(inside)
    # 옮길 것도 얼굴 안쪽이어야 한다 (머리카락과 턱선은 도트 얼굴의 것을 쓴다)
    dark = small.sum(2) < 330
    lab, n = ndimage.label(dark)
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if ys.min() < 57 or xs.min() < 50 or xs.max() > 120 or ys.max() > 103:
            inside &= ~ndimage.binary_dilation(lab == i)

    shift = np.median(base[84:90, 78:92].reshape(-1, 4)[:, :3], 0) - np.median(small[84:90, 74:80].reshape(-1, 3), 0)
    lum = small.mean(2, keepdims=True)
    pale = (small.max(2, keepdims=True) - small.min(2, keepdims=True) < 26) & (lum > 170)      # 눈물과 흰자는 희게 남긴다
    small += np.where(pale, 8, shift * lum / 220)
    small = np.clip((small - 215) * 1.12 + 215, 0, 255)            # 줄이면서 흐려진 것을 또렷하게
    out = base.copy()
    out[inside, :3] = np.round(small[inside] / 6) * 6
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"), "RGBA")


if __name__ == "__main__":
    sheet = Image.open(ART / "bust_sua.png").convert("RGBA")
    out = Image.new("RGBA", (5 * W, H))
    out.paste(sheet.crop((0, 0, 4 * W, H)), (0, 0))
    out.paste(cry(sheet), (4 * W, 0))
    out.save(ART / "bust_sua.png", optimize=True)
