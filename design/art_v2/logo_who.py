"""받은 로고 그림(logo_who_src.png)을 첫 화면의 로고 두 장으로 만든다: 전등이 켜진 것과 꺼진 것.

도트 한 칸을 화면의 두 칸으로 옮긴다. 배경은 비우고, 불빛의 점은 옅게 남긴다.
실행: python design/art_v2/logo_who.py   (저장소 맨 위에서)
"""
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent
OUT = HERE.parents[1] / "game/frontend/assets/home"
STEP, DOT = 4.35, 2
SIZE, AT = (390, 228), (34, -10)                 # 첫 화면이 쓰는 그림의 크기와 그 안의 자리 (js/ui/home.js 의 LOGO)
BG = np.array([5, 6, 28])
NAME, LAMP = 185, 118                            # 원본에서 글자가 시작하는 줄, 전등이 끝나는 줄


def main() -> None:
    a = np.array(Image.open(HERE / "logo_who_src.png").convert("RGB")).astype(int)
    h, w = int(a.shape[0] / STEP), int(a.shape[1] / STEP)
    on, off = np.zeros((h, w, 4), np.uint8), np.zeros((h, w, 4), np.uint8)
    for r in range(h):
        for c in range(w):
            y, x = int((r + .5) * STEP), int((c + .5) * STEP)
            p = np.median(a[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3), 0)
            d, lum = np.abs(p - BG).max(), p.mean()
            lamp = y < LAMP and d > 14
            if lamp or (y > NAME and lum > 62):                              # 전등과 글자
                on[r, c] = (*p, 255)
                if lamp:
                    q = (30, 40, 58) if lum < 60 else (52, 64, 84) if lum < 120 else (78, 92, 110)
                elif p[0] > p[1] * 1.7:
                    q = np.array([122, 46, 52]) * (.72 + .28 * (y < 390))
                else:
                    q = np.array([92, 102, 116]) * np.clip(lum / 215, .62, 1)
                off[r, c] = (*np.array(q).astype(int), 255)
            elif d > 5 and y < 260:                                          # 불빛
                on[r, c] = (255, 214, 150, min(150, int(d * 1.5)))
    for name, s in (("logo", on), ("logo_off", off)):
        im = Image.new("RGBA", SIZE)
        im.paste(Image.fromarray(s).resize((w * DOT, h * DOT), Image.Resampling.NEAREST), AT)
        im.save(OUT / f"{name}.png", optimize=True)


if __name__ == "__main__":
    main()
