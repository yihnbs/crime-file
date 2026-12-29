"""힌트 쪽지. duel_note.png 문에 꽂힌 접힌 쪽지 (두 칸: 가만히 / 바람에 들림) · duel_memo.png 펼친 종이 (아홉 조각으로 늘여 쓴다)
도트 한 칸이 화면 두 칸인 것은 배경 duel_ward.png 와 같다."""
import random, sys
from PIL import Image
A = sys.argv[1] + '/witness/'
O = (10, 14, 30, 255); P = (241, 237, 226, 255); P2 = (222, 214, 194, 255); P3 = (184, 173, 150, 255); LINE = (176, 190, 214, 255); HOLE = (18, 27, 52, 255)
RED = (255, 77, 85, 255); RED2 = (176, 38, 52, 255); HI = (255, 214, 214, 255); SH = (4, 6, 15, 150)
def pin(p, x, y):
    for dx, dy, c in [(1,0,RED),(2,0,RED),(0,1,RED),(1,1,HI),(2,1,RED),(3,1,RED2),(0,2,RED),(1,2,RED),(2,2,RED2),(3,2,RED2),(1,3,RED2),(2,3,RED2),(3,4,(60,52,60,255))]: p[x + dx, y + dy] = c
# 접힌 쪽지 28x32, 두 칸
W, H = 28, 32; o = Image.new('RGBA', (W * 2, H)); p = o.load()
for f in (0, 1):
    X = f * W; L, T, R, B = 2, 3, 24, 28; cut = 5 if f == 0 else 9
    for y in range(T, B + 1):
        sway = 0 if f == 0 or y < 14 else (1 if y < 22 else 2)
        for x in range(L, R + 1):
            if (R - x) + (B - y) < cut: continue
            q = X + x + sway
            if q < X + W: p[q, y] = P2 if x == L or y == B else P
            if p[min(X + W - 1, q + 1), min(H - 1, y + 2)][3] == 0: p[min(X + W - 1, q + 1), min(H - 1, y + 2)] = SH
        # 반으로 접었던 자국
    for x in range(L, R + 1): p[X + x + (1 if f else 0), 16] = P2
    s = 2 if f else 0
    for i in range(cut):                    # 말려 올라간 모서리
        for j in range(cut - i):
            q = X + R - cut + 1 + i + s
            if q < X + W: p[q, B - cut + 1 + j] = P3 if i + j == cut - 1 else (P2 if (i + j) % 2 else (206, 197, 175, 255))
    pin(p, X + 11, 1)
o.resize((o.width * 2, o.height * 2), Image.NEAREST).save(A + 'duel_note.png')
# 펼친 종이 48x40. 왼쪽 스프링 구멍, 뜯긴 위쪽, 오른쪽 아래 말린 모서리. 가운데(테두리 12칸 안쪽)는 고르게 늘어난다
W, H = 48, 40; o = Image.new('RGBA', (W, H)); p = o.load(); r = random.Random(3)
for y in range(H - 1):
    for x in range(W - 1):
        if y == 0 and (x * 7) % 5 < 2: continue                                  # 뜯긴 자리
        if (W - 2 - x) + (H - 2 - y) < 7: continue
        p[x, y] = P2 if x == 0 or y == H - 2 or x == W - 2 else P
for y in range(H):                                                              # 뒤 그림자
    for x in range(W):
        if p[x, y][3] == 0 and x > 0 and y > 0 and p[x - 1, y - 1][3] == 255: p[x, y] = SH
for i in range(7):
    for j in range(7 - i): p[W - 8 + i, H - 8 + j] = P3 if i + j == 6 else P2
for y in range(12, 28): p[7, y] = (236, 170, 168, 255)                           # 여백 줄
for y in list(range(3, 12)) + list(range(28, 36)): p[7, y] = (236, 170, 168, 255)
o.resize((W * 2, H * 2), Image.NEAREST).save(A + 'duel_memo.png')
