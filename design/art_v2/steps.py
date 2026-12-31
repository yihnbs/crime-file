"""서 있는 그림만 있는 사람에게 걷는 칸을 만들어 준다. 가운데 칸 말고 다리만 옮긴다 (0 선 자세, 1 왼발, 2 오른발). 옷과 얼굴은 그대로.
python steps.py <시트가 있는 폴더> <저장 폴더> <id> …"""
import sys
import numpy as np
from PIL import Image
FW, FH = 60, 93
LEG = {'sera': 16, 'mansu': 17, 'doyun': 20, 'nurse': 20, 'kid': 14, 'cleaner': 18, 'clerk': 20, 'guardian': 20, 'eunchan': 20, 'hyesuk': 18, 'boksun': 16, 'guard': 18, 'owner': 17, 'chunho': 16, 'rookie': 18}   # 아래에서부터 다리로 칠 높이
SIDE = {'sera': 9, 'boksun': 8}; REST = {'malsuk': 41}            # 옆으로 걸을 때만 다른 높이 (치마 아래) · 이 칸부터는 다리가 아니라 지팡이
FOOT, WIDE = 6, 6                                    # 신발 높이 · 옆으로 벌리는 폭


def step(a, row, col, leg, cid):
    out = a.copy(); y0 = FH - leg; low = a[y0:].copy(); out[y0:] = 0; al = low[..., 3] > 0
    if row != 1:                                      # 앞·뒤: 한쪽 발을 2칸 든다
        xs = np.where(al.any(0))[0]; mid = (xs.min() + xs.max() + 1) // 2; half = np.zeros(FW, bool); half[:mid] = True
        if col == 2: half = ~half
        up = np.where(half[None, :, None], low, 0); down = np.where(half[None, :, None], 0, low); k = 2
        # 디딘 다리는 그대로, 든 다리는 위로. 접힌 만큼은 몸 쪽에서 가려진다
        out[y0:] = down; lift = np.zeros_like(out); lift[y0:FH - k] = up[k:]; m = lift[..., 3] > 0; out[m] = lift[m]
    else:                                             # 옆: 한 다리는 앞으로, 한 다리는 뒤로. 먼 쪽 다리는 어둡게, 뒤에 그린다
        rest = REST.get(cid, FW); out[y0:, rest:] = low[:, rest:]; low[:, rest:] = 0; bottom = np.where(low[-1, :, 3] > 0)[0]; end = bottom.min(); b = -1
        if end + 4 >= FW or not low[-1, end:end + 5, 3].all(): b = -2; end = np.where(low[-2, :, 3] > 0)[0].min()      # 맨 아랫줄에 굽만 조금 찍힌 장화
        while end + 1 < FW and low[b, end + 1, 3]: end += 1
        shoe = low[-FOOT - 3:]; ink = shoe[b, end].copy(); cut = shoe[:, end + 1, 3] > 0; shoe[:, end + 2:] = 0; shoe[cut, end + 1] = ink   # 맨 아랫줄은 가까운 발만 닿는다 → 뒤에 겹친 먼 발을 떼어 낸다
        for far in (True, False):
            d = 1 if far == (col == 2) else -1; part = low.copy()
            if far: part[..., :3] = (part[..., :3] * 0.72).astype(np.uint8)
            for i in range(leg):
                s = round(d * min(1, i / (leg - FOOT)) * WIDE); q = np.zeros_like(part[i])
                if s >= 0: q[s:] = part[i][:FW - s]
                else: q[:s] = part[i][-s:]
                y = y0 + i - (1 if d < 0 and i >= leg - FOOT else 0); m = q[:, 3] > 0; out[y][m] = q[m]
    return out


def sheet(im, cid):
    a = np.array(im.convert('RGBA')); out = a.copy()
    for row in range(3):
        base = a[row * FH:(row + 1) * FH, :FW]
        for col in (1, 2): out[row * FH:(row + 1) * FH, col * FW:(col + 1) * FW] = step(base, row, col, SIDE.get(cid, LEG.get(cid, 18)) if row == 1 else LEG.get(cid, 18), cid)
    return Image.fromarray(out)


if __name__ == '__main__':
    for cid in sys.argv[3:]: sheet(Image.open(f'{sys.argv[1]}/spr_{cid}_fine.png'), cid).save(f'{sys.argv[2]}/spr_{cid}_fine.png')
