"""첫 화면 로고 시안 3가지. python 그리기.py  (게임 파일은 읽기만 한다)
글자는 320×180 칸(도트 한 칸 = 화면 2px)에 그려 첫 화면(640×360)에 얹고 2배로 저장한다"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).parent
GAME = Path('/Users/yubin/whiteout_talk')
FONTS = Path('/System/Library/Fonts/Supplemental')
W, H = 320, 180
PHOTO = (361, 41)                                   # 보드 첫 사진의 압정 (화면 좌표)
R = np.random.default_rng(7)

def layer(): return Image.new('RGBA', (W, H))
def font(n, s): return ImageFont.truetype(str(FONTS / n), s)
def text_mask(ch, f, w=None, h=None):
    """글자 하나를 가장자리 흐림 없이. w, h 를 주면 그 크기로 맞춘다"""
    im = Image.new('L', (200, 200)); ImageDraw.Draw(im).text((40, 40), ch, font=f, fill=255)
    im = im.crop(im.getbbox())
    if w or h: im = im.resize((w or im.width, h or im.height), Image.LANCZOS)
    return im.point(lambda v: 255 if v > 118 else 0)
def paint(dst, mask, xy, color): dst.paste(Image.new('RGBA', mask.size, color), xy, mask)
def shadow(lay, dx, dy, a=150):
    s = Image.new('RGBA', lay.size, (3, 3, 10, 0)); s.putalpha(lay.getchannel('A').point(lambda v: a if v else 0))
    out = layer(); out.paste(s, (dx, dy), s); out.alpha_composite(lay); return out
def pin(d, x, y):                                    # 지금 로고의 압정과 같은 크기
    d.rectangle((x-3, y-2, x+3, y+4), fill='#5a1018'); d.rectangle((x-3, y-3, x+2, y+2), fill='#e03a44'); d.rectangle((x-2, y-2, x-1, y-1), fill='#ffb0a8')
def thread(screen, p, q=PHOTO, sag=12):
    d = ImageDraw.Draw(screen)
    pts = [(p[0] + (q[0]-p[0])*k, p[1] + (q[1]-p[1])*k + sag*4*k*(1-k)) for k in np.linspace(0, 1, 60)]
    for dy, c in ((3, '#1c0a10'), (1, '#b3202f'), (0, '#ff4a4f')): d.line([(x, y+dy) for x, y in pts], fill=c)
    for x, y in (p, q): pin(d, int(x), int(y))

def base():
    a = Image.open(GAME / 'game/frontend/assets/home/wall.png').convert('RGBA'); return a
def up(lay): return lay.resize((640, 360), Image.NEAREST)
def menu(screen):
    d = ImageDraw.Draw(screen); d.fontmode = '1'
    f = ImageFont.truetype(str(GAME / 'design/art_v2/fonts/Galmuri11.ttf'), 12)
    for i, s in enumerate(['이어하기', '새로 하기', '설정']):
        y = 246 + i * 22
        if i == 0: d.polygon([(20, y+2), (20, y+11), (26, y+6)], fill='#ff4d55')
        d.text((33, y+1), s, font=f, fill='#04050d'); d.text((32, y), s, font=f, fill='#fbf6e8' if i == 0 else '#b9c4ea')
def save(screen, name):
    menu(screen); screen.convert('RGB').resize((1280, 720), Image.NEAREST).save(HERE / name)

# ───────── 1. 협박장: 신문·잡지에서 오려 붙인 글자
def scrap(ch, fname, paper, ink, ang, w, h, news=False):
    pw, ph = w + 9, h + 9
    im = Image.new('RGBA', (pw, ph)); d = ImageDraw.Draw(im)
    j = lambda: int(R.integers(0, 3))
    d.polygon([(j(), j()), (pw//2, j()), (pw-1-j(), j()), (pw-1-j(), ph//2), (pw-1-j(), ph-1-j()), (pw//2, ph-1-j()), (j(), ph-1-j()), (j(), ph//2)], fill=paper)
    if news:                                          # 신문 종이의 잔글씨
        a = im.getchannel('A')
        for y in range(2, ph-2, 3):
            x = 1
            while x < pw-2:
                n = int(R.integers(2, 6)); d.line((x, y, min(x+n, pw-3), y), fill='#b9ae9a'); x += n + 2
        im.putalpha(a)
    m = text_mask(ch, font(fname, 80), w, h); paint(im, m, ((pw-w)//2, (ph-h)//2), ink)
    return im.rotate(ang, Image.NEAREST, expand=True)

def ransom():
    lay = layer(); CREAM, WHITE, RED, DARK, YEL = '#e9dfc8', '#f6f2e6', '#c92c3c', '#15121c', '#d9ae4a'
    rows = [
        (6, 4, [('C', 'Georgia Bold.ttf', CREAM, DARK, 7, 19, 40, True), ('R', 'Impact.ttf', DARK, WHITE, -5, 15, 37, False), ('I', 'Rockwell.ttc', RED, WHITE, 4, 8, 39, False), ('M', 'Arial Black.ttf', WHITE, DARK, -3, 23, 36, False), ('E', 'Georgia Bold.ttf', YEL, DARK, 6, 15, 38, False)]),
        (3, 57, [('B', 'Arial Black.ttf', RED, WHITE, -6, 19, 40, False), ('O', 'Georgia Bold.ttf', WHITE, DARK, 4, 20, 38, True), ('A', 'Impact.ttf', CREAM, RED, -3, 18, 42, True), ('R', 'Georgia Bold.ttf', DARK, CREAM, 6, 19, 38, False), ('D', 'Rockwell.ttc', CREAM, DARK, -5, 19, 40, True)])]
    for x, y, letters in rows:
        for i, (ch, fn, p, ink, ang, w, h, news) in enumerate(letters):
            s = scrap(ch, fn, p, ink, ang, w, h, news)
            lay.alpha_composite(shadow(at(s, x, y + (i % 2) * 3), 2, 3)); x += s.width - 3
    # 누런 테이프 조각
    for cx, cy, ang in [(14, 8, 35), (108, 93, 40), (7, 90, -38)]:
        t = Image.new('RGBA', (20, 7), (214, 196, 140, 175)); ImageDraw.Draw(t).line((1, 1, 18, 1), fill=(240, 228, 180, 190))
        t = t.rotate(ang, Image.NEAREST, expand=True); lay.alpha_composite(t, (cx - t.width//2, cy - t.height//2))
    s = base(); s.alpha_composite(up(lay)); thread(s, (242, 20)); save(s, '시안1_협박장.png')

def at(im, x, y): o = layer(); o.paste(im, (x, y)); return o

# ───────── 2. 네온 간판: 비 오는 밤 골목의 유리관 글씨
def strokes(ch, w, h):
    m = h//2; c = 5
    O = [(c,0),(w-c,0),(w,c),(w,h-c),(w-c,h),(c,h),(0,h-c),(0,c),(c,0)]
    return {
      'C': [[(w,c+1),(w-c,0),(c,0),(0,c),(0,h-c),(c,h),(w-c,h),(w,h-c-1)]],
      'R': [[(0,h),(0,0),(w-c,0),(w,c),(w,m-c),(w-c,m),(0,m)],[(w//2,m),(w,h)]],
      'I': [[(0,0),(0,h)]],
      'M': [[(0,h),(0,0),(w//2,m-1),(w,0),(w,h)]],
      'E': [[(w,0),(0,0),(0,h),(w,h)],[(0,m),(w-4,m)]],
      'B': [[(0,0),(w-c,0),(w,c-1),(w,m-c+1),(w-c,m),(w,m+c-1),(w,h-c+1),(w-c,h),(0,h),(0,0)],[(0,m),(w-c,m)]],
      'O': [O],
      'A': [[(0,h),(0,c+2),(c+2,0),(w-c-2,0),(w,c+2),(w,h)],[(0,m+4),(w,m+4)]],
      'D': [[(0,0),(w-7,0),(w,7),(w,h-7),(w-7,h),(0,h),(0,0)]],
    }[ch]

def tube(word, x, y, h, widths, gap, off=()):
    """켜진 관과 꺼진 관의 마스크"""
    on, dead = Image.new('L', (W, H)), Image.new('L', (W, H))
    for i, (ch, w) in enumerate(zip(word, widths)):
        d = ImageDraw.Draw(dead if i in off else on)
        for line in strokes(ch, w, h):
            pts = [(x+px, y+py) for px, py in line]
            d.line(pts, fill=255, width=5)
            for px, py in pts: d.ellipse((px-2, py-2, px+2, py+2), fill=255)
        x += (w if ch != 'I' else 0) + gap
    return on, dead

B4 = np.array([0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5]).reshape(4,4)
def grow(m, n): return m.filter(ImageFilter.MaxFilter(2*n+1))
def far(m, r=7):
    a = np.array(m) > 0; d = np.full(a.shape, 99.0)
    for dy in range(-r, r+1):
        for dx in range(-r, r+1):
            k = (dx*dx + dy*dy) ** .5
            if k <= r: d[np.roll(a, (dy, dx), (0, 1))] = np.minimum(d[np.roll(a, (dy, dx), (0, 1))], k)
    return d
def neon():
    lay = layer(); d = ImageDraw.Draw(lay)
    for x in (30, 112):                               # 간판을 매단 사슬
        for y in range(0, 20, 4): d.rectangle((x, y, x+1, y+2), fill='#4a4e6a')
    d.line((8, 19, 139, 19), fill='#3a3e58', width=2); d.line((8, 67, 139, 67), fill='#3a3e58', width=2); d.line((8, 118, 139, 118), fill='#2c3048', width=2)
    a, ad = tube('CRIME', 12, 20, 42, [20, 20, 0, 24, 18], 10)
    b, bd = tube('BOARD', 10, 72, 42, [20, 22, 22, 20, 21], 7)
    bay = np.tile(B4, (45, 80))
    for m, halo, mid, body, core in [(a, (40, 190, 205), (46, 214, 224), '#7ff4f0', '#f4ffff'), (b, (214, 36, 76), (240, 50, 80), '#ff4358', '#ffd9cf')]:
        dist = far(m)
        for n, level, al in [(7, 3, 110), (4, 7, 125), (2, 16, 130)]:
            g = np.zeros((H, W, 4), np.uint8); g[(dist <= n) & (bay < level)] = (*(mid if n == 2 else halo), al)
            lay.alpha_composite(Image.fromarray(g))
        paint(lay, grow(m, 1), (0, 0), '#0a0b16'); paint(lay, m, (0, 0), body); paint(lay, m.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MinFilter(3)) if False else m.filter(ImageFilter.MinFilter(3)), (0, 0), core)
    # 관을 잡는 쇠고리
    d = ImageDraw.Draw(lay)
    for x, y in [(12, 41), (22, 62), (10, 93), (20, 114), (131, 93)]: d.rectangle((x-3, y, x+3, y+1), fill='#232636')
    s = base()
    dim = Image.new('RGBA', (640, 360), (2, 3, 10, 0)); al = (np.clip((330 - np.arange(640)) / 90, 0, 1)[None, :] * 120).repeat(360, 0).astype(np.uint8); dim.putalpha(Image.fromarray(al)); s.alpha_composite(dim)
    s.alpha_composite(up(lay))
    rd = ImageDraw.Draw(s)
    for _ in range(90):                               # 빗줄기
        x, y = int(R.integers(0, 265)), int(R.integers(0, 340)); rd.line((x, y, x-3, y+9), fill='#3f4c7c')
    thread(s, (268, 40), sag=8); save(s, '시안2_네온.png')

# ───────── 3. 현장 테이프: 화면을 가로질러 친 출입 금지선
def tape(word, length, hgt, tx, fname='Impact.ttf'):
    im = Image.new('RGBA', (length, hgt)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, length-1, hgt-1), fill='#f2bd2c'); d.rectangle((0, 0, length-1, 1), fill='#ffe27a'); d.rectangle((0, hgt-3, length-1, hgt-1), fill='#a8741a')
    f = font(fname, 80); x = tx; cap = hgt - 12
    for ch in word:
        m0 = text_mask(ch, f); wid = round(m0.width * cap / m0.height * .9); m = text_mask(ch, f, wid, cap)
        paint(im, m, (x, 5), '#17121a'); x += wid + 4
    def hazard(x0, x1):
        for y in range(4, hgt-4):
            for xx in range(x0, x1):
                if (xx + y) % 14 < 7: im.putpixel((xx, y), (23, 18, 26, 255))
    hazard(0, max(0, tx-7)); hazard(x+4, length)
    for _ in range(120):                              # 긁힌 자국
        px, py = int(R.integers(0, length-3)), int(R.integers(2, hgt-3)); d.line((px, py, px+int(R.integers(1, 3)), py), fill='#d9a324' if im.getpixel((px, py))[0] > 100 else '#3a2c28')
    a = im.getchannel('A'); da = ImageDraw.Draw(a)
    for y in range(0, hgt, 3):                        # 찢긴 끝
        n = int(R.integers(0, 6)); da.rectangle((length-n-1, y, length-1, y+2), fill=0)
    im.putalpha(a); return im

def crime_tape():
    lay = layer()
    def put(t, ang, cx, cy):
        r = t.rotate(ang, Image.NEAREST, expand=True); o = layer(); o.paste(r, (cx - r.width//2, cy - r.height//2), r); lay.alpha_composite(shadow(o, 2, 5, 170))
    put(tape('CRIME', 152, 44, 26), 6, 68, 34)
    put(tape('BOARD', 156, 46, 27), -5, 69, 84)
    s = base(); s.alpha_composite(up(lay)); d = ImageDraw.Draw(s); thread(s, (262, 28), sag=9); save(s, '시안3_현장테이프.png')

def sheet():
    names = ['시안1_협박장', '시안2_네온', '시안3_현장테이프']
    out = Image.new('RGB', (1960, 420), '#101018'); d = ImageDraw.Draw(out); d.fontmode = '1'
    f = ImageFont.truetype(str(GAME / 'design/art_v2/fonts/Galmuri11.ttf'), 24)
    for i, n in enumerate(names):
        out.paste(Image.open(HERE / f'{n}.png').resize((640, 360), Image.NEAREST), (10 + i*650, 10)); d.text((14 + i*650, 382), n.replace('_', '  '), font=f, fill='#f1ede2')
    out.save(HERE / '모음.png')

ransom(); neon(); crime_tape(); sheet()
