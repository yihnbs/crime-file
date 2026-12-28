"""Gemini ✦ 워터마크 지우기.

✦는 흰색을 일정 투명도로 덧칠한 것이라 (obs = orig*(1-a) + 255*a),
초록 배경 위에 찍힌 것에서 a 모양(48×48 템플릿)을 뽑아 그 반대로 계산하면 원래 색이 나온다.
"""
import numpy as np
from PIL import Image
from scipy import ndimage as nd

BG_R = 3.0
N = 48


def template(path, y0, x0):
    """초록 배경 위 ✦(왼쪽 위 y0,x0, 48×48)에서 알파를 뽑는다. 깨끗한 오른쪽 위 1/4을 네 방향으로 뒤집어 채운다."""
    a = np.array(Image.open(path).convert('RGB')).astype(float)
    win = a[y0:y0 + N, x0:x0 + N]
    al = np.clip((win[..., 0] - BG_R) / (255 - BG_R), 0, 1)
    h = N // 2
    q = al[:h, h:]
    top = np.hstack([q[:, ::-1], q])
    return np.vstack([top, top[::-1]])


def unblend(a, T, y0, x0):
    a = a.astype(float).copy()
    t = T[..., None]
    sub = a[y0:y0 + N, x0:x0 + N]
    sub[:] = np.clip((sub - 255 * t) / (1 - t), 0, 255)
    return a


def locate(a, T, ys, xs):
    """후보 범위에서 ✦ 위치 찾기: 지웠을 때 ✦ 테두리의 밝기 경계가 가장 많이 사라지는 곳."""
    edge = (nd.binary_dilation(T > 0.15, iterations=2) & ~nd.binary_erosion(T > 0.15, iterations=2))
    best = None
    for y0 in ys:
        for x0 in xs:
            w = a[y0 - 2:y0 + N + 2, x0 - 2:x0 + N + 2].astype(float)
            o = unblend(w, T, 2, 2)
            s = 0
            for im, sign in ((o, 1), (w, -1)):   # 지운 뒤 경계가 줄어든 만큼 (클수록 ✦가 있던 곳)
                lum = im.mean(axis=2)
                g = np.hypot(nd.sobel(lum, 0), nd.sobel(lum, 1))[2:-2, 2:-2]
                s += sign * g[edge].mean()
            if best is None or s < best[0]:
                best = (s, y0, x0)
    return best
