"""임시 그림 둘. 진짜 그림이 오면 같은 이름으로 바꿔 끼운다.
bust_rookie.png  맹기우 얼굴 (표정 네 칸, 848x196) · witness/duel_ward.png 밤 병실 (640x360)"""
import colorsys, random, sys
from PIL import Image
A = sys.argv[1] + '/'
# 맹기우: 다른 사건 인물의 얼굴 틀에 머리색과 옷색만 바꾼 것
im = Image.open(A + 'bust_eunchan.png').convert('RGBA'); px = im.load()
for y in range(im.height):
    for x in range(im.width):
        r, g, b, a = px[x, y]
        if not a: continue
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if 0.5 < h < 0.68 and s > 0.18 and y > 70: h, s, v = 0.36, s * .55, v * .8           # 청재킷 → 국방색 점퍼
        elif y < 40 and (0.5 < h < 0.75 or s < .22): h, s, v = 0.07, .45, min(.62, v * 1.15)     # 푸른 머리 광택 → 밝은 갈색 (안 바꾸면 회색 얼룩으로 남는다)
        elif y < 75 and v < .36: h, s, v = 0.07, .5, min(1, v * 1.7)                           # 검은 머리 → 갈색
        r, g, b = (int(c * 255) for c in colorsys.hsv_to_rgb(h, s, v)); px[x, y] = (r, g, b, a)
im.save(A + 'bust_rookie.png'); print(im.size)
# 밤 병실: 320x180 으로 그려 두 배
W, H = 320, 180; o = Image.new('RGB', (W, H)); p = o.load(); B = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]; R = random.Random(7)
wall = [(9, 14, 30), (13, 21, 42), (19, 31, 56), (27, 43, 70)]; floor = [(6, 9, 20), (9, 14, 28), (13, 20, 38)]
def dith(pal, v, x, y): return pal[max(0, min(len(pal) - 1, int(v + B[(y & 3) * 4 + (x & 3)] / 16)))]
for y in range(H):
    for x in range(W):
        lamp = max(0, 1 - ((x - 160) ** 2 / 9000 + (y - 40) ** 2 / 5200))
        p[x, y] = dith(wall, .3 + lamp * 2.3, x, y) if y < 128 else dith(floor, lamp + (.6 if y < 150 else .2), x, y)
def box(c, x, y, w, h):
    for j in range(max(0, y), min(H, y + h)):
        for i in range(max(0, x), min(W, x + w)): p[i, j] = c
box((7, 11, 24), 0, 126, W, 3); box((30, 47, 76), 0, 92, W, 1)
# 창문: 비, 먼 불빛, 틈에 끼운 종이
box((34, 50, 78), 22, 20, 74, 66); box((5, 9, 22), 26, 24, 66, 58)
for i in range(26, 92, 6): box((12, 19, 38), i, 82 - R.randint(8, 24), 5, 30 if i < 88 else 4)
box((34, 50, 78), 22, 82, 74, 4)
for _ in range(15): box((196, 150, 84), R.randint(28, 89), R.randint(62, 79), 1, 1)
for _ in range(46):
    x, y = R.randint(27, 90), R.randint(25, 74); box((58, 82, 118), x, y, 1, 4)
box((34, 50, 78), 57, 24, 3, 58); box((20, 31, 54), 18, 86, 82, 4); box((224, 218, 196), 60, 50, 4, 7); box((170, 163, 140), 60, 56, 4, 1)
# 한 뼘 열린 문과 복도 불빛
box((26, 38, 62), 236, 14, 62, 114); box((36, 52, 80), 240, 18, 54, 110); box((238, 206, 140), 288, 18, 6, 110); box((255, 236, 184), 290, 18, 3, 110); box((20, 31, 54), 240, 18, 48, 110)
box((30, 45, 72), 248, 28, 14, 26); box((150, 160, 180), 280, 74, 4, 8)
for y in range(128, 180):
    for x in range(286 - (y - 128), 300 + (y - 128) // 3):
        if x < W and B[(y & 3) * 4 + (x & 3)] < 7 - (y - 128) // 9: p[x, y] = (74, 66, 58)
# 침대 머리맡 탁자: 보온병이 든 철물점 봉지
box((40, 52, 74), 104, 104, 40, 4); box((25, 35, 56), 107, 108, 34, 22); box((15, 22, 40), 107, 118, 34, 1)
box((214, 220, 226), 113, 84, 20, 20); box((168, 178, 190), 113, 100, 20, 4); box((214, 220, 226), 116, 79, 3, 6); box((214, 220, 226), 127, 79, 3, 6); box((186, 52, 56), 116, 90, 14, 5); box((150, 76, 52), 120, 76, 6, 8); box((110, 54, 38), 120, 82, 6, 2)
o.resize((640, 360), Image.NEAREST).save(A + 'witness/duel_ward.png')
