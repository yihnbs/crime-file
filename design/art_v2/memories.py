"""기억 장면 (640×360). scenes/ 의 원본에서 ✦ 를 지우고 줄인다. python memories.py [저장 폴더] -> m1~m8, end_*.png

w_shoe, w_button, w_phone, w_end_visitor, w_end_bruise 는 아직 없다. 그 자리는 있는 그림을 자르고 덧그린 임시 그림이다.
scenes/ 에 그 이름으로 그림이 들어오면 다시 돌리기만 하면 저절로 바뀐다.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import wm
from extras_final import HERE, WM_STAND

W, H = 640, 360
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / 'game/frontend/assets/witness'
T = wm.template(HERE / 'out' / 'Gemini_Generated_Image_pr9cjipr9cjipr9c.png', *WM_STAND)
hx = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def clean(name):
    """✦ 를 지운 원본. 없으면 None"""
    p = HERE / 'scenes' / f'{name}.png'
    if not p.exists():
        return None
    a = np.array(Image.open(p).convert('RGB'))
    h, w = a.shape[:2]
    if (w, h) == (1344, 756):
        _, y, x = wm.locate(a, T, range(h - 160, h - 60), range(w - 160, w - 60)); a = wm.unblend(a, T, y, x).astype(np.uint8); print(name, '✦', y, x)
    return Image.fromarray(a)


def fit(im, box=None):
    """box(원본 좌표 x, y, 폭)를 16:9 로 잘라 640×360 으로. 색을 줄여 도트를 또렷하게"""
    w, h = im.size
    x, y, bw = box or (0, 0, w)
    im = im.crop((x, y, x + bw, y + round(bw * 9 / 16))).resize((W, H), Image.BOX if bw >= W else Image.NEAREST)
    return im.quantize(96, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB')


def rough(im, box, k=4):
    """크게 당겨 쓸 때: 도트 한 칸을 k 픽셀로 맞춘다"""
    x, y, bw = box
    s = im.crop((x, y, x + bw, y + round(bw * 9 / 16))).resize((W // k, H // k), Image.BOX).quantize(40, dither=Image.NONE).convert('RGB')
    return s.resize((W, H), Image.NEAREST)


def gloom(im):
    """핏기 없는 색으로. 누구 손인지, 무엇을 하는 손인지 한눈에 안 보이게"""
    a = np.array(im).astype(float); g = a.mean(axis=2, keepdims=True); a = (g * .62 + a * .38) * np.array([.74, .86, 1.0])
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


class Pen:
    """k 픽셀짜리 도트로 덧그린다"""
    def __init__(self, im, k=4):
        self.im, self.k = im, k
        self.a = np.array(im)

    def poly(self, pts, col):
        from PIL import ImageDraw
        m = Image.new('L', (W // self.k, H // self.k)); ImageDraw.Draw(m).polygon(pts, fill=255)
        self.mask(np.array(m) > 0, col)

    def mask(self, m, col):
        self.a[np.kron(m, np.ones((self.k, self.k), bool))[:H, :W]] = hx(col)

    def rect(self, x0, y0, x1, y1, col):
        k = self.k; self.a[y0 * k:(y1 + 1) * k, x0 * k:(x1 + 1) * k] = hx(col)

    def done(self):
        return Image.fromarray(self.a)


def button(hold):
    p = Pen(rough(hold, (588, 372, 190)))
    for r, col in ((9, '#1c1016'), (8, '#8a5a34'), (6, '#b67c48'), (5, '#8a5a34')):
        yy, xx = np.mgrid[0:90, 0:160]; p.mask((xx - 112) ** 2 + (yy - 24) ** 2 <= r * r, col)
    for x, y in ((110, 22), (113, 22), (110, 25), (113, 25)):
        p.rect(x, y, x + 1, y + 1, '#1c1016')
    for i in range(16):
        p.rect(104 - i, 30 + i // 2 + (i % 4 == 0), 104 - i, 30 + i // 2, '#e8c9a0')
    return p.done()


def shoe(hold):
    """붙잡은 손 위로 내려오는 작업화"""
    p = Pen(rough(hold, (612, 268, 300)))
    p.poly([(44, -2), (92, -2), (94, 26), (108, 34), (111, 47), (32, 47), (34, 24)], '#0b0a10')
    p.poly([(47, -2), (89, -2), (91, 27), (105, 35), (107, 41), (36, 41), (38, 24)], '#3a2c28')
    p.poly([(47, -2), (64, -2), (62, 24), (44, 38), (37, 38), (39, 24)], '#54403a')
    p.rect(34, 41, 109, 45, '#1b1719')
    for x in (46, 64, 82):
        p.rect(x, 43, x + 9, 46, '#4d4a4e')                              # 바닥의 굵은 줄 셋
    for y in (6, 13, 20):
        p.rect(69, y, 86, y, '#8d7a63'); p.rect(69, y + 1, 86, y + 1, '#1b1719')
    return p.done()


def phone():
    """어두운 골목에서 켠 휴대폰. 글자는 게임이 얹는다"""
    k = 4; w, h = W // k, H // k; yy, xx = np.mgrid[0:h, 0:w]
    B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16
    d = np.clip(1 - np.hypot((xx - 80) / 1.5, yy - 42) / 62, 0, 1) * 3; lv = np.floor(d + B[yy % 4, xx % 4]).astype(int).clip(0, 3)
    a = np.array([hx(c) for c in ('#060913', '#0c1526', '#14253c', '#1e3a54')], np.uint8)[lv]
    p = Pen(Image.fromarray(np.kron(a, np.ones((k, k, 1), np.uint8))), k)
    skin, dark, out = '#d9a07c', '#a86f56', '#1a0f14'
    p.poly([(40, 92), (44, 58), (52, 44), (60, 46), (62, 92)], out); p.poly([(42, 92), (46, 60), (53, 47), (59, 49), (60, 92)], skin)
    p.poly([(120, 92), (116, 58), (108, 44), (100, 46), (98, 92)], out); p.poly([(118, 92), (114, 60), (107, 47), (101, 49), (100, 92)], skin)
    p.rect(54, 6, 106, 86, out); p.rect(55, 7, 105, 85, '#2a3350'); p.rect(57, 11, 103, 80, '#dfe9f3'); p.rect(57, 11, 103, 18, '#b9cbe0'); p.rect(77, 82, 83, 83, '#5a6890')
    p.poly([(48, 60), (58, 54), (64, 60), (62, 67), (50, 74)], out); p.poly([(49, 62), (58, 56), (62, 60), (60, 65), (50, 72)], skin); p.rect(58, 57, 61, 60, '#f0c6a8')
    p.poly([(112, 60), (102, 54), (96, 60), (98, 67), (110, 74)], out); p.poly([(111, 62), (102, 56), (98, 60), (100, 65), (110, 72)], skin); p.rect(99, 57, 102, 60, '#f0c6a8')
    return p.done()


def bruise(card):
    """사건 카드의 손 그림(240×160)을 이불 위에. 멍은 굵은 줄 셋"""
    k = 4; w, h = W // k, H // k; yy, xx = np.mgrid[0:h, 0:w]
    a = np.zeros((h, w, 3), np.uint8); a[:] = hx('#a9bcc9')
    fold = ((xx + yy * 2) % 37 < 3); a[fold] = hx('#8fa4b5'); a[(xx + yy * 2) % 37 == 3] = hx('#c6d5de')
    a[yy < 14] = hx('#1b2c48'); a[(yy >= 14) & (yy < 17)] = hx('#5f7f95')
    hand = np.array(card.convert('RGB').crop((84, 66, 146, 160)).resize((62, 94), Image.NEAREST)).astype(int)
    skin = (hand[..., 0] > hand[..., 2] + 18) & (hand[..., 0] > 60)
    from scipy import ndimage as nd
    lab, n = nd.label(skin); big = nd.binary_fill_holes(lab == 1 + np.argmax(nd.sum(skin, lab, range(1, n + 1))))
    warm = np.where((hand[..., 1:2] < 70), np.array([[[176, 122, 104]]]), hand).astype(np.uint8)      # 카드의 피 묻은 손끝을 맨살로
    big, warm = big[:88], warm[:88]
    y0, x0 = 90 - big.shape[0] + 8, 48
    for y in range(big.shape[0]):
        for x in range(big.shape[1]):
            yy2 = y + y0
            if 0 <= yy2 < h and nd is not None:
                if big[y, x]: a[yy2, x + x0] = warm[y, x]
    edge = nd.binary_dilation(big, iterations=1) & ~big
    for y, x in np.argwhere(edge):
        if y + y0 < h: a[y + y0, x + x0] = hx('#3b2530')
    p = Pen(Image.fromarray(np.kron(a, np.ones((k, k, 1), np.uint8))), k)
    m = np.hypot((xx - 85) / 1.25, yy - 66) + (yy * 7 + xx * 3) % 5 * .35
    for lim, col in ((11, '#9a6a78'), (9.2, '#7d4a6c')):
        p.mask((m < lim) & np.pad(big, ((y0, max(0, h - y0 - big.shape[0])), (x0, w - x0 - big.shape[1])))[:h], col)
    for x in (77, 83, 89):                                               # 굵은 줄 셋
        p.rect(x, 60, x + 2, 71, '#3f2148')
    return p, big, (y0, x0)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    roof, fight, hold, hood = (clean(n) for n in ('w_roof', 'w_fight', 'w_hold', 'w_extra_hood'))
    cx, cy, cw = 0, 75, 1344                                              # 두건 그림은 위아래 까만 띠를 뺀다
    art = {
        'm1': fit(roof), 'm2': fit(fight), 'm7': fit(hold), 'm6': rough(hold, (330, 330, 360), 2), 'm3': gloom(rough(hold, (632, 296, 176), 4)),
        'm8a': fit(hood.crop((150, 78, 150 + 1066, 678))),
        'm5': button(hold), 'm8': shoe(hold), 'm4': phone(),
    }
    for key, name in (('m5', 'w_button'), ('m8', 'w_shoe'), ('m4', 'w_phone'), ('end_visitor', 'w_end_visitor'), ('end_bruise', 'w_end_bruise')):
        im = clean(name)
        if im: art[key] = fit(im)
    if 'end_bruise' not in art:
        p, _, _ = bruise(Image.open(HERE.parents[1] / 'game/frontend/assets/cases/witness.png')); art['end_bruise'] = p.done()
    for k, im in art.items():
        im.save(OUT / f'{k}.png')


if __name__ == '__main__':
    main()
