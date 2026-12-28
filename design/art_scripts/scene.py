import numpy as np, random
from px import Canvas, hx
from PIL import Image

random.seed(7)
W, H = 320, 180
OUT = '/home/claude/whiteout/assets'
O = '#1e1621'

bg = Canvas(W, H)
fg = Canvas(W, H)


def box(c, x0, y0, x1, y1, base, light, shade, outline=True):
    c.shaded(c.rect(x0, y0, x1, y1), base, light, shade)
    if outline:
        for x in range(x0 - 1, x1 + 2):
            c.px(x, y0 - 1, O); c.px(x, y1 + 1, O)
        for y in range(y0, y1 + 1):
            c.px(x0 - 1, y, O); c.px(x1 + 1, y, O)


# ---------------- floor: staggered planks
for y in range(46, H):
    row = (y - 46) // 8; ry = (y - 46) % 8
    for x in range(W):
        seg = (x + row * 23) // 44
        tone = [(0xa2, 0x68, 0x40), (0x96, 0x5e, 0x3a), (0xab, 0x70, 0x46)][(seg + row) % 3]
        c = tone
        if ry == 0: c = (0x5e, 0x38, 0x24)
        elif ry == 1: c = tuple(min(255, v + 18) for v in tone)
        elif ry == 7: c = tuple(v - 14 for v in tone)
        if (x + row * 23) % 44 == 0 and ry > 0: c = (0x5e, 0x38, 0x24)
        if (x + row * 23) % 44 == 1 and ry > 0: c = tuple(min(255, v + 12) for v in tone)
        if random.random() < 0.015 and ry not in (0, 1): c = tuple(v - 22 for v in tone)
        bg.a[y, x] = (*c, 255)

# ---------------- wall: stacked logs
for y in range(0, 42):
    ry = y % 7
    for x in range(W):
        base = (0x73, 0x46, 0x33)
        c = base
        if ry == 0: c = (0x3f, 0x25, 0x1c)
        elif ry == 1: c = (0x8c, 0x58, 0x3f)
        elif ry in (5, 6): c = (0x5e, 0x39, 0x2a)
        if random.random() < 0.02 and ry in (2, 3, 4): c = (0x66, 0x3d, 0x2d)
        bg.a[y, x] = (*c, 255)
for kx, ky in [(36, 17), (150, 31), (205, 10), (118, 24), (300, 31)]:
    bg.pxs([(kx, ky), (kx + 1, ky), (kx, ky + 1), (kx + 1, ky + 1)], '#4a2c20')
# baseboard
bg.fill(bg.rect(0, 42, W - 1, 45), '#3f251c'); bg.fill(bg.rect(0, 42, W - 1, 42), '#6b4130')
bg.fill(bg.rect(0, 46, W - 1, 47), '#4f3020')  # floor shadow under wall

# ---------------- windows
for wx in (12, 62):
    box(bg, wx, 6, wx + 38, 33, '#3b2a22', '#5a4334', '#2a1d17')
    for gy in range(8, 32):
        t = (gy - 8) / 24
        col = tuple(int(a + (b - a) * t) for a, b in zip((0x8e, 0xa9, 0xcf), (0xd2, 0xe2, 0xf2)))
        bg.a[gy, wx + 2:wx + 37] = (*col, 255)
    bg.fill(bg.rect(wx + 19, 8, wx + 19, 31), '#3b2a22')
    bg.fill(bg.rect(wx + 2, 19, wx + 36, 19), '#3b2a22')
    # distant pine silhouettes + snow ground
    for px_ in range(wx + 2, wx + 37):
        h = 4 + int(3 * abs(np.sin(px_ * 0.9)))
        bg.a[31 - h:31, px_] = hx('#6e86a8')
    bg.fill(bg.rect(wx + 2, 29, wx + 36, 31), '#eef3f9')
    for _ in range(14):
        sx, sy = random.randint(wx + 2, wx + 36), random.randint(8, 27)
        bg.px(sx, sy, '#ffffff')
    bg.fill(bg.rect(wx - 1, 34, wx + 39, 35), '#f4f7fb')  # snowy sill
    bg.fill(bg.rect(wx - 1, 36, wx + 39, 36), '#2a1d17')

# ---------------- wall clock + sign + skis
box(bg, 140, 7, 203, 26, '#7a4a2f', '#a06a44', '#56331f')
bg.fill(bg.rect(142, 9, 201, 24), '#5b3622')
for x0 in (212, 218):
    bg.shaded(bg.rect(x0, 8, x0 + 3, 41), '#c8453a', '#e2624f', '#92302a')
    bg.fill(bg.rect(x0, 8, x0 + 3, 9), '#f4f7fb')
bg.fill(bg.rect(211, 24, 222, 25), '#2a1e24')

# ---------------- fireplace
box(bg, 232, 2, 303, 49, '#7d7784', '#958f9c', '#5f5967')
for yy in range(3, 50, 6):
    off = 0 if (yy // 6) % 2 else 5
    for xx in range(232 + off, 304, 10):
        bg.fill(bg.rect(xx, yy, xx, yy + 4), '#4a4550')
    bg.fill(bg.rect(232, yy - 1, 303, yy - 1), '#4a4550')
box(bg, 228, 16, 307, 19, '#7a4a2f', '#a06a44', '#56331f')  # mantle
bg.fill(bg.rect(250, 24, 285, 47), '#1a1216')
bg.fill(bg.rect(248, 22, 287, 23), '#5f5967')
fire = bg.poly([(254, 47), (258, 36), (262, 41), (267, 29), (272, 40), (276, 34), (281, 47)])
bg.fill(fire, '#f58a32')
bg.fill(bg.poly([(259, 47), (263, 40), (267, 35), (271, 42), (276, 47)]), '#ffcf5a')
bg.fill(bg.rect(255, 45, 280, 47), '#6b3a22'); bg.pxs([(260, 46), (270, 46)], '#c9452c')
bg.fill(bg.rect(236, 50, 299, 55), '#6f6976'); bg.fill(bg.rect(236, 50, 299, 50), '#958f9c')
bg.fill(bg.rect(236, 56, 299, 56), O)
# mantle items
bg.shaded(bg.rect(240, 10, 242, 15), '#f1ece2', None, '#cbbfa6'); bg.px(241, 9, '#ffcf5a')
box(bg, 288, 8, 297, 15, '#3a5a9a', '#5277bf', '#27406f')

# ---------------- plants
def plant(c, x, y):
    c.shaded(c.rect(x + 2, y + 14, x + 11, y + 22), '#a0553a', '#c06e4c', '#7a3e2a')
    for (lx, ly, r) in [(x + 6, y + 4, 6), (x + 2, y + 8, 5), (x + 10, y + 8, 5), (x + 6, y + 10, 5)]:
        c.shaded(c.ell(lx - r, ly - r, lx + r, ly + r), '#4d8a4f', '#6cab61', '#2f6138')
plant(bg, 2, 30)
plant(bg, 300, 150)

# ---------------- rug
box(bg, 118, 98, 205, 145, '#8e2f3b', '#a43a46', '#6d2230')
bg.fill(bg.rect(121, 101, 202, 142), '#c79a4a'); bg.fill(bg.rect(123, 103, 200, 140), '#8e2f3b')
for cx in range(133, 200, 16):
    for cy in (113, 129):
        bg.fill(bg.poly([(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)]), '#6d2230')
        bg.px(cx, cy, '#c79a4a')

# ---------------- sofa (bottom, facing up/away)
box(bg, 122, 150, 200, 158, '#3f6b55', '#568a6f', '#2c4c3c')
box(bg, 118, 152, 125, 168, '#3f6b55', '#568a6f', '#2c4c3c')
box(bg, 197, 152, 204, 168, '#3f6b55', '#568a6f', '#2c4c3c')
box(bg, 126, 159, 196, 168, '#2c4c3c', '#3f6b55', '#1f382c')
bg.fill(bg.rect(160, 150, 160, 158), '#2c4c3c')

# ---------------- door mat
box(bg, 146, 172, 176, 179, '#5a5560', '#6f6976', '#433f48', outline=False)

# ---------------- key board on wall above desk
box(bg, 110, 12, 132, 26, '#7a4a2f', '#a06a44', '#56331f')
for i, kx in enumerate(range(113, 131, 4)):
    bg.px(kx, 15, '#c9a66b'); bg.px(kx, 16, '#e0b84a'); bg.px(kx, 17, '#e0b84a')
    if i == 2:
        bg.pxs([(kx, 16), (kx, 17)], '#5b3622')  # one key missing

# ---------------- FOREGROUND: reception desk + snack counter (drawn over sprites)
for c in (fg,):
    box(c, 22, 60, 112, 67, '#9a6a46', '#b8855c', '#7a5236')   # desk top
    box(c, 22, 68, 112, 86, '#5c3b27', '#744c33', '#43291b')   # desk front
    for px_ in range(34, 112, 22):
        c.fill(c.rect(px_, 71, px_, 83), '#43291b'); c.fill(c.rect(px_ + 1, 71, px_ + 1, 83), '#744c33')
    c.shaded(c.ell(92, 56, 98, 62), '#e0b84a', '#f5d77a', '#a8852f'); c.fill(c.rect(94, 55, 96, 55), '#a8852f')
    c.shaded(c.rect(40, 57, 52, 62), '#a8343e', '#c4505a', '#7a2430')
    c.fill(c.rect(41, 57, 51, 57), '#f1ece2')
    # lamp
    c.fill(c.rect(31, 50, 32, 60), '#3b2a22')
    c.shaded(c.poly([(26, 44), (37, 44), (39, 51), (24, 51)]), '#f0c674', '#ffe2a0', '#c99a44')
    # snack counter
    box(c, 216, 104, 306, 110, '#9a6a46', '#b8855c', '#7a5236')
    box(c, 216, 111, 306, 128, '#6b4a31', '#8a6142', '#4e3523')
    c.fill(c.rect(222, 114, 300, 124), '#5a3d28')
    # hot chocolate pot + cups
    c.shaded(c.rect(286, 95, 295, 104), '#c9c6d1', '#ecebf0', '#8f8c99'); c.fill(c.rect(288, 93, 293, 94), '#5f5967')
    for cx in (264, 272):
        c.shaded(c.rect(cx, 100, cx + 4, 104), '#f1ece2', None, '#cbbfa6'); c.fill(c.rect(cx + 1, 100, cx + 3, 100), '#6b3a22')
    c.outline(O)

# drink fridge (background, right of counter)
box(bg, 300, 64, 317, 102, '#cfd6e2', '#eef2f8', '#9aa3b4')
bg.fill(bg.rect(302, 67, 315, 99), '#9fd0ea')
for sy in (73, 81, 89, 97):
    bg.fill(bg.rect(302, sy, 315, sy), '#7fa9c2')
    for sx in range(303, 315, 3):
        bg.fill(bg.rect(sx, sy - 4, sx + 1, sy - 1), ['#c8453a', '#e0b84a', '#4d8a4f'][(sx // 3) % 3])

# ---------------- lighting: warm pools + cool window spill + vignette
yy, xx = np.mgrid[0:H, 0:W]
warm = 0.22 * np.exp(-(((xx - 268) ** 2) + ((yy - 40) ** 2) * 1.4) / (2 * 55 ** 2)) \
     + 0.14 * np.exp(-(((xx - 32) ** 2) + ((yy - 56) ** 2)) / (2 * 30 ** 2))
cool = 0.10 * np.exp(-(((xx - 55) ** 2) * 0.6 + ((yy - 50) ** 2) * 2) / (2 * 40 ** 2))
vig = 1 - 0.28 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
def light(c):
    a = c.a.astype(np.float32)
    a[:, :, 0] *= (1 + warm * 1.0) * vig
    a[:, :, 1] *= (1 + warm * 0.55) * vig
    a[:, :, 2] *= (1 - warm * 0.25 + cool) * vig
    c.a[:, :, :3] = np.clip(a[:, :, :3], 0, 255).astype(np.uint8)
light(bg); light(fg)

bg.save(f'{OUT}/lobby_bg.png'); fg.save(f'{OUT}/lobby_fg.png')
comp = Image.alpha_composite(Image.open(f'{OUT}/lobby_bg.png'), Image.open(f'{OUT}/lobby_fg.png'))
for name, (sx, sy) in {'boss': (66, 38), 'seoha': (252, 81), 'me': (154, 116)}.items():
    sp = Image.open(f'{OUT}/spr_{name}.png')
    tmp = Image.new('RGBA', comp.size, (0, 0, 0, 0)); tmp.paste(sp, (sx, sy), sp)
    base = Image.open(f'{OUT}/lobby_bg.png'); base = Image.alpha_composite(base, tmp) if False else None
comp_bg = Image.open(f'{OUT}/lobby_bg.png')
for name, (sx, sy) in {'boss': (66, 38), 'seoha': (252, 81), 'me': (154, 116)}.items():
    sp = Image.open(f'{OUT}/spr_{name}.png'); comp_bg.paste(sp, (sx, sy), sp)
comp = Image.alpha_composite(comp_bg, Image.open(f'{OUT}/lobby_fg.png'))
comp.resize((W * 4, H * 4), Image.NEAREST).save('/home/claude/whiteout/preview_scene.png')
print('ok')
