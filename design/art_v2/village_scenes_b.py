"""장면 그림의 다른 판. python village_scenes_b.py [assets/village 폴더] -> v_table_b.png, v_bags.png

v_table_b  밥상에서 여섯 사람의 웃음만 껐다. 누가 범인인지 그림이 말하지 않게 모두 같은 다문 입이다 (은찬은 원래 안 웃는다)
v_bags     셋째 날의 창고. 구석에 돌 둘, 문에서부터 진흙에 끌린 자국. 돌이 없는 원래 그림은 v_bags_day2 (둘째 날)"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.interpolate import PchipInterpolator as I
from scipy.spatial import cKDTree
D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / 'game/frontend/assets/village'
# 사람: 지울 자리(다각형, 턱선 안쪽) 들, 입의 줄 (x0, y0, x1, y1), 아랫입술 그늘 (y, x0, x1)
FACE = {
    'hyesuk': ([[(104, 159), (133, 159), (133, 164), (130, 168), (126, 172), (106, 172)]], (112, 165, 125, 165), (168, 115, 122)),
    'jeongsik': ([[(234, 143), (239, 143), (240, 145), (251, 145), (250, 149), (247, 152), (237, 152)]], (238, 147, 247, 147), (150, 241, 245)),
    'chunho': ([[(311, 134), (329, 134), (329, 141), (311, 141)]], (315, 137, 324, 137), (140, 318, 321)),
    'gapsu': ([[(401, 145), (416, 145), (416, 149), (412, 153), (404, 153), (401, 149)]], (405, 148, 412, 147), (151, 407, 410)),
    'suncheol': ([[(454, 150), (474, 150), (474, 155), (471, 158), (457, 158)]], (457, 153, 469, 153), (156, 461, 466)),
    'malsuk': ([[(514, 167), (543, 167), (543, 173), (538, 178), (519, 178), (515, 173)]], (520, 171, 534, 171), (174, 524, 530)),
}
LINE, SHADE = (112, 62, 48), (190, 126, 94)


def skin(a, poly):
    """둘레의 살색으로 메운다. 둘레 가운데 어두운 주름은 빼고, 원래 있던 색으로 맞춘다"""
    im = Image.new('1', (640, 360)); ImageDraw.Draw(im).polygon(poly, fill=1); M = np.array(im); ys, xs = np.where(M); s = (slice(ys.min() - 1, ys.max() + 2), slice(xs.min() - 1, xs.max() + 2))
    m = M[s]; b = a[s].astype(float); ring = b[nd.binary_dilation(m, np.ones((3, 3))) & ~m]; lum = ring.sum(1); mid = np.median(ring[lum > np.percentile(lum, 45)], 0)
    f = b.copy(); f[m | (np.abs(b - mid).sum(2) > 75)] = mid
    for _ in range(300): n = (np.roll(f, 1, 0) + np.roll(f, -1, 0) + np.roll(f, 1, 1) + np.roll(f, -1, 1)) / 4; f[m] = n[m]
    pal = np.unique(ring[np.abs(ring - mid).sum(1) <= 75], axis=0); a[s][m] = pal[((f[m][:, None] - pal) ** 2).sum(-1).argmin(-1)]


def table(im):
    a = np.array(im)
    for boxes, (x0, y0, x1, y1), (sy, s0, s1) in FACE.values():
        for b in boxes: skin(a, b)
        for x in range(x0, x1 + 1): a[round(y0 + (y1 - y0) * (x - x0) / (x1 - x0)), x] = LINE
        a[sy, s0:s1 + 1] = SHADE
    for x in (313, 325): a[126, x:x + 3] = (74, 50, 44); a[127, x + 1] = (74, 50, 44)       # 이장: 웃느라 감은 눈을 뜬다
    return Image.fromarray(a)


PATH = [(158, 287), (190, 303), (232, 319), (290, 331), (360, 337), (430, 341), (500, 342), (536, 330), (556, 306), (566, 288)]   # 문턱에서 가방 앞을 지나 구석까지
STONE = [(552, 268, 21, 11), (590, 275, 24, 12)]                               # 가운데 x, y, 반지름 x, y
TONE = [(33, 30, 26), (50, 46, 40), (70, 65, 56), (90, 84, 72), (108, 101, 86)]  # 빛이 덜 드는 구석의 돌


def shed(im):
    a = np.array(im); pal = np.unique(a.reshape(-1, 3), axis=0).astype(float); f = a.astype(float); rng = np.random.default_rng(3); H, W = a.shape[:2]
    near = lambda c: pal[((c[:, None] - pal) ** 2).sum(-1).argmin(-1)]
    p = np.array(PATH, float); seg = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.arange(0, seg[-1], .5); x, y = I(seg, p[:, 0])(t), I(seg, p[:, 1])(t)
    # 길을 따라 길게 늘어진 얼룩: 폭 u(-1~1), 길이 t. 가장자리로 갈수록 드문드문
    streak = nd.gaussian_filter(rng.standard_normal((40, len(t))), (1.1, 26)); streak /= streak.std(); blot = nd.gaussian_filter(rng.standard_normal((40, len(t))), (5, 18)); blot /= blot.std()
    yy, xx = np.mgrid[0:H, 0:W]
    dist, idx = cKDTree(np.c_[x, y]).query(np.c_[xx.ravel(), yy.ravel()]); dist, idx = dist.reshape(H, W), idx.reshape(H, W); dx, dy = np.gradient(x), np.gradient(y)
    side = np.sign(dx[idx] * (yy - y[idx]) - dy[idx] * (xx - x[idx])); wide = 7.5 + 4.5 * (y[idx] - 285) / 55; u = side * dist / wide; ok = np.abs(u) < 1
    row = np.clip(((u + 1) * 19.5).round().astype(int), 0, 39); v = streak[row, idx] + .8 * blot[row, idx] + 1.0 * np.exp(-((np.abs(u) - .5) / .22) ** 2) - 1.6 * np.abs(u) ** 3
    wet = np.where(ok & (v > .95), .8, np.where(ok & (v > -.1), .5, 0.)); wet[(f[..., 0] > 150) & (f[..., 2] < 90)] = 0    # 노란 가방에는 안 묻는다
    wet[((xx > 430) & (yy < 336) & (xx < 499)) | (np.hypot(xx - 509, yy - 321) < 7.5)] = 0
    m = wet > 0; mud = np.array([54, 38, 26.]) + np.clip((xx[..., None] - 440) / 110, 0, 1) * [20, 19, 16]      # 빛에서는 어둡게, 구석에서는 젖어 조금 밝게
    a[m] = near(f[m] * (1 - wet[m][:, None]) + mud[m] * wet[m][:, None])
    low = np.array([44, 34, 25.])
    for cx, cy, rx, ry in STONE:
        n = 40; th = np.linspace(0, 2 * np.pi, n, endpoint=False); lump = 1 + .07 * np.sin(3 * th + cx) + .05 * np.sin(5 * th + cy)
        an = np.arctan2((yy - cy) / ry, (xx - cx) / rx) % (2 * np.pi); R = np.hypot((xx - cx) / rx, (yy - cy) / ry) / np.interp(an, th, lump, period=2 * np.pi)
        sh = (np.hypot((xx - cx - 5) / (rx + 5), (yy - cy - ry * .75) / (ry * .5)) < 1) & (R > 1); a[sh] = near(f[sh] * .45)
        up = -(yy - cy) / ry - .55 * (xx - cx) / rx + rng.normal(0, .5, (H, W)); up = nd.gaussian_filter(up, 1); q = np.digitize(up, [-.75, -.1, .55, 1.0])
        s = (R <= 1) & ~((yy - cy) > ry * .8); out = s & ~nd.binary_erosion(s); a[s] = near(np.array(TONE, float)[q[s]]); a[out & (up < .5)] = near(np.array([TONE[0]], float))[0]
        d = s & ((yy - cy) > ry * (.45 + .12 * np.sin(xx * .7))); a[d] = near(low[None])[0]   # 밑동에 묻은 진흙
    return Image.fromarray(a)


if __name__ == '__main__':
    table(Image.open(D / 'v_table.png').convert('RGB')).save(D / 'v_table_b.png')
    shed(Image.open(D / 'v_bags_day2.png').convert('RGB')).save(D / 'v_bags.png')
