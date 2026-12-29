import sys, numpy as np
sys.path.insert(0, '/Users/yubin/whiteout/design/art_v2')
import title as T
from PIL import Image, ImageDraw, ImageFont
bg = Image.open('comp.png').resize((640, 360), 0).convert('RGBA')
sky = Image.open('art/sky.png').convert('RGBA')
F = [('SongMyung-Regular', None, 92), ('NotoSerifKR', 900, 92), ('NanumMyeongjo-ExtraBold', None, 92), ('Hahmlet', 700, 88), ('GowunBatang-Bold', None, 92), ('EastSeaDokdo-Regular', None, 100)]
def mask(name, wght, hh):
    s = 50
    while True:
        f = ImageFont.truetype(f'fonts/{name}.ttf', s)
        if wght: f.set_variation_by_axes([wght])
        b = f.getbbox('상장전야')
        if b[3] - b[1] >= hh: break
        s += 1
    im = Image.new('L', (560, 160)); g = ImageDraw.Draw(im); x = 10
    for ch in '상장 전야':
        g.text((x, 24 - b[1]), ch, font=f, fill=255); x += g.textlength(ch, font=f) * (0.5 if ch == ' ' else 0.96)
    m = np.array(im) > 118; ys, xs = np.where(m); return m[ys.min() - 6:ys.max() + 8, xs.min() - 6:xs.max() + 8]
def paint(m):
    h, w = m.shape; a = np.zeros((h, w, 4), np.uint8); y = np.arange(h)[:, None] / h
    body = T.ramp(np.broadcast_to(1.1 - y * 0.9, (h, w)), ['#b9a488', '#d9c8a8', '#efe4cb', '#fbf6e8'])
    ink = m.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): ink |= np.roll(np.roll(m, dy, 0), dx, 1)
    d = np.roll(np.roll(ink, 2, 0), 2, 1) | np.roll(np.roll(ink, 1, 0), 1, 1)
    a[d] = (4, 6, 16, 255); a[ink] = (4, 6, 16, 255); a[m, :3] = body[m]; a[m, 3] = 255
    return Image.fromarray(a)
sheet = Image.new('RGB', (1280 * 1, 0 + 3 * 340))
for i, (n, w, hh) in enumerate(F):
    c = bg.crop((0, 40, 320 + 60, 210)).copy(); s = sky.crop((0, 40, 380, 180)); c.alpha_composite(s, (0, 0)); L = paint(mask(n, w, hh)); L = L.crop((0, 0, 372, L.height)); c.alpha_composite(L, (8, 20))
    ImageDraw.Draw(c).text((4, 2), str(i + 1), fill='#fff'); c = c.convert('RGB').resize((640, 286), 0); sheet.paste(c, (640 * (i % 2), 340 * (i // 2)))
sheet.save('logo_ctx.png')
