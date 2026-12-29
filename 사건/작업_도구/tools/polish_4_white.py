# 녹화한 화면에서 하얗게 날아간 도트 비율(세 색이 모두 246 이상)과 평균 밝기를 단계별로 잰다. 대화창·글씨가 덮는 아래쪽과 위쪽은 뺀다
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
for d in map(Path, sys.argv[1:]):
    t = json.loads((d / 'times.json').read_text()); f = sorted(d.glob('*.png')); out = []
    for a in (0.6, 1.3, 1.5, 2.0, 2.6):
        m = np.asarray(Image.open(f[max(0, int(np.searchsorted(t, a, side='right')) - 1)]).convert('RGB'), dtype=float)[170:500]
        out.append(f'{a}s 날아감 {(m.min(-1) >= 246).mean() * 100:.2f}% 평균 {m.mean():.0f}')
    print(d.name, ' | '.join(out))
