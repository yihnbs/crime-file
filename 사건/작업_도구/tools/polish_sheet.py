# 녹화한 프레임 몇 장을 한 장으로 이어 붙인다. python3 -I polish_sheet.py 폴더 나갈파일 초,초,초... [가로폭] [칸수] [자를곳]
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
d = Path(sys.argv[1]); t = json.loads((d / 'times.json').read_text()); f = sorted(d.glob('*.png'))
at = [float(v) for v in sys.argv[3].split(',')]; width = int(sys.argv[4]) if len(sys.argv) > 4 else 640; cols = int(sys.argv[5]) if len(sys.argv) > 5 else 2
crop = tuple(map(int, sys.argv[6].split(','))) if len(sys.argv) > 6 else None
ims = []
for a in at:
    k = max(0, int(np.searchsorted(t, a, side='right')) - 1); m = Image.open(f[k]).convert('RGB')
    if crop: m = m.crop(crop)
    m = m.resize((width, round(m.height * width / m.width)), Image.NEAREST if width >= m.width else Image.LANCZOS)
    ImageDraw.Draw(m).text((6, 4), f'{t[k]:.3f}s', fill=(255, 255, 0)); ims.append(m)
w, h = ims[0].size; rows = -(-len(ims) // cols); s = Image.new('RGB', (w * cols, h * rows), (40, 40, 40))
for i, m in enumerate(ims): s.paste(m, ((i % cols) * w, (i // cols) * h))
s.save(sys.argv[2]); print(s.size)
