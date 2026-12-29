"""Pixel Agents 의 부품 그림을 합쳐 캐릭터/직원.png 를 만든다. 윗줄은 쉬는 앞모습, 아랫줄은 일하는 뒷모습.
쓰는 법: python 캐릭터_합치기.py <pixel-agents>/dist/assets/wardrobe"""
import sys
from pathlib import Path
from PIL import Image
W = Path(sys.argv[1]); HERE = Path(__file__).parent
CAST = [  # 부품을 아래에서 위로 겹친다. 색이 있으면 회색 부품에 그 색을 입힌다
    [('pants/jeans', '#3d4a78'), ('top/turtleneck', '#a883dc'), ('hair/bob', '#5b4470')],
    [('pants/jeans', '#34405e'), ('top/tshirt', '#e9edf2'), ('jacket/bomber', '#4f86d8'), ('hair/mop', '#3b3a4c')],
    [('pants/jeans', '#4d6b9c'), ('top/long_sleeved_shirt', '#f0b040'), ('hair/long_waves', '#b8502e')],
    [('pants/jeans', '#3a3f55'), ('top/turtleneck', '#d8483c'), ('hair/parted', '#34323e')],
    [('pants/jeans', '#6a5a48'), ('top/tshirt', '#5cb863'), ('hair/short', '#b07a3c'), ('hat/plain_cap', '#3f8a6b')],
    [('pants/jeans', '#4a4660'), ('top/tshirt', '#f4efe6'), ('jacket/blazer', '#d9a65c'), ('hair/high_ponytail', '#80502f')],
]
def tint(im, c):
    if not c: return im
    r = [int(c[i:i + 2], 16) for i in (1, 3, 5)]; px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if p[3]:
                t = p[0] / 128
                px[x, y] = tuple(min(255, round(v * t if t <= 1 else v + (255 - v) * (t - 1))) for v in r) + (p[3],)
    return im
out = Image.new('RGBA', (16 * len(CAST), 64))
for n, parts in enumerate(CAST):
    for row, (c, r) in enumerate(((7, 0), (3, 1))):
        for name, color in [('body/flat', None), ('shoes/sneakers', '#40384a'), *parts[:-1], ('eyes/closed/lashes', None), parts[-1]]:
            p = tint(Image.open(W / f'{name}.png').convert('RGBA').crop((c * 16, r * 32, c * 16 + 16, r * 32 + 32)), color)
            if 'lashes' in name: p.paste('#8a4f3a', mask=p.getchannel('A'))   # 감은 눈은 까만 줄 대신 부드러운 갈색
            out.alpha_composite(p, (n * 16, row * 32))
out.save(HERE / '캐릭터/직원.png')
