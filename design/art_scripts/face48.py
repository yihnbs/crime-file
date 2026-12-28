import os
from px import Canvas
from chars import CH, SKIN, OUTL, BLUSH, TEAR, TEAR_L
OUT = '/home/claude/whiteout/assets'
LASH = '#241a20'
EYES = {'boss': ('#100c0e', '#221a1c', '#3a3032'),   # near-black
        'seoha': ('#3a1f18', '#6e3c24', '#a8643a')}  # warm brown
LIP = {'boss': ('#7c3a3e', '#5a262b'), 'seoha': ('#c8686a', '#9c4148')}


def face(who, expr):
    d = CH[who]; c = Canvas(48, 48)
    hb, hl, hs = d['hair']; tb, tl, ts = d['top']
    if who == 'seoha':
        c.shaded(c.poly([(9, 12), (38, 12), (41, 44), (36, 47), (12, 47), (6, 44)]), hs, hb, '#3a1d14', shade_w=2)
    # body
    c.shaded(c.ell(1, 37, 46, 64), tb, tl, ts, shade_w=3)
    if who == 'boss':
        c.fill(c.poly([(19, 37), (28, 37), (24, 47)]), d['shirt'])
        c.fill(c.poly([(22, 38), (25, 38), (26, 44), (24, 47), (22, 44)]), d['tie'])
        c.pxs([(23, 39), (23, 40)], '#d85a52')
        c.fill(c.poly([(17, 37), (20, 37), (23, 47), (20, 47)]), ts); c.fill(c.poly([(27, 37), (30, 37), (27, 47), (24, 47)]), ts)
    if who == 'seoha':
        ab, al, as_ = d['apron']
        c.shaded(c.rect(14, 41, 33, 47), ab, al, as_, shade_w=2)
        c.fill(c.rect(14, 38, 15, 41), as_); c.fill(c.rect(32, 38, 33, 41), as_)
        c.fill(c.rect(20, 37, 27, 38), '#f1ece2')
    # neck
    c.fill(c.rect(19, 30, 28, 38), SKIN['shade']); c.fill(c.rect(19, 30, 28, 32), SKIN['dark'])
    # ears
    c.shaded(c.ell(9, 18, 14, 27), SKIN['base'], None, SKIN['shade']); c.shaded(c.ell(33, 18, 38, 27), SKIN['base'], None, SKIN['shade'])
    c.pxs([(11, 21), (11, 22), (11, 23), (36, 21), (36, 22), (36, 23)], SKIN['dark'])
    # head
    c.shaded(c.ell(11, 5, 36, 35), SKIN['base'], SKIN['light'], SKIN['shade'], shade_w=2)
    pass
    # ---- hair
    if who == 'boss':
        c.shaded(c.ell(10, 2, 37, 22) & c.rect(0, 0, 47, 13), hb, hl, hs, shade_w=2)
        c.fill(c.rect(11, 12, 13, 20), hb); c.fill(c.rect(34, 12, 36, 20), hs)
        c.pxs([(16, 4), (17, 5), (18, 6), (18, 7), (19, 8)], hs)  # part
        for x0, y0 in [(21, 3), (25, 4), (29, 5), (13, 7), (32, 8)]:
            c.pxs([(x0, y0), (x0 + 1, y0), (x0 + 2, y0 + 1)], hl)
        c.pxs([(23, 6), (27, 7), (31, 10), (15, 10)], hs)
    else:
        c.shaded(c.ell(8, 2, 39, 26) & c.rect(0, 0, 47, 15), hb, hl, hs, shade_w=2)
        c.fill(c.poly([(11, 11), (36, 11), (36, 16), (33, 17), (31, 14), (28, 18), (25, 14), (22, 17), (19, 14), (16, 17), (14, 14), (11, 17)]), hb)
        c.pxs([(33, 16), (28, 17), (22, 16), (16, 16)], hs)
        c.fill(c.rect(9, 13, 12, 38), hb); c.fill(c.rect(35, 13, 38, 38), hs); c.fill(c.rect(10, 14, 10, 34), hl)
        for x0, y0 in [(17, 4), (21, 3), (26, 4), (14, 7)]:
            c.pxs([(x0, y0), (x0 + 1, y0), (x0 + 2, y0)], hl)
        c.shaded(c.rect(31, 9, 35, 11), d['clip'], '#fbe08a', '#c99a2e')
    # ---- eyes (6 wide, catchlight top-left)
    D, M, A = EYES[who]
    W = '#fbf7ef'; H = '#ffffff'
    def eye(x, y, look=0, kind='open'):
        if kind == 'closed':
            c.pxs([(x, y + 2), (x + 1, y + 3), (x + 2, y + 3), (x + 3, y + 3), (x + 4, y + 3), (x + 5, y + 2)], LASH); return
        if kind == 'half':  # sad/downcast: lid covers top half
            c.fill(c.rect(x, y + 1, x + 5, y + 1), LASH)
            c.fill(c.rect(x, y + 2, x + 5, y + 3), W)
            c.fill(c.rect(x + 1 + look, y + 2, x + 4 + look, y + 3), M); c.px(x + 2 + look, y + 2, D); c.px(x + 1 + look, y + 2, H)
            return
        c.fill(c.rect(x, y, x + 5, y), LASH); c.px(x - 1 if x < 24 else x + 6, y + 1, LASH)
        c.fill(c.rect(x, y + 1, x + 5, y + 3), W); c.fill(c.rect(x + 1, y + 4, x + 4, y + 4), W)
        ix = x + 1 + look
        c.fill(c.rect(ix, y + 1, ix + 3, y + 4), M)
        c.fill(c.rect(ix, y + 1, ix + 3, y + 1), D); c.fill(c.rect(ix + 1, y + 2, ix + 2, y + 2), D)
        c.pxs([(ix + 1, y + 4), (ix + 2, y + 4)], A)
        c.px(ix, y + 2, H); c.px(ix + 1, y + 1, H)          # big catchlight
        c.px(ix + 3, y + 3, '#e8dcd0')                       # small secondary
        c.pxs([(x + 1, y + 5), (x + 2, y + 5), (x + 3, y + 5), (x + 4, y + 5)], SKIN['shade'])  # lower lid
    brow = hs
    def brows(kind):
        L = {'flat': [(15, 16), (16, 15), (17, 15), (18, 15), (19, 15), (20, 16)],
             'angry': [(15, 14), (16, 14), (17, 15), (18, 15), (19, 16), (20, 17)],
             'worried': [(15, 17), (16, 16), (17, 16), (18, 15), (19, 15), (20, 14)],
             'raised': [(15, 15), (16, 14), (17, 14), (18, 14), (19, 14), (20, 15)]}[kind]
        for x, y in L:
            c.px(x, y, brow); c.px(47 - x, y, brow)
            if who == 'boss': c.px(x, y + 1, brow); c.px(47 - x, y + 1, brow)
    def nose():
        c.pxs([(24, 23), (24, 24), (25, 25), (25, 26)], SKIN['shade']); c.pxs([(23, 27), (25, 27)], SKIN['dark']); c.px(24, 26, SKIN['light'])
    U, Ld = LIP[who]
    def mouth(kind):
        if kind == 'line':        # 찍 그어진 입
            c.fill(c.rect(21, 30, 26, 30), Ld); c.px(20, 31, SKIN['shade']); c.px(27, 31, SKIN['shade'])
        elif kind == 'smirk':     # 사장 영업용 미소: 한쪽만 올라감
            c.fill(c.rect(20, 30, 25, 30), Ld); c.pxs([(26, 29), (27, 28)], Ld); c.px(21, 31, SKIN['shade'])
        elif kind == 'wavy':
            c.pxs([(20, 31), (21, 30), (22, 30), (23, 31), (24, 31), (25, 30), (26, 30), (27, 31)], Ld)
        elif kind == 'grit':      # 이 악문 입
            c.fill(c.rect(20, 29, 27, 32), Ld); c.fill(c.rect(21, 30, 26, 31), '#f4efe6')
            c.pxs([(22, 30), (22, 31), (24, 30), (24, 31)], '#c9c0b4'); c.fill(c.rect(21, 31, 26, 31), '#e6ddd0')
        elif kind == 'soft':      # 서하 부드러운 미소
            c.pxs([(20, 29), (21, 30), (26, 30), (27, 29)], Ld); c.fill(c.rect(22, 30, 25, 31), U); c.fill(c.rect(22, 31, 25, 31), Ld)
            c.pxs([(23, 32), (24, 32)], SKIN['shade'])
        elif kind == 'frown':
            c.pxs([(20, 32), (21, 31), (26, 31), (27, 32)], Ld); c.fill(c.rect(22, 30, 25, 30), Ld)
        elif kind == 'tremble':
            c.pxs([(20, 31), (21, 32), (22, 31), (23, 31), (24, 31), (25, 31), (26, 32), (27, 31)], Ld); c.fill(c.rect(22, 32, 25, 32), U)
    if who == 'boss':
        look = 1 if expr == 'sweat' else 0
        eye(14, 18, look); eye(28, 18, look)
        brows({'angry': 'angry', 'sweat': 'worried', 'smile': 'raised'}.get(expr, 'flat'))
        nose()
        mouth({'smile': 'smirk', 'sweat': 'wavy', 'angry': 'grit'}.get(expr, 'line'))
        # mustache
        c.fill(c.rect(20, 28, 27, 28), hs); c.pxs([(19, 29), (28, 29), (21, 27), (22, 27), (25, 27), (26, 27)], hs)
        # half-rim reading glasses
        G = '#b08a3e'
        c.fill(c.rect(13, 24, 20, 24), G); c.fill(c.rect(27, 24, 34, 24), G); c.pxs([(13, 23), (34, 23), (21, 21), (22, 21), (23, 20), (24, 20), (25, 21), (26, 21)], G)
        if expr == 'sweat':
            for (x, y) in [(39, 7), (8, 13)]:
                c.pxs([(x, y), (x, y + 1), (x - 1, y + 2), (x + 1, y + 2), (x - 1, y + 3), (x, y + 3), (x + 1, y + 3), (x, y + 4)], TEAR)
                c.px(x - 1, y + 2, TEAR_L)
            c.pxs([(18, 9), (18, 10), (22, 8), (22, 9), (26, 8), (26, 9)], '#b6c6ea')
        if expr == 'angry':
            for x, y in [(37, 4), (39, 4), (38, 5), (37, 6), (39, 6), (36, 3), (40, 3), (36, 7), (40, 7)]:
                c.px(x, y, '#e2473f')
            c.pxs([(15, 26), (16, 26), (17, 26), (30, 26), (31, 26), (32, 26)], '#e8877a')
    else:
        if expr == 'sad':
            eye(14, 18, 0, 'half'); eye(28, 18, 0, 'half')
        else:
            eye(14, 18, 0); eye(28, 18, 0)
        brows({'worried': 'worried', 'sad': 'worried'}.get(expr, 'flat'))
        nose()
        mouth({'normal': 'soft', 'worried': 'frown', 'sad': 'tremble'}.get(expr, 'soft'))
        c.pxs([(14, 26), (15, 26), (16, 26), (31, 26), (32, 26), (33, 26)], BLUSH)
        if expr == 'sad':
            for x in (16, 30):
                c.pxs([(x, 24), (x, 25), (x, 26), (x, 27)], TEAR); c.px(x, 28, TEAR_L)
        if expr == 'worried':
            c.pxs([(15, 25), (32, 25)], BLUSH)
    c.outline(OUTL)
    return c


if __name__ == '__main__':
    from PIL import Image
    names = [('boss', e) for e in ('normal', 'smile', 'sweat', 'angry')] + [('seoha', e) for e in ('normal', 'worried', 'sad')]
    sheet = Image.new('RGBA', (len(names) * 210, 210), (201, 178, 138, 255))
    for i, (w, e) in enumerate(names):
        face(w, e).save(f'{OUT}/f48_{w}_{e}.png')
        im = Image.open(f'{OUT}/f48_{w}_{e}.png').resize((192, 192), Image.NEAREST)
        sheet.paste(im, (i * 210 + 9, 9), im)
    sheet.save('/home/claude/whiteout/preview_face48.png'); print('ok')
