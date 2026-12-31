"""받은 전신 그림의 도트를 하나씩 그대로 옮긴다 → spr_<id>_fine.png (칸 60×93, 3×3)

그림의 도트 한 개가 16×16 이다 (2496×1664 = 156×104 도트). 줄이거나 섞지 않고 칸마다 가운데 색 하나를 읽으니 눈빛 같은 한 도트도 안 없어진다.
도트 크기가 16 이 아닌 그림은 여기서 못 쓴다. 다시 뽑는다.

python sprites_grid.py <받은 폴더> <저장 폴더> [id …]
"""
import sys; sys.dont_write_bytecode = True
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).parent))
import sprites_tall as T
import steps
from sprites_new import backdrop

DOT = 16
# 눈빛이 없거나 한쪽만 다른 사람을 두 눈 똑같이 고친다: (줄, 흰 점, 눈동자 색으로 칠할 점)
EYES = {'guard': [(26, (24, 35), ())], 'doyun': [(29, (24, 35), ())], 'eunchan': [(27, (24, 35), ())], 'yeoreum': [(29, (25, 36), ())], 'kim': [(27, (23, 34), ())],
        'boksun': [(27, (24, 35), ())], 'chunho': [(23, (25, 35), ())], 'jiho': [(27, (24, 35), (23, 25, 34, 36))], 'rookie': [(28, (24, 35), (23, 25, 34, 36))],
        'owner': [(26, (24, 35), (23, 25, 34, 36))], 'sodam': [(26, (24, 35), (23, 25, 34, 36))], 'tak': [(25, (24, 34), (25, 33, 35))]}


def phase(a, x0, x1):
    """이 사람의 도트 칸이 시작하는 자리 (가로, 세로)와 경계가 그 칸에 맞는 비율. 세 사람이 따로 어긋나 있어서 한 사람씩 잰다"""
    b = a[:, x0:x1].astype(int); out = []; fit = []
    for ax in (1, 0):
        e = (np.abs(np.diff(b, axis=ax)).sum(2) > 60).sum(1 - ax).astype(float); s = [e[k::DOT].sum() + e[(k - 1) % DOT::DOT].sum() * .5 + e[(k + 1) % DOT::DOT].sum() * .5 for k in range(DOT)]
        k = int(np.argmax(s)); out.append((k + 1) % DOT); fit.append(sum(e[(k + d) % DOT::DOT].sum() for d in (-1, 0, 1)) / max(1, e.sum()))
    return out[0], out[1], min(fit)


def dots(a):
    h, w = a.shape[0] // DOT, a.shape[1] // DOT; b = a[:h * DOT, :w * DOT].reshape(h, DOT, w, DOT, 3).transpose(0, 2, 1, 3, 4)
    c = np.median(b[:, :, 4:12, 4:12].reshape(h, w, -1, 3), 2)
    ink = b[:, :, 2:14, 2:14].reshape(h, w, -1, 3); lit = ink.min(3) > 170; half = (c.max(2) < 90) & (lit.mean(2) > .3)      # 반 칸만 찍힌 눈빛도 한 도트로
    for y, x in zip(*np.where(half)): c[y, x] = np.median(ink[y, x][lit[y, x]], 0)
    return c.round().astype(np.uint8)


def calm(c, m, near=5):
    """눈에 안 띄게 다른 색을 하나로 (많이 쓴 색부터)"""
    cols, inv, n = np.unique(c[m], axis=0, return_inverse=True, return_counts=True); lab = T.rgb2lab(cols[None] / 255.)[0]; to = np.full(len(cols), -1); keep = []
    for i in np.argsort(-n):
        d = [np.linalg.norm(lab[i] - lab[k]) for k in keep]
        if d and min(d) < near: to[i] = keep[int(np.argmin(d))]
        else: keep.append(i); to[i] = i
    c = c.copy(); c[m] = cols[to[inv.ravel()]]; return c


def sheet(path, cid):
    a = np.array(Image.open(path).convert('RGB')); W = a.shape[1] // 3; out = np.zeros((T.FH * 3, T.FW * 3, 4), np.uint8); lab, _ = nd.label(~backdrop(a), np.ones((3, 3))); tall, fit, c3, m3 = [], [], [], []
    for j in range(3):
        area = np.bincount(lab[:, j * W:(j + 1) * W].ravel()); area[0] = 0; ys, xs = np.where(lab == area.argmax()); px, py, f = phase(np.where((lab == area.argmax())[..., None], a, 0), 0, a.shape[1]); fit.append(f)
        x0 = (max(0, xs.min() - DOT) - px) // DOT * DOT + px; x0 += DOT * (x0 < 0); y0 = (max(0, ys.min() - DOT) - py) // DOT * DOT + py; y0 += DOT * (y0 < 0); cut = a[y0:ys.max() + DOT * 2, x0:xs.max() + DOT * 2]
        c = dots(cut); m = ~backdrop(c); l2, _ = nd.label(m, np.ones((3, 3))); n = np.bincount(l2.ravel()); n[0] = 0; c3.append(c); m3.append(l2 == n.argmax())
    flat = calm(np.concatenate([c.reshape(-1, 3) for c in c3])[None], np.concatenate([m.ravel() for m in m3])[None])[0]; at = 0
    for r, (c, m) in enumerate(zip(c3, m3)):
        c = flat[at:at + m.size].reshape(c.shape); at += m.size; ys, xs = np.where(m); y0, y1 = ys.min(), ys.max() + 1; tall.append(int(y1 - y0)); assert y1 - y0 <= T.FH, (cid, '키', y1 - y0)
        top = np.where(m[y0:y0 + int((y1 - y0) * .38)].any(0))[0]; x0 = int(round((top.min() + top.max() + 1) / 2 - T.FW / 2)); lost = 0
        for y, x in zip(ys, xs):
            if 0 <= x - x0 < T.FW: out[r * T.FH + T.FH - (y1 - y), x - x0] = (*c[y, x], 255)
            else: lost += 1
        if lost: print('  넓어서 잘림', cid, r, lost)
    for y, light, dark in EYES.get(cid, ()):
        ink = out[y - 1, 24].copy()                 # 바로 위 속눈썹 색
        for x in dark: out[y, x] = ink
        for x in light: out[y, x] = (252, 252, 252, 255)
    print(cid, '키', tall, '칸 맞음', *('%.2f' % f for f in fit), '' if min(fit) > .8 else '  ← 도트 크기가 달라 다시 뽑아야 함'); return steps.sheet(Image.fromarray(out), cid)


if __name__ == '__main__':
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    for cid in sys.argv[3:] or sorted(f.stem for f in src.glob('*.png')): sheet(src / f'{cid}.png', cid).save(dst / f'spr_{cid}_fine.png')
