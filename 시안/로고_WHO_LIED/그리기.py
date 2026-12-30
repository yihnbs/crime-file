"""「WHO LIED?」 타이포 로고 시안 세 가지 → 로고A.png, 로고B.png, 로고C.png (390×226 투명 PNG, 한 칸 = 게임 도트 1)

글꼴 없이 획이 곧은 글자를 직접 그린다. 두 줄의 폭을 똑같이 맞춘다. 게임 폴더에는 아무것도 쓰지 않는다
python -B 그리기.py
"""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).parent
W, H = 390, 226
PHOTO = (381, 39)                                     # 실의 끝: 보드 첫 사진의 압정
CREAM, RED, DARK = '#e9dfc8', '#c92c3c', '#08070f'
LEFT = 36                                             # 메뉴의 ▶ 와 같은 왼쪽 줄
Z = 8                                                 # 8배로 그린 뒤 반 넘게 덮인 칸만 남긴다 (딱딱한 도트 가장자리)


class Pen:
    def __init__(self, w, h):
        self.size = (w, h); self.im = Image.new('L', (w * Z, h * Z)); self.d = ImageDraw.Draw(self.im)

    def poly(self, pts, v=255):
        self.d.polygon([(x * Z, y * Z) for x, y in pts], fill=v)

    def box(self, x0, y0, x1, y1, v=255):
        self.d.rectangle((x0 * Z, y0 * Z, x1 * Z - 1, y1 * Z - 1), fill=v)

    def oval(self, x0, y0, x1, y1, v=255):
        self.d.ellipse((x0 * Z, y0 * Z, x1 * Z - 1, y1 * Z - 1), fill=v)

    def pill(self, x0, y0, x1, y1, r, v=255):
        self.d.rounded_rectangle((x0 * Z, y0 * Z, x1 * Z - 1, y1 * Z - 1), radius=r * Z, fill=v)

    def done(self):
        return self.im.resize(self.size, Image.BOX).point(lambda v: 255 if v > 127 else 0)


def letter(ch, w, h, s, round_=None):
    """획 굵기 s 인 곧은 글자. round_ 를 주면 O, D 의 모서리가 그 반지름인 좁은 글자"""
    p = Pen(w, h)
    if ch == 'W':
        a, b = w * .27, w * .73
        p.poly([(0, 0), (s, 0), (a, h - s * 1.5), (w / 2 - s / 2, 0), (w / 2 + s / 2, 0), (b, h - s * 1.5), (w - s, 0), (w, 0),
                (b + s / 2, h), (b - s / 2, h), (w / 2, s * 1.7), (a + s / 2, h), (a - s / 2, h)])
    elif ch == 'H':
        p.box(0, 0, s, h); p.box(w - s, 0, w, h); p.box(0, (h - s) // 2, w, (h - s) // 2 + s)
    elif ch == 'O':
        if round_:
            p.pill(0, 0, w, h, round_); p.pill(s, s, w - s, h - s, max(1, round_ - s), 0)
        else:
            p.oval(0, 0, w, h); p.oval(s, s, w - s, h - s, 0)
    elif ch == 'L':
        p.box(0, 0, s, h); p.box(0, h - s, w, h)
    elif ch == 'I':
        p.box(0, 0, w, h)
    elif ch == 'E':
        p.box(0, 0, s, h); p.box(0, 0, w, s); p.box(0, (h - s) // 2, w - 3, (h - s) // 2 + s); p.box(0, h - s, w, h)
    elif ch == 'D':
        r = round_ or w * .62
        p.pill(0, 0, w, h, r); p.box(0, 0, w / 2, h); p.pill(s, s, w - s, h - s, max(1, r - s), 0); p.box(s, s, w / 2, h - s, 0)
    elif ch == '?':
        t = min(s, round(w * .34)); bowl = h * .62; x = (w - t) // 2 + 1
        p.d.pieslice((0, 0, w * Z - 1, int(bowl * Z) - 1), 180, 90, fill=255)
        p.oval(t, t, w - t, bowl - t, 0); p.box(0, bowl / 2, w / 2, bowl, 0)
        p.box(x, bowl - t, x + t, h * .74); p.box(x, h - t, x + t, h)
    return p.done()


def line(word, widths, gap, h, s, y, round_=None):
    """한 줄의 마스크(캔버스 크기)와 글자마다의 왼쪽 자리"""
    m = Image.new('L', (W, H)); x = LEFT; at = []
    for ch, w in zip(word, widths):
        m.paste(255, (x, y), letter(ch, w, h, s, round_)); at.append(x); x += w + gap
    return m, at


def paint(lay, mask, color):
    lay.paste(Image.new('RGBA', (W, H), color), (0, 0), mask)


def pin(d, x, y):
    d.rectangle((x - 3, y - 2, x + 3, y + 4), fill='#5a1018'); d.rectangle((x - 3, y - 3, x + 2, y + 2), fill='#e03a44'); d.rectangle((x - 2, y - 2, x - 1, y - 1), fill='#ffb0a8')


def finish(body, p, sag, start_pin=True):
    """한 칸짜리 그림자를 깔고, p 에서 첫 사진의 압정까지 실을 잇는다"""
    lay = Image.new('RGBA', (W, H))
    a = body.getchannel('A')
    for dx, dy in ((1, 1), (2, 2)):
        paint(lay, ImageChops.offset(a, dx, dy), DARK)
    lay.alpha_composite(body)
    d = ImageDraw.Draw(lay); q = PHOTO
    at = lambda k: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k + sag * 4 * k * (1 - k))
    pts = [at(i / 60) for i in range(61)]
    for dy, c in ((3, '#1c0a10'), (1, '#b3202f'), (0, '#ff4a4f')):
        d.line([(x, y + dy) for x, y in pts], fill=c)
    if start_pin:
        pin(d, *p)
    pin(d, *q)
    return lay


# ───────── A. 두 진술: O 와 D 속에 서로 등진 두 사람 ─────────
HEAD = [(.50, 0), (.73, .03), (.91, .14), (.99, .30), (.96, .46), (.83, .59), (.80, .76), (.90, 1), (.36, 1), (.42, .87), (.37, .83),
        (.20, .85), (.13, .80), (.17, .73), (.09, .70), (.14, .66), (.07, .63), (0, .57), (.12, .41), (.10, .29), (.17, .15), (.31, .04)]


def head(x, y, w, h, right=False):
    p = Pen(W, H); p.poly([(x + (1 - u if right else u) * w, y + v * h) for u, v in HEAD])
    return p.done()


def faces():
    body = Image.new('RGBA', (W, H))
    top, at = line('WHO', (96, 62, 70), 6, 84, 22, 14)
    low, lat = line('LIED?', (43, 22, 42, 64, 53), 4, 84, 22, 110)
    ox, dx = at[2], lat[3]
    disc = Pen(W, H); disc.oval(ox, 14, ox + 70, 98)                                       # O 는 속을 채우고 옆얼굴 모양으로 판다
    disc.pill(dx, 110, dx + 64, 194, 40); disc.box(dx, 110, dx + 32, 194)
    paint(body, ImageChops.lighter(top, disc.done()), CREAM)
    paint(body, low.point(lambda v: v), CREAM)
    holes = ImageChops.lighter(head(ox + 14, 25, 43, 62), head(dx + 12, 121, 41, 62, right=True))
    paint(body, holes, '#15121c')
    q = Image.new('L', (W, H)); x = lat[4]; q.paste(255, (x, 110, x + 53, 194))
    paint(body, ImageChops.multiply(low, q), RED)
    return finish(body, (ox + 60, 26), 7)


# ───────── B. 어긋난 말: 두 줄이 한 번씩 비스듬히 베여 밀렸다 ─────────
def sliced():
    body = Image.new('RGBA', (W, H))
    top, _ = line('WHO', (98, 60, 70), 6, 84, 13, 16)
    low, lat = line('LIED?', (42, 13, 42, 60, 47), 9, 84, 13, 112)
    q = Image.new('L', (W, H)); q.paste(255, (lat[4], 0, W, H))
    for mask, y, right in ((top, 16, False), (low, 112, True)):
        a, b = (LEFT - 8, y + 66), (LEFT + 248, y + 50)          # H 의 가로획과 E 의 가운데 획 아래를 얇게 지난다
        up = Image.new('L', (W, H)); ImageDraw.Draw(up).polygon([(0, 0), (0, a[1] + 1), a, b, (W, b[1] - 1), (W, 0)], fill=255)
        keep = q if right else Image.new('L', (W, H))             # 물음표는 베지 않는다
        for part, dx, dy in ((up, -2, -1), (ImageChops.invert(up), 2, 1)):
            piece = ImageChops.multiply(ImageChops.subtract(mask, keep), part)
            moved = Image.new('L', (W, H)); moved.paste(piece, (dx, dy)); paint(body, moved, CREAM)
        paint(body, ImageChops.multiply(mask, keep), RED)
    # 윗줄을 벤 자리의 끝에 압정을 꽂고, 거기서 빨간 실이 보드로 간다
    return finish(body, (LEFT + 241, 67), 4)


# ───────── C. 열쇠구멍: 좁고 긴 글자, O 속이 빨간 열쇠구멍 ─────────
def keyhole():
    body = Image.new('RGBA', (W, H))
    top, at = line('WHO', (84, 52, 58), 8, 96, 17, 8, round_=28)
    low, lat = line('LIED?', (37, 18, 37, 54, 48), 4, 96, 17, 114, round_=26)
    ox = at[2]
    solid = Pen(W, H); solid.pill(ox, 8, ox + 58, 104, 29)
    paint(body, ImageChops.lighter(top, solid.done()), CREAM); paint(body, low, CREAM)
    k = Pen(W, H); k.oval(ox + 14, 28, ox + 44, 58); k.poly([(ox + 23, 52), (ox + 35, 52), (ox + 43, 84), (ox + 15, 84)])
    paint(body, k.done(), RED)
    q = Image.new('L', (W, H)); q.paste(255, (lat[4], 0, W, H))
    paint(body, ImageChops.multiply(low, q), RED)
    return finish(body, (292, 17), 6)                      # 실은 보드 틀의 압정에서 시작한다


if __name__ == '__main__':
    for name, f in zip('ABC', (faces, sliced, keyhole)):
        f().save(HERE / f'로고{name}.png')
