"""Pixel Agents 의 부품 그림을 합쳐 캐릭터/직원.png 를 만든다. 한 줄이 한 사람이고 칸은 차례로
쉼(앉아서 눈 감음), 타자 1, 타자 2, 걷기 1·2·3(오른쪽을 봄), 뒤돌아 섬, 앞을 보고 섬. 발이 칸 바닥에 닿는다. 한 배 반으로 키운다.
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
# (그림의 칸, 줄, 눈, 좌우 뒤집기)
POSES = [(7, 0, 'closed', 0), (3, 2, 'open', 1), (4, 2, 'open', 1), (0, 2, 'open', 0), (1, 2, 'open', 0), (2, 2, 'open', 0), (1, 1, 'open', 0), (1, 0, 'open', 0)]
EYES = dict(open=[('eyes/plain/whites', None), ('eyes/plain/iris.both', '#4a3428'), ('eyes/plain/lashes', None)], closed=[('eyes/closed/lashes', None)])
def pose(parts, c, r, eyes, flip):
    im = Image.new('RGBA', (16, 32))
    for name, color in [('body/flat', None), ('shoes/sneakers', '#40384a'), *parts[:-1], *EYES[eyes], parts[-1]]:
        p = tint(Image.open(W / f'{name}.png').convert('RGBA').crop((c * 16, r * 32, c * 16 + 16, r * 32 + 32)), color)
        if 'closed' in name: p.paste('#8a4f3a', mask=p.getchannel('A'))   # 감은 눈은 까만 줄 대신 부드러운 갈색
        im.alpha_composite(p)
    return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip else im
def scale2x(im):
    """도트 윤곽을 살려 두 배로 (사무실 도트와 크기가 맞게 모서리를 다듬는다)"""
    w, h = im.size; q = im.load(); o = Image.new('RGBA', (w * 2, h * 2)); z = o.load(); at = lambda x, y: q[x, y] if 0 <= x < w and 0 <= y < h else (0, 0, 0, 0)
    for y in range(h):
        for x in range(w):
            e, u, l, r, d = at(x, y), at(x, y - 1), at(x - 1, y), at(x + 1, y), at(x, y + 1); k = u != d and l != r
            z[2 * x, 2 * y] = l if k and l == u else e; z[2 * x + 1, 2 * y] = r if k and u == r else e
            z[2 * x, 2 * y + 1] = l if k and l == d else e; z[2 * x + 1, 2 * y + 1] = r if k and d == r else e
    return o
sheet = Image.new('RGBA', (len(POSES) * 24, len(CAST) * 48))
for j, parts in enumerate(CAST):
    for i, how in enumerate(POSES):
        m = scale2x(scale2x(pose(parts, *how))).resize((24, 48), 0)
        sheet.paste(m, (i * 24, j * 48 + 48 - m.getbbox()[3]))
sheet.save(HERE / '캐릭터/직원.png')
