"""「수상한 마을」의 장면 그림 (640×360, 목격자의 기억 장면과 같은 크기와 색 수). scenes/ 의 원본에서 ✦ 를 지우고 줄인다.
python village_scenes.py [저장 폴더] -> v_switch.png … (v_stop 은 village_title.py 로 따로 찍는다)   밥상은 이장을 다시 그린 v_table_new 를 v_table 이라는 이름으로 넣는다"""
import sys
from pathlib import Path
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / 'game/frontend/assets/village'
sys.argv = sys.argv[:1]
import numpy as np
from PIL import Image
from scipy.cluster.vq import kmeans2, vq
from memories import HERE, clean, fit
from sprites_tall import rgb2lab, lab2rgb
STAR = ['v_switch', 'v_chase', 'v_end_rice', 'v_end_empty', 'v_end_line', 'v_photo']    # ✦ 가 남은 원본
DONE = {'v_bell': 'v_bell', 'v_door': 'v_door', 'v_bags': 'v_bags', 'v_table': 'v_table_new'}      # village_more.py 가 이미 지운 것


def few(im, n=128):
    """색을 n 가지로 묶는다. 넓은 어둠에 묻혀 자주색 가방, 초록 모자, 순찰차 불빛이 회색이 되지 않게 드문 색을 더 쳐준다"""
    a = np.array(im); lab = rgb2lab(a.reshape(1, -1, 3) / 255.)[0]; key = np.round(lab / 5).astype(int)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True); w = cnt[inv.ravel()] ** -.5
    pal = kmeans2(lab[np.random.default_rng(3).choice(len(lab), 40000, p=w / w.sum())], n, iter=30, minit='++', seed=3)[0]
    return Image.fromarray((lab2rgb(pal[None])[0] * 255).round().astype(np.uint8)[vq(lab, pal)[0]].reshape(a.shape))


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for k in STAR: few(fit(clean(k), few=False)).save(OUT / f'{k}.png')
    for k, src in DONE.items(): few(fit(Image.open(HERE / 'scenes' / f'{src}.png').convert('RGB'), few=False)).save(OUT / f'{k}.png')
