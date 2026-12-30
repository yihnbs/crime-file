# 카메라가 움직일 때 도트가 떨리나: 이웃한 두 프레임에서 배경 조각이 정수 픽셀만큼 밀렸을 뿐 똑같은지 본다. python3 -I polish_shimmer.py 폴더 x0,y0,x1,y1 [가장 큰 밀림]
import sys; from pathlib import Path
import numpy as np; from PIL import Image
f = sorted(Path(sys.argv[1]).glob('*.png')); x0, y0, x1, y1 = map(int, sys.argv[2].split(',')); M = int(sys.argv[3]) if len(sys.argv) > 3 else 3
a = None; moved = still = bad = 0; worst = 0; shifts = []
for p in f:
    b = np.asarray(Image.open(p).convert('RGB')).astype(int)
    if a is not None:
        best = min(((np.abs(b[y0:y1, x0:x1] - a[y0 - dy:y1 - dy, x0 - dx:x1 - dx]).max(axis=2) > 6).mean(), dx, dy) for dx in range(-M, M + 1) for dy in range(-M, M + 1))
        e, dx, dy = best; shifts.append((dx, dy)); worst = max(worst, e)
        if e > 0.004: bad += 1
        elif dx or dy: moved += 1
        else: still += 1
    a = b
print(f'프레임 {len(f)} · 그대로 {still} · 통째로 밀림 {moved} · 어긋남 {bad} · 가장 나쁜 프레임에서 다른 픽셀 {worst*100:.2f}% · 밀린 합 {np.sum(shifts, axis=0)}')
