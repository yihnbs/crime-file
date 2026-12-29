# 녹화에서 화면 전체가 크게 바뀌기 시작한 때를 찾는다 (카메라가 다가간 순간)
import json, sys; from pathlib import Path
import numpy as np; from PIL import Image
d = Path(sys.argv[1]); t = json.loads((d/'times.json').read_text()); f = sorted(d.glob('*.png')); a = None; out = []
for i, p in enumerate(f):
    b = np.asarray(Image.open(p).convert('L').resize((160, 90), Image.BOX)).astype(int)
    if a is not None: out.append((t[i], np.abs(b - a).mean()))
    a = b
big = [x for x, v in out if v > 1.2]; runs = []
for x in big:
    if runs and x - runs[-1][1] < 0.12: runs[-1][1] = x
    else: runs.append([x, x])
print('크게 움직인 구간', [(round(a, 2), round(b, 2)) for a, b in runs])
