"""조연 임시 도트: 기존 인물 템플릿을 다른 색으로 칠해 16×24 → 3배(48×72) → 위 4줄 잘라 48×68 (게임의 _hi 규격).
진짜 그림(Gemini)이 오면 sprites_ai.py 로 교체한다."""
import os
import numpy as np
from PIL import Image
import sprites as S

TEMPLATE = {'guard': 'boss', 'owner': 'det', 'kim': 'sua'}
PAL = {
    'guard': dict(eyes='normal', pal={'H': '#8d8d96', 'h': '#b5b5bf', 'g': '#d6d6de', 'K': '#5e5e66', 'd': '#8d8d96',
                                      'C': '#2c3a5a', 'c': '#1d2740', 'L': '#40527d', 'I': '#d9d2b8',
                                      'P': '#232b44', 'p': '#181e31', 'F': '#121216'}),
    'owner': dict(eyes='smile', pal={'H': '#6e6a66', 'h': '#9a948e', 'K': '#4a4642', 'C': '#efeae0', 'c': '#c9c1b0',
                                     'L': '#ffffff', 'I': '#d9543b', 'A': '#d9543b', 'b': '#8e2a2a',
                                     'P': '#3b3f55', 'p': '#2a2d3e', 'F': '#2a2420'}),
    'kim': dict(eyes='normal', pal={'H': '#2a2022', 'h': '#4a3a3e', 'K': '#1a1416', 'C': '#f2b8c6', 'c': '#d48fa2',
                                    'L': '#ffe0e8', 'W': '#ffffff', 'A': '#7a5ac8', 'a': '#f1f1f6',
                                    'P': '#4a4a5e', 'p': '#35354a', 'F': '#2a2a34'}),
}
OUT = '/Users/yubin/whiteout/game/frontend/assets'
for name, tpl in TEMPLATE.items():
    S.CHARS[name] = PAL[name]
    for table in (S.BODY, S.HAIR):
        table[name] = table[tpl]
    for table in (S.HAIR_BACK, S.HAIR_UP_EXTRA):
        if tpl in table:
            table[name] = table[tpl]
    sh = S.sheet(name)                                   # 48×72 (16×24 프레임 3×3)
    big = sh.resize((144, 216), Image.NEAREST)
    a = np.array(big)
    frames = []
    for r in range(3):
        row = [a[r * 72 + 4:(r + 1) * 72, c * 48:(c + 1) * 48] for c in range(3)]
        frames.append(np.concatenate(row, axis=1))
    Image.fromarray(np.concatenate(frames, axis=0), 'RGBA').save(f'{OUT}/spr_{name}_hi.png')
    print(name, 'ok')
