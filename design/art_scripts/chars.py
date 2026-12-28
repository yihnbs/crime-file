import os
from px import Canvas

OUT = '/home/claude/whiteout/assets'
os.makedirs(OUT, exist_ok=True)

SKIN = dict(base='#f3c7a1', light='#fbdcbd', shade='#dba07f', dark='#b8765c')
LASH = '#2a1e24'; IRIS = '#4a3446'; WHITE = '#fbf7ef'; MOUTH = '#9c4148'
BLUSH = '#ef9d93'; TEAR = '#8fc8ff'; TEAR_L = '#e6f4ff'; OUTL = '#1e1621'

CH = {
    'boss': dict(hair=('#a4a1ad', '#c9c6d1', '#75727f'), top=('#2f3b61', '#45558a', '#1f2744'),
                 shirt='#eeeae0', tie='#b83a3a', pants='#1c2236'),
    'seoha': dict(hair=('#6a3a28', '#8c5537', '#47251a'), top=('#c7683f', '#df8659', '#9a4c2c'),
                  apron=('#4c7a5d', '#64987a', '#355a44'), clip='#f0c34a', pants='#4a3428'),
    'me': dict(hair=('#2e2629', '#4a3e42', '#1c1618'), top=('#c8453a', '#e2624f', '#92302a'),
               fur='#f1ece2', hat=('#3a5a9a', '#5277bf', '#27406f'), pants='#2c3550'),
}


# ------------------------------------------------------------------ portraits 32x32
def portrait(who, expr):
    d = CH[who]
    c = Canvas(32, 32)
    hb, hl, hs = d['hair']
    tb, tl, ts = d['top']
    if who == 'seoha':  # long back hair
        c.shaded(c.poly([(6, 8), (25, 8), (27, 29), (24, 31), (8, 31), (4, 29)]), hs, hb, '#3a1d14')
    # body / shoulders
    body = c.ell(1, 24, 30, 42)
    c.shaded(body, tb, tl, ts, shade_w=2)
    if who == 'boss':
        c.fill(c.poly([(13, 24), (18, 24), (16, 31)]), d['shirt'])
        c.fill(c.poly([(15, 25), (16, 25), (17, 29), (16, 31), (14, 29)]), d['tie'])
        c.pxs([(12, 25), (12, 26), (13, 27), (19, 25), (19, 26), (18, 27)], '#1f2744')
    if who == 'seoha':
        ab, al, as_ = d['apron']
        c.shaded(c.rect(10, 27, 21, 31), ab, al, as_)
        c.pxs([(10, 26), (21, 26), (9, 25), (22, 25)], as_)
    # neck
    c.fill(c.rect(13, 20, 18, 25), SKIN['shade'])
    c.pxs([(13, 24), (18, 24), (14, 25), (17, 25)], SKIN['dark'])
    # ears
    c.shaded(c.ell(6, 12, 9, 17), SKIN['base'], None, SKIN['shade'])
    c.shaded(c.ell(22, 12, 25, 17), SKIN['base'], None, SKIN['shade'])
    # head
    head = c.ell(7, 4, 24, 23)
    c.shaded(head, SKIN['base'], SKIN['light'], SKIN['shade'], shade_w=2)
    # hair front
    if who == 'boss':
        cap = c.ell(6, 2, 25, 15) & c.rect(0, 0, 31, 9)
        c.shaded(cap, hb, hl, hs)
        c.fill(c.rect(7, 9, 8, 14), hb); c.fill(c.rect(23, 9, 24, 14), hs)
        c.pxs([(11, 4), (11, 5), (12, 6), (12, 7)], hs)          # side part
        c.pxs([(15, 4), (17, 4), (19, 5), (21, 6), (14, 3), (18, 3)], hl)
        # mustache
        c.fill(c.rect(14, 18, 17, 18), hs); c.pxs([(13, 18), (18, 18)], hb)
        c.pxs([(9, 4), (10, 5), (13, 3), (16, 5), (20, 4), (22, 7)], hs)
    elif who == 'seoha':
        cap = c.ell(5, 2, 26, 17) & c.rect(0, 0, 31, 10)
        c.shaded(cap, hb, hl, hs)
        bangs = c.poly([(7, 8), (24, 8), (24, 11), (21, 12), (19, 10), (17, 12), (14, 10), (12, 12), (9, 10), (7, 12)])
        c.fill(bangs, hb)
        c.pxs([(21, 11), (17, 11), (12, 11)], hs)
        c.fill(c.rect(6, 9, 8, 24), hb); c.fill(c.rect(23, 9, 25, 24), hs)
        c.pxs([(6, 25), (7, 25), (24, 25), (25, 25)], hs)
        c.pxs([(12, 4), (14, 3), (16, 3), (18, 4), (10, 6)], hl)
        c.fill(c.rect(21, 7, 23, 8), d['clip']); c.px(21, 7, '#fbe08a')
    # ---- face features
    def eyes(look=0, closed=False):
        for ex in (10, 19):
            if closed:
                c.pxs([(ex, 14), (ex + 1, 15), (ex + 2, 14)], LASH)
                continue
            c.fill(c.rect(ex, 12, ex + 2, 12), LASH)
            c.fill(c.rect(ex, 13, ex + 2, 14), WHITE)
            ix = ex + 1 + look
            c.fill(c.rect(ix - (1 if look < 0 else 0), 13, ix - (1 if look < 0 else 0) + 1, 14), IRIS)
            c.px(ix - (1 if look < 0 else 0), 13, LASH)
    brow = d['hair'][2]
    def brows(kind):
        if kind == 'flat':
            c.pxs([(10, 10), (11, 10), (12, 10), (19, 10), (20, 10), (21, 10)], brow)
        elif kind == 'angry':
            c.pxs([(10, 9), (11, 10), (12, 11), (19, 11), (20, 10), (21, 9)], brow)
        elif kind == 'worried':
            c.pxs([(10, 11), (11, 10), (12, 9), (19, 9), (20, 10), (21, 11)], brow)
    def mouth(kind):
        m = {
            'flat': [(15, 20), (16, 20)],
            'smile': [(13, 20), (14, 21), (15, 21), (16, 21), (17, 21), (18, 20)],
            'frown': [(13, 21), (14, 20), (15, 20), (16, 20), (17, 20), (18, 21)],
            'wavy': [(13, 21), (14, 20), (15, 21), (16, 20), (17, 21), (18, 20)],
            'small': [(15, 20), (16, 20), (14, 19)],
            'tight': [(14, 20), (15, 20), (16, 20), (17, 20)],
        }[kind]
        c.pxs(m, MOUTH)
    def drop(x, y):
        c.pxs([(x, y), (x, y + 1), (x - 1, y + 2), (x + 1, y + 2), (x, y + 3)], TEAR)
        c.px(x, y + 2, TEAR_L)
        c.pxs([(x - 1, y), (x + 1, y), (x - 2, y + 2), (x + 2, y + 2), (x - 1, y + 3), (x + 1, y + 3), (x, y + 4), (x, y - 1)], OUTL)
    def glasses():
        G = '#b08a3e'
        for gx in (9, 18):
            c.pxs([(gx, 15), (gx + 1, 15), (gx + 2, 15), (gx + 3, 15), (gx + 4, 15), (gx, 14), (gx + 4, 14)], G)
        c.pxs([(14, 13), (15, 13), (16, 13), (17, 13)], G)

    if who == 'boss':
        look = {'sweat': 1}.get(expr, 0)
        eyes(look)
        brows({'angry': 'angry', 'sweat': 'worried'}.get(expr, 'flat'))
        glasses()
        mouth({'smile': 'smile', 'sweat': 'wavy', 'angry': 'frown'}.get(expr, 'tight'))
        c.px(16, 16, SKIN['shade']); c.px(16, 17, SKIN['dark'])
        if expr == 'sweat':
            drop(26, 5); drop(4, 9)
            c.pxs([(13, 6), (15, 6), (17, 6)], '#a9bde8')
        if expr == 'angry':
            c.pxs([(23, 3), (25, 3), (24, 4), (23, 5), (25, 5)], '#e2473f')
            c.pxs([(10, 17), (11, 17), (20, 17), (21, 17)], '#e8877a')
    else:
        closed = expr == 'sad'
        eyes(0, closed)
        brows({'worried': 'worried', 'sad': 'worried'}.get(expr, 'flat'))
        mouth({'normal': 'small', 'worried': 'frown', 'sad': 'frown', 'smile': 'smile'}.get(expr, 'small'))
        c.px(16, 17, SKIN['shade'])
        c.pxs([(10, 16), (11, 16), (20, 16), (21, 16)], BLUSH)
        if expr == 'sad':
            c.pxs([(11, 16), (11, 17), (20, 16), (20, 17)], TEAR); c.pxs([(11, 18), (20, 18)], TEAR_L)
    c.outline(OUTL)
    return c


# ------------------------------------------------------------------ map sprites 16x24
def sprite(who, frame=0):
    d = CH[who]
    c = Canvas(16, 24)
    hb, hl, hs = d['hair']
    tb, tl, ts = d['top']
    if who == 'seoha':
        c.shaded(c.rect(2, 5, 13, 15), hs, hb)
    # legs
    c.fill(c.rect(4, 20, 6, 22), d['pants']); c.fill(c.rect(9, 20, 11, 22), d['pants'])
    c.fill(c.rect(4, 23, 6, 23), '#2a1e24'); c.fill(c.rect(9, 23, 11, 23), '#2a1e24')
    # body + arms
    c.shaded(c.rect(3, 13, 12, 20), tb, tl, ts)
    c.shaded(c.rect(1, 14, 2, 18), tb, tl, ts); c.shaded(c.rect(13, 14, 14, 18), tb, tl, ts)
    c.fill(c.rect(1, 19, 2, 19), SKIN['base']); c.fill(c.rect(13, 19, 14, 19), SKIN['shade'])
    if who == 'boss':
        c.fill(c.poly([(6, 13), (9, 13), (7, 17)]), d['shirt'])
        c.pxs([(7, 14), (7, 15), (8, 14), (8, 15), (7, 16)], d['tie'])
    if who == 'seoha':
        ab, al, as_ = d['apron']
        c.shaded(c.rect(4, 15, 11, 20), ab, al, as_)
    if who == 'me':
        c.fill(c.rect(3, 13, 12, 13), d['fur']); c.pxs([(7, 15), (7, 16), (7, 17), (7, 18)], '#92302a')
    # head
    c.shaded(c.ell(1, 1, 14, 14), SKIN['base'], SKIN['light'], SKIN['shade'])
    if who == 'boss':
        c.shaded(c.ell(1, 0, 14, 10) & c.rect(0, 0, 15, 5), hb, hl, hs)
        c.pxs([(1, 6), (1, 7), (14, 6), (14, 7)], hs)
        c.pxs([(4, 11), (5, 11), (6, 11), (9, 11), (10, 11), (11, 11), (7, 10), (8, 10)], '#b08a3e')
        c.pxs([(6, 12), (7, 12), (8, 12), (9, 12)], hs)
    elif who == 'seoha':
        c.shaded(c.ell(0, 0, 15, 12) & c.rect(0, 0, 15, 6), hb, hl, hs)
        c.fill(c.poly([(2, 4), (13, 4), (13, 6), (11, 7), (9, 5), (7, 7), (5, 5), (2, 7)]), hb)
        c.fill(c.rect(1, 5, 2, 12), hb); c.fill(c.rect(13, 5, 14, 12), hs)
        c.pxs([(11, 3), (12, 3)], d['clip'])
    else:
        hb2, hl2, hs2 = d['hat']
        c.shaded(c.ell(0, -1, 15, 11) & c.rect(0, 0, 15, 5), hb2, hl2, hs2)
        c.fill(c.rect(1, 5, 14, 5), d['fur']); c.pxs([(7, 0), (8, 0)], '#f1ece2')
        c.pxs([(1, 6), (1, 7), (14, 6), (14, 7)], hb)
    # eyes
    c.fill(c.rect(5, 9, 5, 10), LASH); c.fill(c.rect(10, 9, 10, 10), LASH)
    if who == 'seoha':
        c.pxs([(4, 11), (11, 11)], BLUSH)
    c.outline(OUTL)
    return c


if __name__ == '__main__':
    for who, exprs in {'boss': ['normal', 'smile', 'sweat', 'angry'], 'seoha': ['normal', 'worried', 'sad']}.items():
        for e in exprs:
            portrait(who, e).save(f'{OUT}/face_{who}_{e}.png')
    for who in ['boss', 'seoha', 'me']:
        sprite(who).save(f'{OUT}/spr_{who}.png')
    # contact sheet for review
    from PIL import Image
    files = sorted(f for f in os.listdir(OUT) if f.startswith(('face_', 'spr_')))
    sheet = Image.new('RGBA', (len(files) * 200, 200), (40, 34, 52, 255))
    for i, f in enumerate(files):
        im = Image.open(f'{OUT}/{f}')
        s = 160 // max(im.size)
        im = im.resize((im.size[0] * s, im.size[1] * s), Image.NEAREST)
        sheet.paste(im, (i * 200 + 20, 20), im)
    sheet.save('/home/claude/whiteout/preview_chars.png')
    print(files)


# ------------------------------------------------------------------ player walk cycle
def walker(view, frame):
    """view: down | up | side(right). frame: 0 stand, 1 step A, 2 step B."""
    d = CH['me']; tb, tl, ts = d['top']; hb2, hl2, hs2 = d['hat']; hb = d['hair'][0]
    c = Canvas(16, 24)
    bob = 0 if frame == 0 else 1  # body dips on steps
    # legs
    if view == 'side':
        if frame == 0:
            legs = [(6, 8)]
        elif frame == 1:
            legs = [(3, 5), (9, 11)]
        else:
            legs = [(5, 7), (8, 10)]
        for x0, x1 in legs:
            c.fill(c.rect(x0, 20, x1, 22), d['pants']); c.fill(c.rect(x0, 23, x1 + (1 if view == 'side' else 0), 23), '#2a1e24')
    else:
        ly = {0: (22, 22), 1: (21, 22), 2: (22, 21)}[frame]
        c.fill(c.rect(4, 20, 6, ly[0]), d['pants']); c.fill(c.rect(4, ly[0] + 1, 6, ly[0] + 1), '#2a1e24')
        c.fill(c.rect(9, 20, 11, ly[1]), d['pants']); c.fill(c.rect(9, ly[1] + 1, 11, ly[1] + 1), '#2a1e24')
    # body
    if view == 'side':
        c.shaded(c.rect(4, 13 + bob, 11, 20), tb, tl, ts)
        sw = {0: 0, 1: -2, 2: 2}[frame]
        c.shaded(c.rect(7 + sw, 14 + bob, 8 + sw, 18 + bob), tl, None, ts)
        c.fill(c.rect(7 + sw, 19 + bob, 8 + sw, 19 + bob), SKIN['base'])
        c.fill(c.rect(4, 13 + bob, 6, 13 + bob), d['fur'])
    else:
        c.shaded(c.rect(3, 13 + bob, 12, 20), tb, tl, ts)
        ay = {0: (0, 0), 1: (1, -1), 2: (-1, 1)}[frame]
        c.shaded(c.rect(1, 14 + bob + ay[0], 2, 18 + bob + ay[0]), tb, tl, ts)
        c.shaded(c.rect(13, 14 + bob + ay[1], 14, 18 + bob + ay[1]), tb, tl, ts)
        c.fill(c.rect(1, 19 + bob + ay[0], 2, 19 + bob + ay[0]), SKIN['base'])
        c.fill(c.rect(13, 19 + bob + ay[1], 14, 19 + bob + ay[1]), SKIN['shade'])
        if view == 'down':
            c.fill(c.rect(3, 13 + bob, 12, 13 + bob), d['fur']); c.pxs([(7, 15 + bob), (7, 16 + bob), (7, 17 + bob), (7, 18 + bob)], '#92302a')
        else:
            c.fill(c.rect(3, 13 + bob, 12, 14 + bob), d['fur']); c.fill(c.rect(4, 15 + bob, 11, 15 + bob), ts)
    # head
    hy = bob
    if view == 'down':
        c.shaded(c.ell(1, 1 + hy, 14, 14 + hy), SKIN['base'], SKIN['light'], SKIN['shade'])
        c.shaded(c.ell(0, -1 + hy, 15, 11 + hy) & c.rect(0, 0, 15, 5 + hy), hb2, hl2, hs2)
        c.fill(c.rect(1, 5 + hy, 14, 5 + hy), d['fur'])
        c.pxs([(1, 6 + hy), (1, 7 + hy), (14, 6 + hy), (14, 7 + hy)], hb)
        c.fill(c.rect(5, 9 + hy, 5, 10 + hy), LASH); c.fill(c.rect(10, 9 + hy, 10, 10 + hy), LASH)
    elif view == 'up':
        c.shaded(c.ell(1, 1 + hy, 14, 14 + hy), hb, d['hair'][1], d['hair'][2])
        c.shaded(c.ell(0, -1 + hy, 15, 11 + hy) & c.rect(0, 0, 15, 7 + hy), hb2, hl2, hs2)
        c.fill(c.rect(1, 7 + hy, 14, 7 + hy), d['fur'])
    else:
        c.shaded(c.ell(2, 1 + hy, 14, 14 + hy), SKIN['base'], SKIN['light'], SKIN['shade'])
        c.fill(c.rect(2, 6 + hy, 4, 10 + hy) & c.ell(2, 1 + hy, 14, 14 + hy), hb); c.pxs([(5, 6 + hy), (5, 7 + hy)], hb)
        c.shaded(c.ell(1, -1 + hy, 15, 11 + hy) & c.rect(0, 0, 15, 5 + hy), hb2, hl2, hs2)
        c.fill(c.rect(2, 5 + hy, 14, 5 + hy), d['fur'])
        c.fill(c.rect(11, 9 + hy, 11, 10 + hy), LASH)
        c.px(14, 11 + hy, SKIN['shade'])
    c.outline(OUTL)
    return c


if __name__ == '__main__':
    for v in ('down', 'up', 'side'):
        for f in (0, 1, 2):
            walker(v, f).save(f'{OUT}/me_{v}_{f}.png')
    from PIL import Image
    sheet = Image.new('RGBA', (9 * 90, 120), (40, 34, 52, 255))
    i = 0
    for v in ('down', 'up', 'side'):
        for f in (0, 1, 2):
            im = Image.open(f'{OUT}/me_{v}_{f}.png').resize((64, 96), Image.NEAREST)
            sheet.paste(im, (i * 90 + 13, 12), im); i += 1
    sheet.save('/home/claude/whiteout/preview_walk.png')
    print('walk ok')
