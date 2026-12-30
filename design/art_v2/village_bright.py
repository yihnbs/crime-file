"""어두운 장면 그림을 밝힌다. python village_bright.py <저장 폴더>   게임의 그림은 읽기만 하고, 색표의 색만 바꿔서 도트와 윤곽선은 그대로다
2026-12-30 에 v_table, v_table_b, v_bags, v_bags_day2 는 게임에 밝힌 것을 넣었다. 다시 돌리면 더 밝아진다. village_scenes.py 로 새로 만들었을 때만 돌린다. 밤 장면 넷은 어두운 채로 쓴다"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
out = Path(sys.argv[1]); sys.argv = sys.argv[:1]
from sprites_tall import rgb2lab, lab2rgb
SRC = Path(__file__).resolve().parents[2] / 'game/frontend/assets/village'
# 그림: (밝히는 힘. 작을수록 밝다, 가장 어두운 곳의 밝기, 따뜻하게(+) 차게(-), 색의 진하기)
LOOK = {'v_table': (.55, 2, 5, 1.0), 'v_table_b': (.55, 2, 5, 1.0), 'v_bags_day2': (.55, 2, 5, 1.0), 'v_bags': (.55, 2, 5, 1.0), 'v_bell': (.58, 3, 2, 1.0), 'v_door': (.56, 3, 0, 1.05), 'v_switch': (.55, 3, 0, 1.0), 'v_chase': (.55, 4, -1, 1.0)}
for n, (g, low, warm, sat) in LOOK.items():
    a = np.array(Image.open(SRC / f'{n}.png').convert('RGB')); pal, k = np.unique(a.reshape(-1, 3), axis=0, return_inverse=True); lab = rgb2lab(pal[None] / 255.)[0]; L = lab[:, 0]
    N = low + (100 - low) * (L / 100) ** g; N = np.minimum(N, L + 30); f = np.clip((N / np.maximum(L, 6)) ** .55, 1, 1.9) * sat; lab[:, 1:] *= f[:, None]; lab[:, 0] = N; lab[:, 2] += warm; lab[:, 1] += warm * .2
    Image.fromarray((lab2rgb(lab[None])[0].clip(0, 1) * 255).round().astype(np.uint8)[k.ravel()].reshape(a.shape)).save(out / f'{n}.png')
