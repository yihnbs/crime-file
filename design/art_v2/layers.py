"""완성된 도트(spr_<id>_hi.png)를 부위별 '층'으로 나눠 새 인물을 조립한다.

완성본은 이미 한 장이라 가려진 부분(옷 속 몸)은 없다. 그래서 할 수 있는 건 두 가지:
  1) 머리 / 몸 나누기 → 다른 인물 머리를 몸에 바꿔 끼우기 (턱 줄 기준으로 맞춘다)
  2) 색 바꾸기 → 머리카락·옷 색을 원래 명암 그대로 다른 색으로 (팔레트 교체)

시트 규격: 48×68 프레임 3×3 (행: 정면·옆·뒤, 열: 서기·걸음·걸음). 게임 assets 와 같다.
python layers.py → game/frontend/assets/spr_{guard,owner,kim}_hi.png + 미리보기
"""
import colorsys
import numpy as np
from PIL import Image

A = '/Users/yubin/whiteout/game/frontend/assets'
FW, FH = 48, 68


def load(cid):
    return np.array(Image.open(f'{A}/spr_{cid}_hi.png').convert('RGBA'))


def frames(sheet):
    return [[sheet[r * FH:(r + 1) * FH, c * FW:(c + 1) * FW].copy() for c in range(3)] for r in range(3)]


def join(fr):
    return np.concatenate([np.concatenate(row, axis=1) for row in fr], axis=0)


def is_skin(px):
    r, g, b = int(px[0]), int(px[1]), int(px[2])
    return r > 170 and g > 115 and b > 80 and r > g > b and r - b > 40


def top_row(f):
    return int(np.argmax(f[..., 3].any(axis=1)))


def chin_offset(sheet):
    """정면 서기 프레임에서 머리 꼭대기 → 턱 끝까지의 줄 수 (얼굴 살색이 끝나는 줄)"""
    f = frames(sheet)[0][0]
    t = top_row(f)
    cx = FW // 2
    last, started = t, False
    for y in range(t, t + 44):                    # 얼굴 살색이 시작돼서 처음 끊기는 줄 = 턱(목) 끝
        skin = any(is_skin(f[y, x]) and f[y, x, 3] for x in range(cx - 4, cx + 5))
        if skin:
            started, last = True, y
        elif started:
            break
    return last - t


def swap_head(head_sheet, body_sheet):
    """body 의 턱 아래(목·몸)는 그대로, 턱 위는 head 의 것으로. 프레임마다 머리 꼭대기 기준."""
    ch, cb = chin_offset(head_sheet), chin_offset(body_sheet)
    H, B = frames(head_sheet), frames(body_sheet)
    out = []
    for r in range(3):
        row = []
        for c in range(3):
            h, b = H[r][c], B[r][c]
            th, tb = top_row(h), top_row(b)
            cut = tb + cb + 1                       # 몸에서 이 줄부터 아래를 쓴다
            f = np.zeros_like(b)
            f[cut:] = b[cut:]
            hy0 = th
            hy1 = th + ch + 1                        # 머리 조각 (꼭대기~턱)
            dy = cut - hy1                           # 턱이 몸의 잘린 줄 바로 위에 오도록
            if hy0 + dy < 0:                         # 머리가 위로 넘치면 위를 자른다
                hy0 = -dy
            piece = h[hy0:hy1]
            ys = slice(hy0 + dy, hy1 + dy)
            m = piece[..., 3] > 0
            region = f[ys]
            region[m] = piece[m]
            row.append(f)
        out.append(row)
    return join(out)


def recolor(sheet, rules, rows=None):
    """rules: [(조건(h,s,v,y) → bool, 목표색 '#rrggbb')]. 원래 밝기 비율을 살려 칠한다.
    y 는 프레임 안에서 머리 꼭대기로부터 몇 줄 아래인지 (머리/몸 구분용)."""
    out = sheet.copy()
    fr = frames(out)
    for r in range(3):
        for c in range(3):
            f = fr[r][c]
            t = top_row(f)
            cols = np.where(f[..., 3].any(axis=0))[0]
            cx = (cols.min() + cols.max()) // 2
            hits = {}
            for y in range(FH):
                for x in range(FW):
                    if f[y, x, 3] == 0:
                        continue
                    rr, gg, bb = (f[y, x, :3] / 255.0).tolist()
                    h, s, v = colorsys.rgb_to_hsv(rr, gg, bb)
                    for i, (cond, _) in enumerate(rules):
                        if cond(h * 360, s, v, y - t, r, x - cx):
                            hits.setdefault(i, []).append((y, x, v))
                            break
            for i, pts in hits.items():
                tr, tg, tb = (int(rules[i][1][k:k + 2], 16) / 255 for k in (1, 3, 5))
                th, ts, tv = colorsys.rgb_to_hsv(tr, tg, tb)
                vmean = np.mean([p[2] for p in pts]) or 1
                for y, x, v in pts:
                    nv = min(1.0, tv * (v / vmean))
                    nr, ng, nb = colorsys.hsv_to_rgb(th, ts, nv)
                    f[y, x, :3] = [int(nr * 255), int(ng * 255), int(nb * 255)]
    return join(fr)


def dot(sheet, pts_by_row, col):
    """정면 프레임 위 작은 장식 (배지 등): {행: [(dx, dy_from_top)]}"""
    fr = frames(sheet)
    rgb = [int(col[k:k + 2], 16) for k in (1, 3, 5)]
    for r, pts in pts_by_row.items():
        for c in range(3):
            f = fr[r][c]
            t = top_row(f)
            cx = int(np.mean(np.where(f[..., 3].any(axis=0))[0]))
            for dx, dy in pts:
                if f[t + dy, cx + dx, 3]:
                    f[t + dy, cx + dx, :3] = rgb
    return join(fr)


HEAD = 30          # 머리 꼭대기에서 이 줄까지는 '머리' 영역으로 본다


def face(y, x, r):
    """얼굴(눈·눈썹·입)이 있는 칸: 머리카락 색 바꿀 때 건드리지 않는다. 뒷모습(r=2)은 얼굴 없음.
    옆모습(r=1)은 얼굴이 오른쪽으로 치우쳐 있다."""
    if r == 2:
        return False
    if r == 1:
        return 13 <= y <= 30 and -1 <= x <= 12
    return 13 <= y <= 30 and abs(x) <= 10


def build():
    boss, sua, sunja, det = load('boss'), load('sua'), load('sunja'), load('det')

    # 경비원 = 대표 몸 + 대표 머리. 머리카락 회색, 검은 터틀넥 → 하늘색 셔츠, 금색 배지
    guard = recolor(boss, [
        (lambda h, s, v, y, r, x: y < HEAD and v < 0.45 and not (s > 0.35 and 15 < h < 45) and not face(y, x, r), '#a9a9b4'),   # 머리카락
        (lambda h, s, v, y, r, x: HEAD <= y < HEAD + 14 and abs(x) <= 5 and v < 0.22 and s < 0.35 and r == 0, '#8fb0d8'),     # 터틀넥 → 셔츠
    ])
    guard = dot(guard, {0: [(5, 40), (5, 41), (6, 40)]}, '#e7b64c')

    # 김주임 = 수아. 머리카락 검정, 베이지 가디건 → 분홍
    kim = recolor(sua, [
        (lambda h, s, v, y, r, x: y < HEAD + 4 and 5 < h < 45 and s > 0.3 and v < 0.75 and not face(y, x, r), '#2a2226'),   # 갈색 머리
        (lambda h, s, v, y, r, x: y >= HEAD - 2 and 30 < h < 60 and s > 0.12 and v > 0.6, '#f0a8bc'),   # 가디건
    ])

    # 사장 = 형사 머리 + 순자 몸. 머리 희끗, 초록 앞치마 → 붉은 앞치마, 하늘색 셔츠 → 흰 셔츠
    owner = swap_head(det, sunja)
    owner = recolor(owner, [
        (lambda h, s, v, y, r, x: y < HEAD and v < 0.3 and s < 0.5 and not face(y, x, r), '#6e6a66'),                   # 검은 머리 → 희끗
        (lambda h, s, v, y, r, x: y >= HEAD - 4 and 80 < h < 170 and s > 0.2, '#8e2a2a'),                # 초록 앞치마
        (lambda h, s, v, y, r, x: y >= HEAD - 4 and 190 < h < 230 and s > 0.15 and v > 0.45, '#efeae0'), # 하늘색 셔츠
    ])
    return {'guard': guard, 'kim': kim, 'owner': owner}


if __name__ == '__main__':
    out = build()
    for k, sh in out.items():
        Image.fromarray(sh, 'RGBA').save(f'{A}/spr_{k}_hi.png')
    names = ['boss', 'guard', 'sua', 'kim', 'det', 'sunja', 'owner']
    ims = [Image.open(f'{A}/spr_{n}_hi.png') for n in names]
    pv = Image.new('RGBA', (sum(i.width + 8 for i in ims), FH * 3), '#556')
    x = 0
    for i in ims:
        pv.paste(i, (x, 0), i); x += i.width + 8
    pv.resize((pv.width * 2, pv.height * 2), Image.NEAREST).save('/private/tmp/claude-501/s/006275971307/scratchpad/layers_prev.png')
    print({k: chin_offset(load(k)) for k in ('boss', 'sua', 'det', 'sunja')})
