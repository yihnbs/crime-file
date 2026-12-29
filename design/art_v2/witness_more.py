"""「기억을 잃은 목격자」에 더하는 사람 다섯 명과 장소 네 곳 (2026-12-29, 상반신 2048 2×2 · 서 있는 2496×1664 세 자세 · 장소 2688×1512)

원본은 사건/기억을_잃은_목격자/추가_그림 에 있다. ✦ 표시를 지우고 절반으로 줄여 interro, sprites_ai, scenes 에 두고 게임용으로 뽑는다.
python witness_more.py <원본 폴더> <저장 폴더>"""
import sys; sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent)); sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
from PIL import Image
import wm
import sprites_head as H
import steps
from sprites_ai import convert_bust
HERE = Path(__file__).parent; SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
HEAD = {'nurse': 44, 'kid': 42, 'cleaner': 46, 'clerk': 42, 'guardian': 42}; TALL = {'kid': 66}    # 맞출 머리 폭 · 어른(80)과 다른 키
PLACES = ['lounge', 'stairs', 'lobby1', 'roof']
wm.N = 96; M = 160                                        # ✦ 는 오른쪽 아래에서 160 떨어진 데서 시작하는 96×96


def clean(name, T):
    a = np.array(Image.open(SRC / f'{name}.png').convert('RGB')); h, w = a.shape[:2]; a = wm.unblend(a, T, h - M, w - M).astype(np.uint8)
    return Image.fromarray(a).resize((w // 2, h // 2), Image.BOX)


if __name__ == '__main__':
    im = Image.open(SRC / 'kid_stand.png'); T = wm.template(SRC / 'kid_stand.png', im.height - M, im.width - M)
    for p in PLACES: clean(p, T).save(HERE / 'scenes' / f'place_{p}.png')
    for c in HEAD:
        clean(c, T).save(HERE / 'interro' / f'{c}.png'); clean(f'{c}_stand', T).save(HERE / 'sprites_ai' / f'{c}_stand.png')
        sheet, fw, fh = convert_bust(c, s=2.25); sheet.save(OUT / f'bust_{c}.png'); H.HEAD[c] = HEAD[c]; H.T = TALL.get(c, 80); print(c, fw, fh)
        steps.sheet(H.sheet(c), c).save(OUT / f'spr_{c}_fine.png')
