"""새로 받은 열한 장(2688×1512)을 게임 크기 640×360 으로. python village_eleven.py [저장 폴더]
그림_부탁/여기에_넣기 의 원본은 읽기만 한다. ✦ 와 달력 숫자를 지운 반 크기 원본을 scenes/ 에 두고, 거기서 줄인다."""
import sys
from pathlib import Path
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / 'game/frontend/assets/village'
sys.argv = sys.argv[:1]
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from memories import HERE, fit
from sprites_tall import rgb2lab
from village_scenes import few
SRC = HERE.parents[1] / '그림_부탁/여기에_넣기'; Y, X = slice(1330, 1470), slice(2506, 2646)      # ✦ 자리
NAMES = ['v_hall_day', 'v_hall_eve', 'v_gran', 'v_room_day', 'v_room_eve', 'v_room_night', 'v_cop', 'v_photo29', 'v_door_open', 'v_stone', 'v_cellar']
load = lambda n: np.array(Image.open(SRC / f'{n}.png').convert('RGB')).astype(float)


def star():
    """✦ 의 투명도. 사진 그림은 ✦ 밑이 한 가지 색이라 거기서 잰다"""
    p = load('v_photo29')[Y, X]; bg = np.median(np.r_[p[:8].reshape(-1, 3), p[-8:].reshape(-1, 3)], 0); a = ((p - bg) / (255 - bg)).mean(2); a[a < .06] = 0; a[:, :13] = 0
    return np.minimum(a, .52)[..., None]


def ghost(a):
    """사진 속에 하나 더 묻어난 흐린 ✦: 그 안의 자줏빛만 옆의 흙색으로 옮긴다. 접힌 금은 남는다"""
    im = Image.new('1', (a.shape[1], a.shape[0])); ImageDraw.Draw(im).polygon([(2448, 1229), (2424, 1258), (2396, 1271), (2432, 1291), (2448, 1323), (2464, 1298), (2478, 1284), (2499, 1273), (2478, 1260), (2464, 1251)], fill=1); m = nd.binary_dilation(np.array(im), iterations=5)
    xx = np.arange(a.shape[1])[None]; d = a[..., 0] - a[..., 2]
    for part, near, c in ((xx < 2477, (slice(1290, 1318), slice(2400, 2425)), 56), (xx >= 2477, (slice(1240, 1300), slice(2500, 2512)), 48)):
        s = m & part & (d < c); s = nd.binary_closing(s, iterations=2) & m & part; core = a[s]; low = core[core.mean(1) < np.percentile(core.mean(1), 85)]; a[s] = (core - np.median(low, 0) + np.median(a[near].reshape(-1, 3), 0)).clip(0, 250)


def calm(im, near=9, times=4):
    """넓은 벽과 바닥에서 두 색이 자글자글 섞인 점을 둘레의 색으로 모은다. 색이 뚜렷이 다른 점(윤곽선, 무늬)은 그대로"""
    a = np.array(im); pal, k = np.unique(a.reshape(-1, 3), axis=0, return_inverse=True); k = k.reshape(a.shape[:2]); lab = rgb2lab(pal[None] / 255.)[0]
    for _ in range(times):
        p = np.pad(k, 1, 'edge'); n = np.stack([p[1 + y:p.shape[0] - 1 + y, 1 + x:p.shape[1] - 1 + x] for y in (-1, 0, 1) for x in (-1, 0, 1)]); c = (n[:, None] == n[None]).sum(0); top = np.take_along_axis(n, c.argmax(0)[None], 0)[0]
        k = np.where((c.max(0) >= 5) & (np.linalg.norm(lab[top] - lab[k], axis=2) < near), top, k)
    return Image.fromarray(pal[k])


def days(a):
    """달력의 숫자를 지우고 빈 칸 줄만 남긴다. 줄은 종이보다 조금 짙다"""
    for y0, y1, x0, x1, n in ((614, 702, 440, 536, 5), (622, 660, 1994, 2040, 3)):
        s = a[y0:y1, x0:x1]; paper = np.median(s[s.mean(2) > np.percentile(s.mean(2), 60)], 0); s[:] = paper
        for i in range(n): y = round((i + .5) * (y1 - y0) / n); s[y - 2:y + 2, 6:-6] = paper * .86


def main():
    OUT.mkdir(parents=True, exist_ok=True); m = star()
    for n in NAMES:
        a = load(n); s = a[Y, X]; q = m * (1.18 if n == 'v_door_open' else 1); a[Y, X] = np.where(m > 0, ((s - 255 * q) / (1 - q)).clip(0, 255), s)
        if n.startswith('v_hall'): days(a)
        if n == 'v_photo29': ghost(a)
        Image.fromarray(a.round().astype(np.uint8)).resize((1344, 756), Image.LANCZOS).save(HERE / 'scenes' / f'{n}.png')
        im = Image.open(HERE / 'scenes' / f'{n}.png'); calm(few(fit(im, few=False))).save(OUT / f'{n}.png')
        if n == 'v_photo29': calm(few(fit(im, (516, 262, 562), few=False))).save(OUT / 'v_photo29_near.png') # 얼굴이 보이게 당긴 것
        print(n)


if __name__ == '__main__':
    main()
