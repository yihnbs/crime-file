"""걷는 캐릭터를 2.5등신, 키 88도트로 뽑는다 → spr_<id>_fine.png (칸 60×93, 3×3)

행 = 정면 · 옆(오른쪽) · 뒤, 열 = 선 자세 · 왼발 · 오른발.
또렷하게 만드는 순서
1. 원본의 색을 사람마다 스무 가지 남짓(COLORS)으로 먼저 묶는다. 세 방향과 걷는 칸이 같은 색표를 쓴다.
2. 한 도트 자리 안에서 제일 많은 색 하나를 고른다. 섞지 않으니 중간색이 안 생긴다. 진한 선은 조금 더 쳐줘서 안 끊긴다.
3. 외톨이 점을 둘레 색으로 정리하고, 바깥선을 한 도트 두께의 진한 색으로 잇는다.
4. 얼굴은 faces_tall.py (여섯 명은 faces_more.py) 에 손으로 찍어 둔 도트를 얹는다.

python sprites_tall.py <저장 폴더> [id …]
칸 크기를 바꾸면 steps.py 의 FW·FH, game/frontend/js/office3d/actors.js 의 CW·CH, js/scenes/OfficeScene.js 의 sprOf, css/ui.css 의 .ask-open 도 같이 바꾼다.
"""
import sys; sys.dont_write_bytecode = True
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.cluster.vq import kmeans2

sys.path.insert(0, str(Path(__file__).parent))
import steps
from sprites_ai import key_mask

SRC = Path(__file__).parent / 'sprites_ai'
FW, FH = steps.FW, steps.FH
TALL, HEADS, COLORS = 88, 2.5, 26           # 어른의 키(도트), 등신, 한 사람이 쓰는 색
SMALL = {'kid': 73}                         # 어른보다 작은 사람의 키
EXTRA = {'kid': ['f0e4a8'], 'sua': ['fcd8b4']}   # 넓은 색에 묻히는 색 (한결 잠옷의 별, 수아의 살색)
MAIN = {'det': 'det_v2', 'sua': 'sua', 'boss': 'boss_v2', 'sunja': 'sunja_v2', 'jiho': 'jiho_v2', 'jaekyung': 'jaekyung_v2', 'yeoreum': 'yeoreum', 'sodam': 'sodam'}   # 원본에 걷는 그림이 있는 사람
PINK = {'gapsu', 'jeongsik'}                # 옷이 초록이라 분홍 배경에 그린 사람. 색을 뒤집어 뽑고 되돌린다
# 원본에서 정수리부터 턱까지가 키의 얼마인가 (눈으로 잰 값)
CHIN = {'det': .535, 'sua': .46, 'boss': .50, 'sunja': .46, 'jiho': .53, 'jaekyung': .44, 'yeoreum': .525, 'sodam': .53,
        'guard': .46, 'owner': .46, 'kim': .46, 'doyun': .46, 'sera': .445, 'mansu': .46, 'hyesuk': .45, 'eunchan': .46, 'boksun': .45,
        'nurse': .48, 'kid': .46, 'cleaner': .46, 'clerk': .46, 'guardian': .48, 'jeongsik': .46, 'gapsu': .475, 'suncheol': .47, 'malsuk': .455, 'chunho': .301, 'tak': .395, 'rookie': .472}


M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]); WHITE = np.array([.9505, 1, 1.089])


def rgb2lab(c):
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92) @ M.T / WHITE; f = np.where(c > .008856, np.cbrt(c), 7.787 * c + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab2rgb(l):
    y = (l[..., 0] + 16) / 116; f = np.stack([y + l[..., 1] / 500, y, y - l[..., 2] / 200], -1); c = np.where(f > .2069, f ** 3, (f - 16 / 116) / 7.787) * WHITE @ np.linalg.inv(M).T; c = c.clip(0, 1)
    return np.where(c > .0031308, 1.055 * c ** (1 / 2.4) - .055, 12.92 * c).clip(0, 1)

CANE = [slice(0, 15), slice(41, 60), slice(45, 60)]   # 말숙의 지팡이가 있는 자리 (정면 · 옆 · 뒤)


def load(cid):
    """원본에서 [행][열] 칸을 꺼낸다 → (그림, 사람 자리, 위, 아래, 가운데). 배경이 번진 가장자리는 바로 안쪽 색으로 바꿔 둔다"""
    a = np.array(Image.open(SRC / (f'{MAIN[cid]}.png' if cid in MAIN else f'{cid}_stand.png')).convert('RGB'))
    if cid in PINK: a = 255 - a
    H, W = a.shape[:2]; rows = [0, 2, 1] if cid in MAIN else [0]; out = []
    for r in rows:
        for j in range(3):
            c = a[r * H // len(rows):(r + 1) * H // len(rows), j * W // 3:(j + 1) * W // 3]; m = key_mask(c)
            lab, n = nd.label(m); m = lab == np.argmax(nd.sum(m, lab, range(1, n + 1))) + 1
            core = nd.binary_erosion(m, iterations=3 if m.any(1).sum() > 500 else 1); near = nd.distance_transform_edt(~core, return_indices=True)[1]
            c = c[near[0], near[1]]; ys, xs = np.where(m)
            out.append((255 - c if cid in PINK else c, m, ys.min(), ys.max() + 1, (np.percentile(xs, 1) + np.percentile(xs, 99)) / 2 if cid in MAIN else (xs.min() + xs.max() + 1) / 2))
    return [out[:3], out[3:6], out[6:]] if cid in MAIN else [[o] for o in out]


def palette(rows):
    """이 사람의 색표 (Lab). 넓은 옷에 색을 다 뺏기지 않게 드문 색을 더 쳐준다"""
    px = np.concatenate([c[0][c[1]][::7] for row in rows for c in row]); lab = rgb2lab(px[None] / 255.)[0]
    key = np.round(lab / 6).astype(int); _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True); w = cnt[inv.ravel()] ** -.45
    lab = lab[np.random.default_rng(3).choice(len(lab), 30000, p=w / w.sum())]; return kmeans2(lab, COLORS, iter=40, minit='++', seed=3)[0]


def add(pal, cid):
    """EXTRA 의 색을 넣는다. 서로 제일 비슷한 두 색 가운데 하나를 내준다"""
    for h in EXTRA.get(cid, []):
        d = np.linalg.norm(pal[:, None] - pal[None], axis=2) + np.eye(COLORS) * 999; pal[np.unravel_index(d.argmin(), d.shape)[0]] = rgb2lab(np.array([*bytes.fromhex(h)])[None, None] / 255.)[0, 0]


def index(c, pal):
    lab = rgb2lab(c / 255.); return ((lab[:, :, None] - pal[None, None]) ** 2).sum(-1).argmin(-1).astype(np.uint8)


def pick(ix, m, y1, H, cx, tall, chin, dark):
    """한 칸을 뽑는다 → 색 번호(-1 은 빈 자리). H: 선 자세의 키(원본 점)"""
    s = H / tall; hr = tall / HEADS; k = hr / (chin * tall); wide = 1 / max(1, (k + 2) / 3); o = np.full((FH, FW), -1)
    edge = lambda q: y1 - H + np.where(q < hr, q / hr * chin, chin + (q - hr) / (tall - hr) * (1 - chin)) * H
    for i in range(FH):
        q = i - (FH - tall); t = np.clip((q + .5 - hr + 3) / 6, 0, 1); t = t * t * (3 - 2 * t); kx = s * ((1 - t) / k + t * wide); a, b = int(round(float(edge(q)))), int(round(float(edge(q + 1)))); a, b = max(0, a), min(m.shape[0], max(b, a + 1))
        if b <= 0 or a >= b: continue
        for j in range(FW):
            u, v = int(round(cx + (j - FW / 2) * kx)), int(round(cx + (j + 1 - FW / 2) * kx)); u, v = max(0, u), min(m.shape[1], v)
            if u >= v: continue
            on = m[a:b, u:v]
            if on.mean() < .5: continue
            n = np.bincount(ix[a:b, u:v][on], minlength=COLORS).astype(float); n[dark] *= 1.45; o[i, j] = n.argmax()
    return o


def neat(o, pal):
    """떨어진 부스러기를 버리고, 혼자 튀는 점을 둘레에서 제일 많은 색으로 바꾼다 (비슷한 색일 때만. 단추나 눈빛은 남는다)"""
    lab, n = nd.label(o >= 0, np.ones((3, 3)))
    for i, s in enumerate(nd.sum(o >= 0, lab, range(1, n + 1)), 1):
        if s < 14: o[lab == i] = -1
    for _ in range(2):
        p = o.copy()
        for y, x in np.argwhere(o >= 0):
            box = p[max(0, y - 1):y + 2, max(0, x - 1):x + 2].ravel(); box = box[box >= 0]
            if (box == p[y, x]).sum() > 1: continue
            c = np.bincount(box, minlength=COLORS).argmax()
            if np.linalg.norm(pal[c] - pal[p[y, x]]) < 24: o[y, x] = c
    return o


def outline(o, pal):
    """바깥선: 둘레 한 도트를 그 자리 색에 어울리는 진한 색으로 잇는다"""
    al = o >= 0; ring = al & ~nd.binary_erosion(al, nd.generate_binary_structure(2, 1), border_value=0); L = pal[:, 0]; ink = np.argsort(L)[:5]; ink = ink[L[ink] < 34] if (L[ink] < 34).any() else ink[:1]
    for y, x in np.argwhere(ring):
        c = pal[o[y, x]]
        if c[0] > 30: o[y, x] = ink[((pal[ink][:, 1:] - c[1:] * .5) ** 2).sum(1).argmin()]
    return o


def ribs(out):
    """세라의 스웨터가 접힌 그늘이 띠처럼 보이지 않게, 그늘 안에도 골을 잇는다"""
    dark, light, mid = ([0xce, 0xaf, 0x92], [0xf7, 0xe9, 0xd1], [0xe5, 0xce, 0xb0])
    for r in (0, 1):
        for col in range(3):
            c = out[r * FH:(r + 1) * FH, col * FW:(col + 1) * FW]; ref = (np.abs(c[60, :, :3].astype(int) - light).sum(1) < 9)
            for y in range(54, 59): c[y, ref & (np.abs(c[y, :, :3].astype(int) - dark).sum(1) < 9), :3] = mid


def cane(out):
    """걷는 칸에서 다리를 옮기다 지운 말숙의 지팡이를 선 자세의 것으로 되돌린다"""
    for row, sl in enumerate(CANE):
        y = slice((row + 1) * FH - 24, (row + 1) * FH)
        for col in (1, 2):
            to = out[y, col * FW + sl.start:col * FW + sl.stop]; stick = out[y, sl]; to[stick[..., 3] > 0] = stick[stick[..., 3] > 0]


def sheet(cid, faces=True):
    rows = load(cid); tall = SMALL.get(cid, TALL); chin = CHIN[cid]; pal = palette(rows)
    if cid != 'sunja' and cid not in PINK: pal[(pal[:, 1] < -2) & ((pal[:, 2] > 3) | (pal[:, 0] < 30)), 1:] = 1, -4                       # 배경에서 번진 초록 (옷이 초록인 사람만 빼고)
    add(pal, cid); rgb = (lab2rgb(pal[None])[0] * 255).round().astype(np.uint8); dark = pal[:, 0] < 30
    sh = np.full((FH * 3, FW * 3), -1)
    for r, cells in enumerate(rows):
        H = cells[0][3] - cells[0][2]; cx = cells[0][4]
        for col in range(3):
            if col and len(cells) == 1: o = base
            else: c, m, _, y1, _ = cells[col]; o = outline(neat(pick(index(c, pal), m, y1, H, cx, tall, chin, dark), pal), pal)
            if col == 0: base = o
            sh[r * FH:(r + 1) * FH, col * FW:(col + 1) * FW] = o
    out = np.zeros((*sh.shape, 4), np.uint8); out[sh >= 0, :3] = rgb[sh[sh >= 0]]; out[sh >= 0, 3] = 255
    if faces:
        if cid == 'sera': ribs(out)
        import faces_tall; faces_tall.stamp(out, cid)
    if cid not in MAIN: out = np.array(steps.sheet(Image.fromarray(out), cid))
    if cid == 'malsuk': cane(out)
    if faces: import faces_more; faces_more.tan(out, cid)
    return Image.fromarray(out)


if __name__ == '__main__':
    out = Path(sys.argv[1])
    for cid in sys.argv[2:] or [c for c in CHIN if c not in ('chunho', 'tak')]:
        im = sheet(cid); im.save(out / f'spr_{cid}_fine.png'); a = np.array(im); al = a[..., 3] > 0; print(cid, '색', len(np.unique(a[al][:, :3], axis=0)), '칸 가장자리에 닿음' if any(al[:, x * FW].any() or al[:, (x + 1) * FW - 1].any() for x in range(3)) else '')
