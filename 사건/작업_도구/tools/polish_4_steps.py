# 모순의 단계가 보이는 연속 장면. python3 -I polish_4_steps.py 녹화폴더 나갈파일 글꼴
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
root, out, font = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
W, H, GAP, TOP, LEFT = 512, 288, 8, 56, 0
STEP = [('1 멈춤 0.10초', 0.06), ('2 다가감 0.28초', 0.27), ('3 불이 꺼짐 0.20초', 0.54), ('4 쾅, 흔들림 0.34초', 0.78), ('5 음악이 바뀌고 대답', 1.75)]
ROWS = [('사무실', '4_boss_3d_new', 0.96), ('로비', '4_guard_3d_new', 0.955), ('심문실', '4_sua_3d_new', 0.80)]
big = ImageFont.truetype(font, 24); s = Image.new('RGB', (len(STEP) * (W + GAP) - GAP, TOP + len(ROWS) * (H + GAP) - GAP), (12, 12, 20)); d = ImageDraw.Draw(s); d.fontmode = '1'
for i, (name, _) in enumerate(STEP): d.text((i * (W + GAP) + 10, 16), name, font=big, fill=(244, 234, 214))
for r, (place, folder, t0) in enumerate(ROWS):
    t = json.loads((root / folder / 'times.json').read_text()); f = sorted((root / folder).glob('*.png'))
    for i, (_, at) in enumerate(STEP):
        k = max(0, int(np.searchsorted(t, t0 + at, side='right')) - 1); m = Image.open(f[k]).convert('RGB').resize((W, H), Image.LANCZOS); x, y = i * (W + GAP), TOP + r * (H + GAP); s.paste(m, (x, y))
        if not i: d.rectangle((x, y + H - 40, x + 24 * len(place) + 20, y + H), fill=(12, 12, 20)); d.text((x + 10, y + H - 33), place, font=big, fill=(242, 214, 75))
s.save(out); print(s.size)
