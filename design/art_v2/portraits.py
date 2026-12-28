"""48x48 초상화 (귀여운 치비 스타일): 형사, 백수아, 강태오, 문지호, 오순자.
눈: 가운데로 모인 검은 타원 + 흰 하이라이트. 얼굴은 동그랗게, 이목구비는 아래쪽에 작게.
python3 portraits.py -> out/f48_<who>_<expr>.png, out/preview_portraits.png
"""
import os, sys
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'art_scripts'))
from px import Canvas  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), 'out')
os.makedirs(OUT, exist_ok=True)

OUTL = '#2a1f2e'
SKIN = dict(base='#f7d2b2', light='#fde4cc', shade='#e5ab90', dark='#c98a76')
OLD = dict(base='#f0c8a6', light='#f8dcc0', shade='#d9a084', dark='#bb806a')
HI = '#ffffff'
BLUSH = '#f4a3a0'
TEAR, TEAR_L = '#8fc8ff', '#e6f4ff'
MOUTH = '#a8505a'

EL, ER, EY = 17, 27, 21   # left-eye x, right-eye x, eye top y (eyes 4 wide, gap 6)


# ---------------------------------------------------------------- parts
def face_base(c, sk=SKIN, ears=True):
    c.fill(c.rect(20, 33, 27, 39), sk['shade'])                  # neck
    if ears:
        c.shaded(c.ell(8, 21, 13, 29), sk['base'], None, sk['shade'])
        c.shaded(c.ell(34, 21, 39, 29), sk['base'], None, sk['shade'])
    c.shaded(c.ell(10, 5, 37, 37), sk['base'], sk['light'], sk['shade'], shade_w=2)


def eye(c, x, y, kind='open', look=0, iris=('#2a1f2a', '#5b3d4a')):
    D, M = iris
    if kind == 'smile':        # ^^
        c.pxs([(x, y + 4), (x + 1, y + 3), (x + 2, y + 3), (x + 3, y + 4)], D); return
    if kind == 'closed':       # --  (sad, downcast)
        c.pxs([(x, y + 3), (x + 1, y + 4), (x + 2, y + 4), (x + 3, y + 3)], D); return
    if kind == 'wide':         # surprised: white oval, dot pupil
        c.fill(c.rect(x, y + 1, x + 3, y + 4), HI); c.fill(c.rect(x + 1, y, x + 2, y + 5), HI)
        c.pxs([(x + 1, y - 1), (x + 2, y - 1), (x - 1, y + 1), (x - 1, y + 4), (x + 4, y + 1), (x + 4, y + 4), (x + 1, y + 6), (x + 2, y + 6)], D)
        c.pxs([(x, y), (x + 3, y), (x, y + 5), (x + 3, y + 5), (x - 1, y + 2), (x - 1, y + 3), (x + 4, y + 2), (x + 4, y + 3)], D)
        c.fill(c.rect(x + 1, y + 2, x + 2, y + 3), D); return
    # open oval 4x6
    c.fill(c.rect(x, y + 1, x + 3, y + 4), D); c.fill(c.rect(x + 1, y, x + 2, y + 5), D)
    c.fill(c.rect(x + 1, y + 3, x + 2, y + 4), M)
    if kind == 'flat':         # cold: no shine, heavy lid
        c.fill(c.rect(x, y, x + 3, y + 1), SKIN['shade']); c.fill(c.rect(x - 1, y + 1, x + 4, y + 1), D)
        return
    hx_ = x + 1 + look
    c.pxs([(hx_, y + 1), (hx_ + 1, y + 1), (hx_, y + 2)], HI)       # big shine
    c.px(x + 2 - look, y + 4, HI)                                    # small shine
    c.px(x - 1 if x < 24 else x + 4, y, D)                           # tiny lash flick


def eyes(c, kind='open', look=0, iris=('#2a1f2a', '#5b3d4a')):
    eye(c, EL, EY, kind, look, iris); eye(c, ER, EY, kind, look, iris)


def brows(c, kind, col, y=18):
    # short brows above each eye (mirrored around the face center)
    shapes = {'flat': [(0, 0), (1, 0), (2, 0), (3, 0)], 'worried': [(0, 1), (1, 0), (2, 0), (3, -1)],
              'angry': [(0, -1), (1, 0), (2, 0), (3, 1)], 'up': [(0, -1), (1, -2), (2, -2), (3, -1)]}[kind]
    for dx, dy in shapes:
        c.px(EL + dx, y + dy, col); c.px(ER + 3 - dx, y + dy, col)


def blush(c, strong=False):
    for bx in (13, 31):
        c.pxs([(bx, 28), (bx + 1, 28), (bx + 2, 28)], BLUSH)
        if strong:
            c.pxs([(bx, 29), (bx + 1, 29), (bx + 2, 29)], '#f7b8b2')


def mouth(c, kind, col=MOUTH):
    m = {'smile': [(22, 30), (23, 31), (24, 31), (25, 30)],
         'small': [(23, 30), (24, 30)],
         'open': [(23, 30), (24, 30), (22, 31), (25, 31), (23, 32), (24, 32)],
         'frown': [(22, 31), (23, 30), (24, 30), (25, 31)],
         'wavy': [(21, 31), (22, 30), (23, 31), (24, 30), (25, 31), (26, 30)],
         'smirk': [(22, 31), (23, 31), (24, 31), (25, 30), (26, 29)],
         'flat': [(22, 30), (23, 30), (24, 30), (25, 30)],
         'grin': [(21, 29), (22, 30), (23, 30), (24, 30), (25, 30), (26, 29)]}[kind]
    c.pxs(m, col)
    if kind == 'open':
        c.pxs([(23, 31), (24, 31)], '#e07a82')
    if kind == 'grin':
        c.pxs([(22, 29), (23, 29), (24, 29), (25, 29)], '#ffffff')


def sweat(c, x=38, y=8):
    c.pxs([(x, y), (x, y + 1), (x - 1, y + 2), (x + 1, y + 2), (x - 1, y + 3), (x, y + 3), (x + 1, y + 3), (x, y + 4)], TEAR)
    c.px(x - 1, y + 2, TEAR_L)


def tears(c):
    for x in (EL + 1, ER + 2):
        c.pxs([(x, EY + 6), (x, EY + 7), (x, EY + 8)], TEAR); c.px(x, EY + 9, TEAR_L)


def anger(c, x=37, y=5):
    for dx, dy in [(0, 0), (2, 0), (1, 1), (0, 2), (2, 2), (-1, -1), (3, -1), (-1, 3), (3, 3)]:
        c.px(x + dx, y + dy, '#e2473f')


def sparkle(c):
    for x, y in [(39, 4), (40, 3), (40, 5), (41, 4), (6, 8), (7, 7), (7, 9), (8, 8)]:
        c.px(x, y, '#ffd76e')


def shoulders(c, ramp):
    c.shaded(c.ell(5, 38, 42, 62), ramp[0], ramp[1], ramp[2], shade_w=2)


# ================================================================ characters
def detective(expr):
    c = Canvas(48, 48)
    hb, hl, hs = '#3a2f3d', '#5a4a5e', '#251c28'
    coat = ('#c9a46c', '#e0bf88', '#9c7a4c')
    shoulders(c, coat)
    c.fill(c.poly([(19, 38), (28, 38), (26, 47), (21, 47)]), '#4a5370')
    c.fill(c.poly([(23, 40), (24, 40), (25, 46), (23, 47), (22, 46)]), '#9c3a44')
    c.shaded(c.poly([(14, 36), (20, 38), (22, 47), (16, 47), (12, 41)]), coat[1], '#f0d6a4', coat[0])
    c.shaded(c.poly([(33, 36), (27, 38), (25, 47), (31, 47), (35, 41)]), coat[0], coat[1], coat[2])
    face_base(c)
    # fluffy messy hair + cowlick
    c.shaded(c.ell(8, 2, 39, 24) & c.rect(0, 0, 47, 15), hb, hl, hs, shade_w=2)
    c.fill(c.poly([(10, 12), (37, 12), (37, 18), (34, 15), (31, 19), (28, 15), (25, 18), (22, 15), (19, 18), (16, 15), (13, 18), (10, 16)]), hb)
    c.fill(c.rect(9, 13, 11, 22), hb); c.fill(c.rect(36, 13, 38, 22), hs)
    c.pxs([(26, 1), (27, 0), (28, 0), (29, 1), (29, 2)], hb); c.pxs([(27, 1), (28, 1)], hl)
    for x0, y0 in [(14, 6), (20, 4), (30, 6)]:
        c.pxs([(x0, y0), (x0 + 1, y0), (x0 + 2, y0 + 1)], hl)
    b = hs
    if expr == 'normal':
        eyes(c); brows(c, 'flat', b); mouth(c, 'small'); blush(c)
    elif expr == 'think':
        eyes(c, look=1); brows(c, 'worried', b); mouth(c, 'flat')
        c.pxs([(38, 6), (39, 5), (40, 5), (41, 6), (41, 7), (40, 8), (40, 10)], '#e8e4f2')   # ?
    elif expr == 'surprise':
        eyes(c, 'wide'); brows(c, 'up', b); mouth(c, 'open'); sparkle(c)
    elif expr == 'sharp':
        eyes(c); brows(c, 'angry', b); mouth(c, 'smirk'); blush(c)
        c.pxs([(40, 6), (41, 5), (42, 4)], '#ffd76e')
    c.outline(OUTL)
    return c


def sua(expr):
    c = Canvas(48, 48)
    hb, hl, hs = '#4a3340', '#6e5060', '#2e1f28'
    card = ('#f1e6d2', '#fcf6ea', '#cdbb9e')
    c.shaded(c.poly([(8, 13), (39, 13), (41, 36), (37, 38), (10, 38), (6, 36)]), hs, hb, '#21161d', shade_w=2)  # bob back
    shoulders(c, card)
    c.fill(c.poly([(19, 38), (28, 38), (24, 45)]), '#ffffff')
    c.fill(c.poly([(19, 39), (21, 39), (24, 47), (22, 47)]), '#4a7ad0'); c.fill(c.poly([(28, 39), (26, 39), (24, 47), (25, 47)]), '#4a7ad0')
    c.shaded(c.rect(20, 43, 27, 47), '#f6f8fc', None, '#bcc4d4'); c.fill(c.rect(21, 44, 23, 46), '#9dbbe6')
    face_base(c, ears=False)
    c.shaded(c.ell(7, 2, 40, 27) & c.rect(0, 0, 47, 15), hb, hl, hs, shade_w=2)
    c.fill(c.rect(11, 11, 36, 16), hb)                                     # straight bangs
    c.pxs([(14, 16), (18, 16), (23, 16), (28, 16), (33, 16)], hs)
    c.fill(c.rect(8, 13, 11, 35), hb); c.fill(c.rect(36, 13, 39, 35), hs); c.fill(c.rect(9, 15, 9, 32), hl)
    for x0, y0 in [(16, 5), (22, 4), (28, 5)]:
        c.pxs([(x0, y0), (x0 + 1, y0), (x0 + 2, y0)], hl)
    c.fill(c.rect(30, 10, 34, 11), '#fde08a'); c.px(30, 10, '#ffffff')    # hairpin
    b = hs
    if expr == 'normal':
        eyes(c); brows(c, 'flat', b); mouth(c, 'smile'); blush(c, True)
    elif expr == 'nervous':
        eyes(c, look=-1); brows(c, 'worried', b); mouth(c, 'wavy'); blush(c, True); sweat(c)
    elif expr == 'sad':
        eyes(c, 'closed'); brows(c, 'worried', b); mouth(c, 'frown'); blush(c); tears(c)
    elif expr == 'cold':
        eyes(c, 'flat'); brows(c, 'flat', b); mouth(c, 'smile')
    c.outline(OUTL)
    return c


def boss(expr):
    c = Canvas(48, 48)
    hb, hl, hs = '#3c3440', '#5e5464', '#262028'
    suit = ('#2f3b63', '#46578c', '#1f2746')
    shoulders(c, suit)
    c.fill(c.poly([(19, 38), (28, 38), (26, 47), (21, 47)]), '#1e1e26')   # black turtleneck
    c.fill(c.rect(19, 36, 28, 39), '#2a2a34')
    c.fill(c.poly([(15, 38), (19, 38), (22, 47), (17, 47)]), suit[2]); c.fill(c.poly([(32, 38), (28, 38), (25, 47), (30, 47)]), suit[2])
    c.pxs([(15, 42), (16, 42)], '#e7b64c')                                 # gold pin
    face_base(c)
    # slicked-back hair with grey streak
    c.shaded(c.ell(9, 2, 38, 22) & c.rect(0, 0, 47, 12), hb, hl, hs, shade_w=2)
    c.fill(c.rect(10, 10, 12, 20), hb); c.fill(c.rect(35, 10, 37, 20), hs)
    for x0 in range(14, 35, 4):
        c.pxs([(x0, 5), (x0 + 1, 6), (x0 + 2, 7)], hl)
    c.pxs([(31, 4), (32, 5), (33, 6), (34, 7)], '#a8a2ae')
    b = hs
    if expr == 'normal':
        eyes(c, 'smile'); brows(c, 'flat', b); mouth(c, 'grin')
    elif expr == 'sweat':
        eyes(c, look=1); brows(c, 'worried', b); mouth(c, 'wavy'); sweat(c); sweat(c, 9, 12)
    elif expr == 'angry':
        eyes(c); brows(c, 'angry', b); mouth(c, 'frown'); anger(c)
    c.outline(OUTL)
    return c


def jiho(expr):
    c = Canvas(48, 48)
    hb, hl, hs = '#2c3446', '#465066', '#1a2030'
    hood = ('#7d8597', '#9aa2b4', '#5b6274')
    shoulders(c, hood)
    c.fill(c.poly([(18, 38), (29, 38), (27, 44), (20, 44)]), hood[2])                       # hood opening
    c.pxs([(21, 41), (21, 42), (21, 43), (26, 41), (26, 42), (26, 43)], '#e8e4dc')          # strings
    # headphones around neck
    c.shaded(c.ell(13, 34, 34, 42) & ~c.ell(16, 35, 31, 41), '#3a3f52', '#525a72', '#262a38')
    c.shaded(c.rect(11, 36, 15, 41), '#d9474d', '#f06a6a', '#a8343e'); c.shaded(c.rect(32, 36, 36, 41), '#d9474d', '#f06a6a', '#a8343e')
    face_base(c)
    # messy hair
    c.shaded(c.ell(8, 2, 39, 24) & c.rect(0, 0, 47, 15), hb, hl, hs, shade_w=2)
    c.fill(c.poly([(10, 11), (37, 11), (37, 17), (33, 14), (29, 18), (24, 14), (20, 17), (15, 14), (10, 17)]), hb)
    c.fill(c.rect(9, 12, 11, 23), hb); c.fill(c.rect(36, 12, 38, 23), hs)
    c.pxs([(12, 3), (11, 2), (35, 3), (36, 2), (20, 1), (21, 0)], hb)
    for x0, y0 in [(15, 5), (25, 4)]:
        c.pxs([(x0, y0), (x0 + 1, y0), (x0 + 2, y0 + 1)], hl)
    b = hs
    if expr == 'normal':
        eyes(c); brows(c, 'flat', b); mouth(c, 'flat')
    elif expr == 'annoyed':
        eyes(c, look=1); brows(c, 'angry', b); mouth(c, 'frown')
    elif expr == 'sweat':
        eyes(c, look=-1); brows(c, 'worried', b); mouth(c, 'wavy'); sweat(c)
    # round glasses (drawn after eyes)
    G = '#2a2a38'
    for gx in (EL - 2, ER - 2):
        ring = c.ell(gx, EY - 2, gx + 7, EY + 7) & ~c.ell(gx + 1, EY - 1, gx + 6, EY + 6)
        c.fill(ring, G)
        c.pxs([(gx + 2, EY - 1), (gx + 1, EY)], '#d8e8ff')
    c.pxs([(EL + 5, EY + 1), (EL + 6, EY + 1), (EL + 7, EY + 1), (EL + 8, EY + 1), (ER - 2, EY + 1)], G)
    c.outline(OUTL)
    return c


def sunja(expr):
    c = Canvas(48, 48)
    hb, hl, hs = '#b9b4bf', '#dcd8e0', '#8c8794'
    uni = ('#8fb6d4', '#b2d0e6', '#6a92b2')
    shoulders(c, uni)
    c.fill(c.poly([(19, 38), (28, 38), (24, 44)]), '#f4f1ea')
    c.shaded(c.rect(15, 42, 32, 47), '#6f9a7a', '#8cb595', '#527a5e')       # apron
    c.fill(c.rect(15, 39, 16, 42), '#527a5e'); c.fill(c.rect(31, 39, 32, 42), '#527a5e')
    face_base(c, OLD)
    # short curly perm
    for (cx, cy, r) in [(13, 9, 5), (18, 5, 5), (24, 4, 5), (30, 5, 5), (35, 9, 5), (11, 15, 4), (37, 15, 4), (10, 20, 3), (38, 20, 3)]:
        c.shaded(c.ell(cx - r, cy - r, cx + r, cy + r), hb, hl, hs)
    for (x, y) in [(15, 7), (21, 4), (27, 4), (33, 7), (12, 13), (36, 13)]:
        c.px(x, y, hs)
    c.pxs([(14, 26), (15, 27), (33, 26), (32, 27)], OLD['shade'])            # smile lines
    iris = ('#3a2a2e', '#6a4c52')
    b = hs
    if expr == 'normal':
        eyes(c, 'smile', iris=iris); brows(c, 'flat', b); mouth(c, 'smile'); blush(c)
    elif expr == 'worried':
        eyes(c, iris=iris); brows(c, 'worried', b); mouth(c, 'frown'); blush(c)
    elif expr == 'sad':
        eyes(c, 'closed', iris=iris); brows(c, 'worried', b); mouth(c, 'wavy'); tears(c)
    c.outline(OUTL)
    return c


if __name__ == '__main__':
    rows = [('det', detective, ['normal', 'think', 'surprise', 'sharp']),
            ('sua', sua, ['normal', 'nervous', 'sad', 'cold']),
            ('boss', boss, ['normal', 'sweat', 'angry']),
            ('jiho', jiho, ['normal', 'annoyed', 'sweat']),
            ('sunja', sunja, ['normal', 'worried', 'sad'])]
    S = 150
    sheet = Image.new('RGBA', (4 * (S + 8) + 8, len(rows) * (S + 8) + 8), (40, 44, 66, 255))
    for r, (name, fn, exprs) in enumerate(rows):
        for i, e in enumerate(exprs):
            c = fn(e); p = f'{OUT}/f48_{name}_{e}.png'; c.save(p)
            im = Image.open(p).resize((S, S), Image.NEAREST)
            sheet.paste(im, (8 + i * (S + 8), 8 + r * (S + 8)), im)
    sheet.save(f'{OUT}/preview_portraits.png'); print('ok')
