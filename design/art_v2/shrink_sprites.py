"""걷는 캐릭터 시트(spr_<id>_hi.png, 칸 48×68)를 화면에 실제로 그려지는 크기(칸 36×51)로 미리 줄인다.

게임은 캐릭터를 0.75배(스프라이트 배율 × 카메라 배율)로 그린다. 그걸 GPU가 최근접으로 줄이면
4줄 중 1줄이 빠져 눈·입이 사라진다. 여기서 면적 평균으로 칸마다 줄여 두면 게임은 1:1로 그린다.

python shrink_sprites.py → game/frontend/assets/spr_<id>_sm.png (원본 _hi.png 는 그대로 둔다)
"""
from pathlib import Path
from PIL import Image
import numpy as np

A = Path(__file__).resolve().parents[2] / 'game/frontend/assets'
FW, FH, SW, SH = 48, 68, 36, 51


def shrink(frame):
    s = frame.convert('RGBa').resize((SW, SH), Image.BOX).convert('RGBA')   # 알파 곱해서 평균: 테두리 색 번짐 없음
    a = np.array(s)
    a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)                          # 도트답게 반투명 없애기
    return Image.fromarray(a, 'RGBA')


for p in sorted(A.glob('spr_*_hi.png')):
    im = Image.open(p).convert('RGBA')
    cols, rows = im.width // FW, im.height // FH
    out = Image.new('RGBA', (cols * SW, rows * SH))
    for r in range(rows):
        for c in range(cols):
            out.paste(shrink(im.crop((c * FW, r * FH, (c + 1) * FW, (r + 1) * FH))), (c * SW, r * SH))
    q = p.with_name(p.name.replace('_hi.png', '_sm.png'))
    out.save(q)
    print(q.name, out.size)
