# 녹화한 프레임 → GIF. python3 -I polish_gif.py 폴더[,폴더2] 나갈파일 [fps] [가로폭] [자를곳 x0,y0,x1,y1] [시작초-끝초]
# 폴더를 여럿 주면 차례로 이어 붙인다. 폴더@시작-끝 처럼 구간을 따로 줄 수 있다.
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
srcs, out = sys.argv[1].split(','), sys.argv[2]
fps = float(sys.argv[3]) if len(sys.argv) > 3 else 20
width = int(sys.argv[4]) if len(sys.argv) > 4 else 960
crop = tuple(map(int, sys.argv[5].split(','))) if len(sys.argv) > 5 and sys.argv[5] != '-' else None
span = tuple(map(float, sys.argv[6].split('-'))) if len(sys.argv) > 6 else None
ims = []
for s in srcs:
    s, _, own = s.partition('@'); d = Path(s); t = json.loads((d / 'times.json').read_text()); f = sorted(d.glob('*.png'))
    a, b = tuple(map(float, own.split('-'))) if own else span or (0, t[-1]); n = max(1, int((b - a) * fps))
    for i in range(n):
        want = a + i / fps; k = max(0, int(np.searchsorted(t, want, side='right')) - 1)
        ims.append((f[k], ))
cache = {}
def load(p):
    if p not in cache:
        m = Image.open(p).convert('RGB')
        if crop: m = m.crop(crop)
        if m.width != width: m = m.resize((width, round(m.height * width / m.width)), Image.LANCZOS if width < m.width else Image.NEAREST)
        cache[p] = m
    return cache[p]
frames = [load(p) for (p,) in ims]
# 색표: 많이 쓰인 색만 고르면 작은 초록 간판 같은 게 사라진다 → 쓰인 횟수의 0.35제곱만큼만 무게를 준다
cnt = {}
for m in frames[:: max(1, len(frames) // 16)]:
    q = (np.asarray(m).reshape(-1, 3) >> 2 << 2).astype(np.uint32); u, n = np.unique(q[:, 0] << 16 | q[:, 1] << 8 | q[:, 2], return_counts=True)
    for c, k in zip(u.tolist(), n.tolist()): cnt[c] = cnt.get(c, 0) + k
c = np.array(list(cnt)); n = np.maximum(1, (np.array(list(cnt.values())) ** 0.35).astype(int)); flat = np.repeat(c, n); flat = np.concatenate([flat, np.repeat(flat[-1:], -len(flat) % 512)])
soup = Image.fromarray(np.stack([flat >> 16, flat >> 8 & 255, flat & 255], axis=1).reshape(-1, 512, 3).astype(np.uint8))
pal = soup.quantize(colors=255, method=Image.Quantize.MEDIANCUT, kmeans=3, dither=0)
idx = {}; seq = []
for (p,) in ims:
    if p not in idx: idx[p] = np.array(cache[p].quantize(palette=pal, dither=0), dtype=np.uint8)
    seq.append(idx[p])
pl = (pal.getpalette()[:765] + [0] * 768)[:765] + [0, 0, 0]
step = round(100 / fps); res = []; dur = []; prev = None
for a in seq:
    if prev is not None and np.array_equal(a, prev): dur[-1] += step * 10; continue
    b = a.copy()
    if prev is not None: b[a == prev] = 255
    m = Image.fromarray(b, 'P'); m.putpalette(pl); res.append(m); dur.append(step * 10); prev = a
res[0].save(out, save_all=True, append_images=res[1:], duration=dur, loop=0, transparency=255, disposal=1, optimize=False)
g = Image.open(out); print(out, g.size, f'{len(res)}장', f'{sum(dur)/1000:.1f}초', f'{Path(out).stat().st_size/1e6:.1f}MB')
