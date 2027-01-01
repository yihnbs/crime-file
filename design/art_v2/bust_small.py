"""대화창 전용 초상화: 머리 크기와 눈 높이를 24명 똑같이 맞춰 assets/bust_<id>_s.png 를 만든다.

입력: interro/<id>.png (2×2 표정). 출력: 126×134 네 칸 (js/busts.js 의 MUG 와 같다).
EYES 는 첫 표정에서 잰 [얼굴 가운데 x, 눈 y, 턱 y] (표정 한 칸을 1024×1024 로 본 좌표).
  python3 bust_small.py          전부 만든다 (_s: 수사 기록, 소문)
  python3 bust_small.py big      대화창의 큰 얼굴을 만든다 (_l)
  python3 bust_small.py marks    잰 자리를 그림에 그어 marks.png 로 (확인용)
원본 bust_<id>.png 는 심문실·수사 기록·보드가 쓰므로 건드리지 않는다.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from sprites_ai import clean, despill

HERE = Path(__file__).parent
ASSETS = HERE.parents[1] / 'game' / 'frontend' / 'assets'
W, H = 126, 134
EYE_Y = 61              # 출력에서 눈이 놓이는 줄. 가장 높은 머리(문지호)도 위에 여백이 남는다
EYE_CHIN = 32.0         # 출력에서 눈~턱 도트 수
STEP = {'jiho': 6.85}   # 손으로 정한 배율 (원본 몇 점 = 도트 하나)
EYES = {
    'sua': (512, 404, 606), 'boss': (512, 386, 616), 'sunja': (514, 452, 652), 'jiho': (512, 432, 650), 'det': (512, 390, 602), 'guard': (512, 390, 602),
    'kim': (512, 394, 598), 'owner': (512, 388, 598), 'yeoreum': (512, 398, 598), 'dain': (512, 396, 600), 'doyun': (512, 396, 602), 'sera': (512, 392, 598),
    'mansu': (512, 390, 594), 'rookie': (512, 392, 600), 'sodam': (512, 398, 602), 'hyesuk': (512, 392, 594), 'eunchan': (512, 390, 602), 'boksun': (514, 442, 642),
    'jeongsik': (512, 392, 590), 'gapsu': (512, 382, 600), 'suncheol': (512, 384, 598), 'malsuk': (512, 392, 592), 'chunho': (512, 392, 604), 'tak': (512, 384, 606),
    'minsanghyeok': (512, 389, 606), 'parkmallye': (511, 392, 596),       # 목격자의 민상혁, 박말례
}


def load(cid):
    """표정 네 칸을 1024×1024 RGB 와 '사람' 마스크로. 배경은 초록 또는 자홍."""
    a = Image.open(HERE / 'interro' / f'{cid}.png').convert('RGB')
    half = a.width // 2
    out = []
    for i in range(2):
        for j in range(2):
            c = np.array(a.crop((j * half, i * half, (j + 1) * half, (i + 1) * half)).resize((1024, 1024), Image.NEAREST)).astype(int)
            r, g, b = c[..., 0], c[..., 1], c[..., 2]
            if c[30, 30, 0] > 180 and c[30, 30, 2] > 180:                # 자홍 배경
                m = ~((r > g + 60) & (b > g + 60) & (r > 150) & (b > 150))
            else:
                m = ~((g > r + 35) & (g > b + 35) & (g > 150))
            m[:20] = m[-20:] = False                                     # 칸 사이 구분선
            m[:, :20] = m[:, -20:] = False
            out.append((c, m))
    return out


def shift(base, other):
    """표정 칸이 첫 칸에서 밀린 만큼 (dx, dy). 얼굴이 튀지 않게 맞춘다."""
    cx, ey = base[0], base[1]
    best = (1e18, 0, 0)
    A = base[2][ey - 200:ey + 260:4, cx - 220:cx + 220:4]
    for dy in range(-48, 49, 4):
        for dx in range(-48, 49, 4):
            B = other[ey - 200 + dy:ey + 260 + dy:4, cx - 220 + dx:cx + 220 + dx:4]
            d = np.abs(A - B).mean() + (abs(dx) + abs(dy)) * 0.02
            if d < best[0]:
                best = (d, dx, dy)
    return best[1], best[2]


def dots(c, m, x0, y0, step):
    """도트 한 칸마다 원본 네모에서 가장 많은 색 (평균을 내지 않아 뭉개지지 않는다). 어두운 선이 지나가면 선을 살린다."""
    out = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        for x in range(W):
            xa, xb = int(x0 + x * step), int(np.ceil(x0 + (x + 1) * step))
            ya, yb = int(y0 + y * step), int(np.ceil(y0 + (y + 1) * step))
            if xa < 0 or ya < 0 or xb > 1024 or yb > 1024:
                continue
            sel = m[ya:yb, xa:xb]
            if sel.mean() < 0.5:
                continue
            px = c[ya:yb, xa:xb][sel]
            lum = px @ (0.3, 0.59, 0.11)
            q = px // 28
            key = q[:, 0] * 100 + q[:, 1] * 10 + q[:, 2]
            vals, n = np.unique(key, return_counts=True)
            most = key == vals[n.argmax()]
            line = lum < np.median(lum[most]) - 42                       # 바탕색보다 뚜렷이 어두운 점 = 선 (안경테, 입)
            pick = line if line.mean() >= 0.27 else most
            out[y, x, :3] = np.median(px[pick], axis=0)
            out[y, x, 3] = 255
    return out


def despill_magenta(d):
    """가장자리에 섞여 든 자홍 배경색 점을 지운다."""
    for _ in range(2):
        al = d[..., 3] > 0
        edge = al & ~(np.roll(al, 1, 0) & np.roll(al, -1, 0) & np.roll(al, 1, 1) & np.roll(al, -1, 1))
        r, g, b = (d[..., k].astype(int) for k in range(3))
        d[edge & (r > g + 40) & (b > g + 40), 3] = 0
    return d


def make(cid):
    cx, ey, chin = EYES[cid]
    # 눈~턱으로 잡되, 귀에서 귀까지는 거의 같아서 너무 벌어지지 않게 묶는다. 문지호만 머리가 큰 그림
    step = STEP.get(cid, float(np.clip((chin - ey) / EYE_CHIN, 6.3, 6.6)))
    frames = load(cid)
    magenta = frames[0][0][30, 30, 0] > 180
    sheet = Image.new('RGBA', (W * 4, H))
    for k, (c, m) in enumerate(frames):
        dx, dy = shift((cx, ey, frames[0][0]), c) if k else (0, 0)
        if max(abs(dx), abs(dy)) >= 48:
            print('  밀림이 끝에 걸림', cid, k, dx, dy)
        d = dots(c, m, cx + dx - W / 2 * step, ey + dy - EYE_Y * step, step)
        d = despill_magenta(d) if magenta else despill(d, bright_only=(cid == 'sunja'))
        sheet.paste(Image.fromarray(clean(d)), (k * W, 0))
    sheet.save(ASSETS / f'bust_{cid}_s.png')
    top = np.where(np.array(sheet)[:, :W, 3].any(axis=1))[0][0]
    print(f'{cid:9s} step {step:.2f}  머리 위 여백 {top}')


def big(cid):
    """대화창 얼굴 → assets/bust_<id>_l.png (126×134 네 칸). 큰 시트 bust_<id>.png 의 점을 줄이지 않고 얼굴 자리만 오려 낸다.
    표정이 바뀔 때 얼굴이 튀지 않게 첫 칸에 맞춰 민다. 문지호만 머리가 커서 턱이 잘리므로 원본에서 조금 작게 다시 찍는다."""
    sheet = Image.new('RGBA', (W * 4, H))
    if cid == 'jiho':
        cx, ey, _ = EYES[cid]; step = 5.3; fr = load(cid); top = int(np.where(fr[0][1].any(axis=1))[0][0])
        for k, (c, m) in enumerate(fr):
            dx, dy = shift((cx, ey, fr[0][0]), c) if k else (0, 0)
            d = despill(dots(c, m, cx + dx - W / 2 * step, top + dy, step), bright_only=False)
            sheet.paste(Image.fromarray(clean(d)), (k * W, 0))
    else:
        src = Image.open(ASSETS / f'bust_{cid}.png').convert('RGBA'); w = json.loads((ASSETS / 'bust_meta.json').read_text()).get(cid, [src.width // 4])[0]; pad = 24
        cells = [Image.new('RGBA', (W + pad * 2, H + pad * 2)) for _ in range(4)]
        for k, c in enumerate(cells):
            c.paste(src.crop((k * w, 0, k * w + w, min(src.height, H + pad))), ((W + pad * 2 - w) // 2, pad))
        a = [np.array(c).astype(int) for c in cells]; ref = a[0][pad + 40:pad + 100, pad + 30:pad + 96, :3]
        for k, c in enumerate(cells):
            best = min(((np.abs(a[k][pad + 40 + y:pad + 100 + y, pad + 30 + x:pad + 96 + x, :3] - ref).mean() + (abs(x) + abs(y)) * 0.1, x, y) for y in range(-16, 17) for x in range(-10, 11)))
            _, x, y = best if k else (0, 0, 0)
            if k and (x or y): print('  민 칸', cid, k, x, y)
            one = c.crop((pad + x, pad + y, pad + x + W, pad + y + H)); sheet.paste(one, (k * W, 0))
    sheet.save(ASSETS / f'bust_{cid}_l.png')


def marks():
    out = Image.new('RGB', (6 * 320, 4 * 320))
    for n, (cid, (cx, ey, chin)) in enumerate(EYES.items()):
        c = load(cid)[0][0]
        im = Image.fromarray(c.astype(np.uint8))
        d = ImageDraw.Draw(im)
        for y in (ey, chin):
            d.line([(cx - 200, y), (cx + 200, y)], fill=(0, 0, 255), width=4)
        d.line([(cx, ey - 100), (cx, chin + 40)], fill=(0, 0, 255), width=4)
        out.paste(im.crop((192, 200, 832, 840)).resize((320, 320)), ((n % 6) * 320, (n // 6) * 320))
    out.save(sys.argv[2])


if __name__ == '__main__':
    if sys.argv[1:2] == ['marks']:
        marks()
    elif sys.argv[1:2] == ['big']:
        for i in (sys.argv[2:] or EYES):
            big(i)
    else:
        for i in (sys.argv[1:] or EYES):
            make(i)
