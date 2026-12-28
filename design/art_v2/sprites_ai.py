"""AI가 만든 3×3 스프라이트 시트(초록 배경)를 게임용 시트로 바꾼다.

입력: sprites_ai/<id>.png  (1024×1024, 행=정면/뒷모습/옆모습(오른쪽), 열=대기/걸음1/걸음2)
출력: out/spr_<id>.png      (FW×FH 프레임 3×3, 행 순서 정면/옆/뒤 — 게임의 ROW 규칙)

순서: 초록 키잉 → 도트 격자(약 8px) 위상 찾기 → 칸마다 최빈색으로 원래 도트 복원
     → 모든 프레임 공통 영역으로 자르기(발 기준 정렬) → 목표 높이로 축소 → 외곽선 정리
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent
SRC = HERE / 'sprites_ai'
OUT = HERE / 'out'
ROWS_IN = ['down', 'up', 'side']           # AI 시트 행 순서
ROWS_OUT = ['down', 'side', 'up']          # 게임 시트 행 순서
INK = (13, 15, 30)
KEEP_GREEN = {'sunja'}                     # 옷이 초록이라 가장자리 초록을 지우면 안 되는 인물
GRID = 8                                   # AI 그림에서 도트 한 칸 크기(px)


def key_mask(a):
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    return ~((g > r + 35) & (g > b + 35) & (g > 150))   # 초록 배경·초록 워터마크 제거


def grid_phase(a, mask, size=8):
    """도트 격자 시작 위치(y, x)를 찾는다. 경계(색이 바뀌는 곳)가 격자선에 가장 많이 걸리는 위상."""
    lum = a.mean(axis=2)
    gy = (np.abs(np.diff(lum, axis=0)) * mask[1:]).sum(axis=1)   # 행 경계 세기
    gx = (np.abs(np.diff(lum, axis=1)) * mask[:, 1:]).sum(axis=0)
    py = max(range(size), key=lambda o: gy[o::size].sum())
    px = max(range(size), key=lambda o: gx[o::size].sum())
    return (py + 1) % size, (px + 1) % size


def to_dots(a, mask, size, offy, offx):
    """size×size 칸마다 가운데 쪽 색을 대표값으로 (가장자리 번짐 회피)."""
    h = (a.shape[0] - offy) // size
    w = (a.shape[1] - offx) // size
    out = np.zeros((h, w, 4), np.uint8)
    c0, c1 = size // 4, size - size // 4
    for y in range(h):
        for x in range(w):
            ys, xs = offy + y * size, offx + x * size
            m = mask[ys + c0:ys + c1, xs + c0:xs + c1]
            if m.mean() < 0.5:
                continue
            px = a[ys + c0:ys + c1, xs + c0:xs + c1][m]
            out[y, x, :3] = np.median(px, axis=0)
            out[y, x, 3] = 255
    return out


def clean(d):
    """한 점짜리 구멍/잡티 제거."""
    al = d[..., 3] > 0
    n = sum(np.roll(np.roll(al, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - al
    d[al & (n <= 1), 3] = 0
    return d


def outline(d):
    """바깥 테두리를 진한 잉크색으로 (밤 배경에서 실루엣이 읽히게)."""
    al = d[..., 3] > 0
    edge = al & ~(np.roll(al, 1, 0) & np.roll(al, -1, 0) & np.roll(al, 1, 1) & np.roll(al, -1, 1))
    lum = d[..., :3].mean(axis=2)
    dark = edge & (lum > 60)
    d[dark, :3] = (d[dark, :3] * 0.35 + np.array(INK) * 0.65).astype(np.uint8)
    return d


def shrink(d, fh):
    """원래 도트 높이 → fh 로. 투명도는 문턱값, 색은 영역 평균 후 원본 팔레트로 맞춤."""
    h, w = d.shape[:2]
    fw = max(1, round(w * fh / h))
    img = Image.fromarray(d, 'RGBA')
    rgb = np.array(img.convert('RGB').resize((fw, fh), Image.BOX))
    al = np.array(img.getchannel('A').resize((fw, fh), Image.BOX)) > 110
    pal = d[d[..., 3] > 0][:, :3].reshape(-1, 3)
    pal = np.unique(pal, axis=0)
    out = np.zeros((fh, fw, 4), np.uint8)
    flat = rgb.reshape(-1, 3).astype(int)
    idx = ((flat[:, None, :] - pal[None, :, :].astype(int)) ** 2).sum(-1).argmin(1)
    out[..., :3] = pal[idx].reshape(fh, fw, 3)
    out[..., 3] = al * 255
    return out


def despill(d, bright_only=False):
    """가장자리에 남은 초록빛 점(배경이 섞인 것)을 지운다. 안쪽 초록(앞치마 등)은 둔다."""
    for _ in range(2):
        al = d[..., 3] > 0
        edge = al & ~(np.roll(al, 1, 0) & np.roll(al, -1, 0) & np.roll(al, 1, 1) & np.roll(al, -1, 1))
        r, g, b = (d[..., k].astype(int) for k in range(3))
        greenish = (g > r + 12) & (g > b + 12)
        if bright_only:                      # 옷이 초록인 인물: 주변에 초록이 없는 외톨이 초록 점만
            gn = sum(np.roll(np.roll(greenish & al, dy, 0), dx, 1)
                     for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
            greenish &= (gn <= 1) | (g > 120)
        d[edge & greenish, 3] = 0
    return d


def carve_keep(imgs, n, axis):
    """n개의 줄(axis=0) 또는 칸(axis=1)을 뺀다. 이웃과 가장 비슷한 것부터 — 눈처럼 변화가 큰 줄은 남는다."""
    size = imgs[0].shape[axis]
    if n <= 0:
        return np.arange(size)
    cost = np.zeros(size)
    for im in imgs:
        a = im.astype(int)
        a = a if axis == 0 else a.transpose(1, 0, 2)
        diff = np.abs(a[1:, :, :3] - a[:-1, :, :3]).sum(axis=(1, 2)) + np.abs(a[1:, :, 3] - a[:-1, :, 3]).sum(axis=1) * 2
        cost[1:] += diff
    cost[0] = cost[-1] = np.inf
    dropped = set()
    for i in np.argsort(cost, kind='stable'):
        if len(dropped) >= n:
            break
        if np.isinf(cost[i]) or (i - 1) in dropped or (i + 1) in dropped:
            continue
        dropped.add(int(i))
    return np.array([i for i in range(size) if i not in dropped])


def trim(d):
    """좌우 빈 칸 제거."""
    xs = np.where((d[..., 3] > 0).any(axis=0))[0]
    return d[:, xs.min():xs.max() + 1] if len(xs) else d


def convert(cid, fh=None, fw_out=16, fh_out=24):
    a = np.array(Image.open(SRC / f'{cid}.png').convert('RGB'))
    mask = key_mask(a)
    H, W = mask.shape
    cells = {}
    for i, row in enumerate(ROWS_IN):
        for j in range(3):
            ca = a[i * H // 3:(i + 1) * H // 3, j * W // 3:(j + 1) * W // 3]
            cm = mask[i * H // 3:(i + 1) * H // 3, j * W // 3:(j + 1) * W // 3]
            oy, ox = grid_phase(ca, cm, GRID)
            cells[(row, j)] = clean(to_dots(ca, cm, GRID, oy, ox))
    # 모든 프레임 공통 크기: 발(맨 아래)과 가로 중심 기준
    frames = {}
    for k, d in cells.items():
        ys, xs = np.where(d[..., 3] > 0)
        frames[k] = (d, ys.min(), ys.max(), xs.min(), xs.max())
    tall = max(f[2] - f[1] + 1 for f in frames.values())
    target = fh or tall
    half = max(f[4] - f[3] for f in frames.values()) // 2 + 2
    crops = {}
    for (row, j), (d, y0, y1, x0, x1) in frames.items():
        ref = frames[(row, 0)]                  # 대기 프레임 중심 → 걸음 프레임이 흔들리지 않음
        cx = (ref[3] + ref[4]) // 2
        c = np.zeros((tall, half * 2, 4), np.uint8)
        src = d[max(0, y1 + 1 - tall):y1 + 1, max(0, cx - half):cx + half]
        c[tall - src.shape[0]:, :src.shape[1]] = src
        crops[(row, j)] = c if cid in KEEP_GREEN else despill(c)
    # 줄 빼기: 9프레임 모두 같은 줄을 뺀다 (애니메이션이 흔들리지 않게)
    keep_r = carve_keep([c for c in crops.values()], tall - target, axis=0)
    ratio = target / tall
    sheet = Image.new('RGBA', (fw_out * 3, fh_out * 3))
    for row in ROWS_IN:
        group = [crops[(row, j)][keep_r] for j in range(3)]
        w = group[0].shape[1]
        drop_c = max(0, w - min(fw_out, round(w * ratio) + 1))
        keep_c = carve_keep(group, drop_c, axis=1)
        for j, g in enumerate(group):
            small = outline(trim(g[:, keep_c]))
            sh, sw = small.shape[:2]
            tile = Image.new('RGBA', (fw_out, fh_out))
            tile.paste(Image.fromarray(small), ((fw_out - sw) // 2, fh_out - sh))
            sheet.paste(tile, (j * fw_out, ROWS_OUT.index(row) * fh_out))
    return sheet, tall


if __name__ == '__main__':
    fh = int(sys.argv[2]) if len(sys.argv) > 2 else 24
    fw = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    for cid in sys.argv[1].split(','):
        sheet, tall = convert(cid, fh, fw, fh)
        sheet.save(OUT / f'spr_{cid}_ai{fh}.png')
        print(cid, '원래 도트 높이', tall, '→', fh)


# ---------------------------------------------------------------- 고해상도 방식
# AI 그림은 도트 칸 크기가 제각각이라 정확한 격자 복원이 안 된다.
# 대신 캐릭터 키를 HI_H 도트로 맞춰 칸 중심 색을 뽑고, 게임에서는 0.5배로 그린다
# (화면을 2배 해상도로 렌더링하므로 도트가 깨지지 않는다).
HI_H, HI_FW, HI_FH = 64, 48, 68


def convert_hi(src_name, th=HI_H, fw=HI_FW, fh=HI_FH, keep_green=False):
    a = np.array(Image.open(SRC / src_name).convert('RGB'))
    mask = key_mask(a)
    H, W = mask.shape
    cells, boxes = {}, {}
    for i, row in enumerate(ROWS_IN):
        for j in range(3):
            ca = a[i * H // 3:(i + 1) * H // 3, j * W // 3:(j + 1) * W // 3]
            cm = mask[i * H // 3:(i + 1) * H // 3, j * W // 3:(j + 1) * W // 3]
            # 워터마크(오른쪽 아래 반짝이)처럼 떨어진 작은 덩어리는 버린다: 몸통 열 범위만
            ys, xs = np.where(cm)
            cells[(row, j)] = (ca, cm)
            boxes[(row, j)] = (ys.min(), ys.max() + 1, np.percentile(xs, 1), np.percentile(xs, 99))
    s = max(b[1] - b[0] for b in boxes.values()) / th          # 원본 px / 도트
    sheet = Image.new('RGBA', (fw * 3, fh * 3))
    for (row, j), (ca, cm) in cells.items():
        y0, y1 = boxes[(row, j)][:2]
        bx = boxes[(row, 0)]
        cx = (bx[2] + bx[3]) / 2                                  # 대기 프레임 중심 기준
        yy = (y1 - (np.arange(fh)[::-1] + 0.5) * s).astype(int)  # 발에서 위로
        xx = (cx + (np.arange(fw) - fw / 2 + 0.5) * s).astype(int)
        out = np.zeros((fh, fw, 4), np.uint8)
        for r_, y in enumerate(yy):
            if y < 1 or y >= ca.shape[0] - 1:
                continue
            for c_, x in enumerate(xx):
                if x < 1 or x >= ca.shape[1] - 1:
                    continue
                mk = cm[y - 1:y + 2, x - 1:x + 2].reshape(-1)
                if mk.mean() < 0.5:
                    continue
                out[r_, c_, :3] = np.median(ca[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3)[mk], 0)
                out[r_, c_, 3] = 255
        out = clean(despill(out, bright_only=keep_green))
        sheet.paste(Image.fromarray(out), (j * fw, ROWS_OUT.index(row) * fh))
    return sheet


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'hi':
    pass


# ---------------------------------------------------------------- 심문실 얼굴 (2×2 표정)
# interro/<id>.png: 2048×2048, 왼쪽 위부터 보통 / 불안 / 식은땀 / 화남·당황
BUST_S = 4.5          # 원본 px → 도트 1칸


def convert_bust(cid, s=BUST_S):
    a = np.array(Image.open(HERE / 'interro' / f'{cid}.png').convert('RGB'))
    H, W = a.shape[:2]
    frames = []
    for i in range(2):
        for j in range(2):
            ca = a[i * H // 2:(i + 1) * H // 2, j * W // 2:(j + 1) * W // 2]
            cm = key_mask(ca)
            # 칸 사이 검은 구분선은 버린다: 가장자리 2%
            m = int(ca.shape[0] * 0.02)
            cm[:m] = cm[-m:] = False
            cm[:, :m] = cm[:, -m:] = False
            n = int(ca.shape[0] / s)
            yc = ((np.arange(n) + 0.5) * s).astype(int)
            out = np.zeros((n, n, 4), np.uint8)
            for r_, y in enumerate(yc):
                for c_, x in enumerate(yc):
                    mk = cm[y - 1:y + 2, x - 1:x + 2].reshape(-1)
                    if mk.mean() < 0.5:
                        continue
                    out[r_, c_, :3] = np.median(ca[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3)[mk], 0)
                    out[r_, c_, 3] = 255
            frames.append(clean(despill(out, bright_only=(cid == 'sunja'))))
    # 4프레임 공통 영역으로 자르기
    al = np.any([f[..., 3] > 0 for f in frames], axis=0)
    ys, xs = np.where(al)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    fw, fh = x1 - x0, y1 - y0
    sheet = Image.new('RGBA', (fw * 4, fh))
    for k, f in enumerate(frames):
        sheet.paste(Image.fromarray(f[y0:y1, x0:x1]), (k * fw, 0))
    return sheet, fw, fh
