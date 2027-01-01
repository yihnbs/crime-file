"""새로 그린 전신 그림(정면 · 옆 · 뒤 한 장)을 걷는 칸으로 뽑는다 → spr_<id>_fine.png (칸 60×93, 3×3)

원본이 처음부터 2.5등신이라 머리를 늘리지 않는다. 키만 88도트(TALL)로 줄이고, 얼굴도 원본의 도트를 그대로 쓴다.
배경은 초록이나 자홍. 오른쪽 아래의 별 표시는 사람에게 안 붙어 있으니, 제일 큰 덩어리(사람)만 남기면 같이 빠진다.
걷는 칸은 steps.py 가 다리만 옮겨서 만든다.

python sprites_new.py small <받은 폴더>          원본을 줄여 sprites_new/ 에 둔다 (한 번만)
python sprites_new.py <저장 폴더> [id …]
"""
import sys; sys.dont_write_bytecode = True
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).parent))
import sprites_tall as T
import steps

SRC = Path(__file__).parent / 'sprites_new'
T.COLORS = 48                                              # 얼굴의 작은 색까지 남게 넉넉히
T.EXTRA = {'rookie': ['d8ac3e'], 'chunho': ['9a8440'], 'boss': ['b9bac4', 'd0a030'], 'guard': ['d8ac3e'], 'sodam': ['e8b030']}   # 넓은 색에 묻히는 색 (넥타이 · 안경 · 흰 가닥과 배지 · 해바라기)
FACE, LINE, STEP = (12, 36), .4, {'chunho': 15}            # 얼굴이 있는 줄 · 한 도트에서 진한 선이 이만큼이면 선으로 · 선으로 볼 밝기 차이 (따로 없으면 28)
HAIR = {'sua', 'sunja'}                                    # 정면 머리색만 다르게 그려진 사람. 옆모습의 색에 맞춘다
STRAIGHT = 1 / T.HEADS                                     # 턱의 자리. 이 값이면 머리와 몸을 같은 배율로 줄인다


def backdrop(a):
    r, g, b = (a[..., i].astype(int) for i in range(3))
    return (g > r + 60) & (g > b + 60) & (g > 130) if a[4, 4, 1] > 128 else (r > g + 80) & (b > g + 80) & (r > 130) & (b > 130)


def load(cid):
    """[(그림, 사람 자리, 위, 아래, 가운데)] 정면 · 옆 · 뒤"""
    a = np.array(Image.open(SRC / f'{cid}.webp').convert('RGB')); m = ~backdrop(a); W = a.shape[1]; lab, _ = nd.label(m, np.ones((3, 3))); out = []
    for j in range(3):
        area = np.bincount(lab[:, j * W // 3:(j + 1) * W // 3].ravel()); area[0] = 0; me = lab == area.argmax()
        near = nd.distance_transform_edt(~nd.binary_erosion(me, iterations=2), return_indices=True)[1]; c = a[near[0], near[1]]      # 배경이 번진 가장자리는 바로 안쪽 색으로
        ys, xs = np.where(me); head = np.where(me[ys.min():ys.min() + int((ys.max() - ys.min()) * .38)].any(0))[0]
        x0, x1 = max(0, xs.min() - 4), xs.max() + 5; out.append((c[:, x0:x1], me[:, x0:x1], ys.min(), ys.max() + 1, (head.min() + head.max() + 1) / 2 - x0))
    return out


def same_hair(cells):
    top = lambda c: T.rgb2lab(c[0] / 255.); a, b = top(cells[0]), top(cells[1])
    mid = lambda lab, c: np.median(lab[c[2] + 40:c[2] + 90, int(c[4]) - 60:int(c[4]) + 60].reshape(-1, 3), 0); m0, m1 = mid(a, cells[0]), mid(b, cells[1])
    near = np.clip((66 - a[..., 0]) / 10, 0, 1) if m0[0] < 50 else np.clip((11 - np.hypot(a[..., 1], a[..., 2])) / 4, 0, 1); near[cells[0][2] + int((cells[0][3] - cells[0][2]) * .4):] = 0; a += near[..., None] * (m1 - m0)
    cells[0] = ((T.lab2rgb(a) * 255).round().astype(np.uint8), *cells[0][1:])


def lines(o, ix, m, y1, H, cx, L, step):
    """얼굴에서 눈매, 입, 안경테처럼 가는 선을 살린다"""
    s = H / T.TALL; at = lambda v: int(round(v))
    for q in range(*FACE):
        for j in range(T.FW):
            i = q + T.FH - T.TALL; u = max(0, at(cx + (j - T.FW / 2) * s)); box = np.s_[at(y1 - H + q * s):at(y1 - H + (q + 1) * s), u:max(u, at(cx + (j + 1 - T.FW / 2) * s))]; t = ix[box][m[box]]
            if o[i, j] >= 0 and len(t) and (d := L[t] < L[o[i, j]] - step).mean() >= LINE: o[i, j] = np.bincount(t[d]).argmax()
    return o


def sheet(cid):
    cells = load(cid)
    if cid in HAIR: same_hair(cells)
    pal = T.palette([[c] for c in cells]); T.add(pal, cid); rgb = (T.lab2rgb(pal[None])[0] * 255).round().astype(np.uint8); dark = pal[:, 0] < 30
    out = np.zeros((T.FH * 3, T.FW * 3, 4), np.uint8)
    for r, (c, m, y0, y1, cx) in enumerate(cells):
        ix = T.index(c, pal); o = lines(T.pick(ix, m, y1, y1 - y0, cx, T.TALL, STRAIGHT, dark), ix, m, y1, y1 - y0, cx, pal[:, 0], STEP.get(cid, 28)); o = T.outline(T.neat(o, pal), pal); cell = out[r * T.FH:(r + 1) * T.FH, :T.FW]; cell[o >= 0, :3] = rgb[o[o >= 0]]; cell[o >= 0, 3] = 255
    out = np.array(steps.sheet(Image.fromarray(out), cid))
    if cid == 'malsuk': T.cane(out)
    return Image.fromarray(out)


if __name__ == '__main__':
    if sys.argv[1] == 'small':
        SRC.mkdir(exist_ok=True)
        for f in sorted(Path(sys.argv[2]).glob('*.png')):
            if not f.stem.endswith('_face'): im = Image.open(f).convert('RGB'); im.resize((im.width // 2, im.height // 2), Image.NEAREST).save(SRC / f'{f.stem}.webp', quality=96, method=6)   # 색 수를 줄이면 넥타이 같은 작은 색이 사라진다
    else:
        for cid in sys.argv[2:] or sorted(f.stem for f in SRC.glob('*.webp')):
            im = sheet(cid); im.save(Path(sys.argv[1]) / f'spr_{cid}_fine.png'); al = np.array(im)[..., 3] > 0; print(cid, *('가장자리에 닿음' for x in range(3) if al[:, x * T.FW].any() or al[:, (x + 1) * T.FW - 1].any()))
