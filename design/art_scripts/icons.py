from px import Canvas
OUT = '/home/claude/whiteout/assets'
O = '#1e1621'


def notebook():
    c = Canvas(16, 16)
    c.shaded(c.rect(3, 1, 13, 14), '#a8343e', '#c4505a', '#7a2430')
    c.fill(c.rect(3, 1, 4, 14), '#6a1f2a')
    c.fill(c.rect(6, 4, 11, 6), '#f1ece2'); c.fill(c.rect(6, 5, 11, 5), '#cbbfa6')
    c.fill(c.rect(11, 1, 12, 9), '#f0c34a'); c.px(11, 10, '#f0c34a')
    c.outline(O); return c


def people():
    c = Canvas(16, 16)
    c.shaded(c.ell(8, 2, 13, 7), '#f3c7a1', None, '#dba07f'); c.shaded(c.rect(7, 9, 14, 14), '#4c7a5d', '#64987a', '#355a44')
    c.shaded(c.ell(2, 3, 7, 8), '#f3c7a1', None, '#dba07f'); c.shaded(c.rect(1, 10, 8, 14), '#2f3b61', '#45558a', '#1f2744')
    c.fill(c.rect(8, 2, 13, 3), '#6a3a28'); c.fill(c.rect(2, 3, 7, 4), '#a4a1ad')
    c.outline(O); return c


def mapi():
    c = Canvas(16, 16)
    c.shaded(c.poly([(1, 3), (5, 1), (10, 3), (14, 1), (14, 12), (10, 14), (5, 12), (1, 14)]), '#e8dcc0', '#fbf3df', '#c9b78f')
    c.fill(c.rect(5, 2, 5, 12), '#c9b78f'); c.fill(c.rect(10, 3, 10, 13), '#c9b78f')
    c.pxs([(3, 6), (4, 7), (6, 8), (7, 9), (8, 8)], '#a8343e'); c.pxs([(11, 6), (12, 7), (11, 8), (12, 5)], '#c8453a')
    c.outline(O); return c


def eye():
    c = Canvas(16, 16)
    c.shaded(c.ell(1, 4, 14, 11), '#e9f2fb', '#ffffff', '#b9cbe0')
    c.shaded(c.ell(5, 4, 10, 11), '#3a7bd5', '#6aa2ea', '#25569c')
    c.fill(c.rect(7, 6, 8, 9), '#14213a'); c.px(6, 6, '#ffffff')
    c.outline(O); return c


def snow():
    c = Canvas(12, 12)
    pts = [(5, 0), (5, 1), (5, 2), (5, 3), (5, 4), (5, 5), (5, 6), (5, 7), (5, 8), (5, 9), (5, 10),
           (0, 5), (1, 5), (2, 5), (3, 5), (4, 5), (6, 5), (7, 5), (8, 5), (9, 5), (10, 5),
           (2, 2), (3, 3), (8, 2), (7, 3), (2, 8), (3, 7), (8, 8), (7, 7), (4, 1), (6, 1), (4, 9), (6, 9), (1, 4), (1, 6), (9, 4), (9, 6)]
    c.pxs(pts, '#e9f2fb'); c.outline('#2a3550'); return c


def ticket():
    c = Canvas(16, 16)
    c.shaded(c.rect(1, 4, 14, 11), '#f0c674', '#ffe2a0', '#c99a44')
    c.fill(c.rect(10, 4, 10, 11), '#c99a44'); c.pxs([(10, 5), (10, 7), (10, 9)], '#ffe2a0')
    c.fill(c.rect(3, 6, 7, 6), '#7a4a2f'); c.fill(c.rect(3, 8, 6, 8), '#7a4a2f')
    c.pxs([(12, 6), (13, 7), (12, 8), (13, 9)], '#a8343e')
    c.outline(O); return c


def phone():
    c = Canvas(16, 16)
    c.shaded(c.rect(4, 1, 11, 14), '#3a3f4e', '#555b6e', '#262a35')
    c.fill(c.rect(5, 3, 10, 11), '#8fc8ff'); c.fill(c.rect(6, 5, 9, 6), '#e6f4ff'); c.fill(c.rect(6, 8, 8, 8), '#e6f4ff')
    c.px(7, 13, '#9aa3b4')
    c.outline(O); return c


def lock():
    c = Canvas(16, 16)
    c.pxs([(5, 2), (6, 1), (7, 1), (8, 1), (9, 1), (10, 2), (5, 3), (5, 4), (5, 5), (10, 3), (10, 4), (10, 5)], '#9aa3b4')
    c.shaded(c.rect(3, 6, 12, 14), '#e0b84a', '#f5d77a', '#a8852f')
    c.fill(c.rect(7, 9, 8, 11), '#5b3622')
    c.outline(O); return c


for name, fn in dict(notebook=notebook, people=people, map=mapi, eye=eye, snow=snow, ticket=ticket, phone=phone, lock=lock).items():
    fn().save(f'{OUT}/ic_{name}.png')
print('ok')
