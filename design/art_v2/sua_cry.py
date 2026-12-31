"""수아가 우는 표정 네 칸을 bust_sua.png 끝에 붙인다: [눈물 고임, 한 줄기, 두 뺨, 무너짐]. 여러 번 돌려도 같다.

입력: 초록 배경의 2×2 그림. 처음 네 칸과 같은 크기로 줄이고, 몸이 꼭 겹치는 자리를 찾아 맞춘다.
실행: python design/art_v2/sua_cry.py <그림>   (저장소 맨 위에서)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SHEET = Path(__file__).parents[2] / "game/frontend/assets/bust_sua.png"
W, H = 169, 200


def dots(cell: np.ndarray, step: float, dy: float, dx: float) -> np.ndarray:
    """step 칸마다 가운데 색 하나. 초록은 비운다"""
    out = np.zeros((H, W, 4), np.uint8)
    for r in range(H):
        for c in range(W):
            y, x = int(dy + (r + .5) * step), int(dx + (c + .5) * step)
            if not (12 < y < cell.shape[0] - 12 and 12 < x < cell.shape[1] - 12):
                continue
            p = cell[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3).astype(int)
            p = p[~((p[:, 1] > p[:, 0] + 35) & (p[:, 1] > p[:, 2] + 35) & (p[:, 1] > 150))]
            if len(p) > 4:
                out[r, c, :3], out[r, c, 3] = np.median(p, 0), 255
    # 가장자리에 남은 초록 물
    al = out[..., 3] > 0
    r, g, b = (out[..., k].astype(int) for k in range(3))
    edge = al & ~(np.roll(al, 1, 0) & np.roll(al, -1, 0) & np.roll(al, 1, 1) & np.roll(al, -1, 1))
    out[edge & (g > r + 12) & (g > b + 12), 3] = 0
    al = out[..., 3] > 0
    out[al & (g > r + 6) & (g > b + 6), :3] = (30, 25, 35)            # 머리카락 틈에 낀 초록은 테두리 색으로
    return out


def main(src: str) -> None:
    sheet = Image.open(SHEET).convert("RGBA").crop((0, 0, 4 * W, H))
    base = np.array(sheet.crop((0, 0, W, H))).astype(int)
    a = np.array(Image.open(src).convert("RGB"))
    n = a.shape[0] // 2
    ys, xs = np.mgrid[0:H:3, 0:W:3]
    away = (ys < 55) | (ys > 108)                                    # 얼굴 말고 머리와 몸으로 맞춘다
    away &= base[ys, xs, 3] > 0
    ys, xs = ys[away], xs[away]
    out = Image.new("RGBA", (8 * W, H))
    out.paste(sheet, (0, 0))
    for k in range(4):
        cell = a[k // 2 * n:(k // 2 + 1) * n, k % 2 * n:(k % 2 + 1) * n]
        best = None
        for step in np.arange(4.30, 4.50, .02):
            for dy in range(75, 125, 2):
                for dx in range(100, 160, 2):
                    y = np.clip((dy + (ys + .5) * step).astype(int), 0, n - 1)
                    x = np.clip((dx + (xs + .5) * step).astype(int), 0, n - 1)
                    e = np.minimum(np.abs(cell[y, x].astype(int) - base[ys, xs, :3]).sum(1), 200).mean()
                    if best is None or e < best[0]:
                        best = (e, step, dy, dx)
        print(k, best)
        out.paste(Image.fromarray(dots(cell, *best[1:])), ((4 + k) * W, 0))
    out.save(SHEET, optimize=True)


if __name__ == "__main__":
    main(sys.argv[1])
