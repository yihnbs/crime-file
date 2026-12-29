# 스크린샷 여러 장을 한 장으로. python3 -I polish_grid.py 나갈파일 가로폭 칸수 [자를곳|-] 파일...
import sys
from pathlib import Path
from PIL import Image, ImageDraw
out, width, cols, crop = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; box = None if crop == '-' else tuple(map(int, crop.split(',')))
ims = []
for p in sys.argv[5:]:
    if not Path(p).exists(): print('없음', p); continue
    m = Image.open(p).convert('RGB'); m = m.crop(box) if box else m; m = m.resize((width, round(m.height * width / m.width)), Image.NEAREST if width >= m.width else Image.LANCZOS)
    ImageDraw.Draw(m).text((6, 4), Path(p).stem, fill=(255, 255, 0)); ims.append(m)
w, h = ims[0].size; rows = -(-len(ims) // cols); s = Image.new('RGB', (w * cols, h * rows), (40, 40, 40))
for i, m in enumerate(ims): s.paste(m, ((i % cols) * w, (i // cols) * h))
s.save(out); print(s.size)
