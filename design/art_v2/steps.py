"""서 있는 그림만 있는 사람에게 걷는 칸을 만들어 준다. 가운데 칸 말고 다리만 옮긴다 (0 선 자세, 1 왼발, 2 오른발). 옷과 얼굴은 그대로.
python steps.py <시트가 있는 폴더> <저장 폴더> <id> …"""
import sys
import numpy as np
from PIL import Image
FW, FH = 60, 85
LEG = {'sera': 12, 'mansu': 13, 'doyun': 15, 'nurse': 15, 'kid': 13, 'cleaner': 14, 'clerk': 15, 'guardian': 15, 'eunchan': 15, 'hyesuk': 14, 'boksun': 12, 'guard': 14, 'owner': 13}   # 아래에서부터 다리로 칠 높이


def step(a, row, col, leg):
    out = a.copy(); y0 = FH - leg; low = a[y0:].copy(); out[y0:] = 0; al = low[..., 3] > 0
    if row != 1:                                      # 앞·뒤: 한쪽 발을 2칸 든다
        xs = np.where(al.any(0))[0]; mid = (xs.min() + xs.max() + 1) // 2; half = np.zeros(FW, bool); half[:mid] = True
        if col == 2: half = ~half
        up = np.where(half[None, :, None], low, 0); down = np.where(half[None, :, None], 0, low); k = 2
        # 디딘 다리는 그대로, 든 다리는 위로. 접힌 만큼은 몸 쪽에서 가려진다
        out[y0:] = down; lift = np.zeros_like(out); lift[y0:FH - k] = up[k:]; m = lift[..., 3] > 0; out[m] = lift[m]
    else:                                             # 옆: 앞다리와 뒷다리로 벌린다. 뒷다리는 조금 어둡게
        for back in (True, False):
            d = (-1 if back else 1) * (1 if col == 1 else 1); part = low.copy()
            if back: part[..., :3] = (part[..., :3] * 0.72).astype(np.uint8)
            for i in range(leg):
                t = i / (leg - 1); s = round(d * t * 5); r = part[i]; q = np.zeros_like(r)
                if s >= 0: q[s:] = r[:FW - s] if s else r
                else: q[:s] = r[-s:]
                y = y0 + i - (1 if back and i > leg - 6 and col == 1 else 1 if (not back) and i > leg - 6 and col == 2 else 0); m = q[:, 3] > 0; out[y][m] = q[m]
    return out


def sheet(im, cid):
    a = np.array(im.convert('RGBA')); out = a.copy()
    for row in range(3):
        base = a[row * FH:(row + 1) * FH, :FW]
        for col in (1, 2): out[row * FH:(row + 1) * FH, col * FW:(col + 1) * FW] = step(base, row, col, LEG.get(cid, 14))
    return Image.fromarray(out)


if __name__ == '__main__':
    for cid in sys.argv[3:]: sheet(Image.open(f'{sys.argv[1]}/spr_{cid}_fine.png'), cid).save(f'{sys.argv[2]}/spr_{cid}_fine.png')
