import sys; sys.path.insert(0, '/private/tmp/claude-501/s/604077061137/scratchpad/tools')
from dotlogo import *
def word2(t=4, th=4):
    """획: 세로 t, 가로 th. 글자마다 24×29칸"""
    H, W = 29, 24
    a = G(W, H); a.r(6, 0, t, 5).leg(6, 5, 0, 13, t).leg(6, 5, 15-t, 13, t); a.r(17, 0, t, 15).r(17, 5, 7, th); a.ring(3, 16, 18, 13, t, 3)
    b = G(W, H); b.r(0, 0, 15, th).r(6, 0, t, 6).leg(6, 5, 0, 13, t).leg(6, 5, 15-t, 13, t); b.r(17, 0, t, 15).r(17, 5, 7, th); b.ring(3, 16, 18, 13, t, 3)
    d = G(W, H); d.r(0, 0, 14, th).r(5, 0, t, 6).leg(5, 5, 0, 14, t).leg(5, 5, 14-t, 14, t); d.r(19, 0, t, 19).r(14, 7, 6, th); d.r(3, 19, t, 10).r(3, 29-th, 20, th)
    e = G(W, H); e.ring(0, 4, 15, 19, t, 4); e.r(17, 0, t, 29).r(17, 7, 7, th).r(17, 15, 7, th)
    g = np.zeros((H, 2), bool); return np.hstack([a.a, g, b.a, np.zeros((H, 6), bool), d.a, g, e.a])
def snowblock(m0, red=False, tone=('#eef2fb', '#c4d1ee', '#93a6d6'), side=('#4a61a0', '#2c3f78', '#1c294e')):
    m = pad(m0, 5); H, W = m.shape; a = paint(m.shape); d = m.copy()
    for i in range(1, 4): d |= sh(m, i, i)
    put(a, grow(d), '#04060f'); put(a, d, side[2]); put(a, (sh(m,1,1)|sh(m,2,2)) & ~m, side[1]); put(a, sh(m,1,1) & ~m, side[0])
    if red: put(a, d & ~sh(d,-1,0) & ~m, '#8f2338')
    y = np.arange(H)[:,None]; put(a, m, tone[1]); put(a, m & (y > 5+15), tone[2]); chk = (np.indices(m.shape).sum(0) % 2 == 0)
    put(a, m & (y >= 5+13) & (y <= 5+15) & chk, tone[2]); put(a, m & (y < 5+8), tone[0]); put(a, m & (y >= 5+8) & (y <= 5+9) & chk, tone[0])
    put(a, m & ~sh(m,0,-1) & (y > 5+3), '#7f93c8')                       # 오른쪽 모서리 그늘
    top = m & ~sh(m,1,0); xs = np.arange(W)
    lab = np.zeros(W)
    for yy in range(H):                                              # 눈: 너비 4칸 이상인 윗면에만, 가운데가 도톰하다
        x = 0
        while x < W:
            if not top[yy, x]: x += 1; continue
            e = x
            while e < W and top[yy, e]: e += 1
            n = e - x
            if n >= 3:
                put(a, np.isin(np.arange(H)[:,None]*W+xs, yy*W+np.arange(x, e)), '#ffffff')
                lo, hi = (x, e) if n < 6 else (x+1, e-1)
                a[yy-1, lo:hi] = (255,255,255,255)
                for q in range(lo-1, hi+1):
                    if not a[yy-1, q, 3] : a[yy-1, q] = (*rgb('#04060f'), 255)
                    if not a[yy-2, q, 3]: a[yy-2, q] = (*rgb('#04060f'), 255)
                for q in range(x, e):
                    r = rng.random()
                    if m[yy+1, q] and r < .55: a[yy+1, q] = (255,255,255,255)
                    elif m[yy+1, q]: a[yy+1, q] = (*rgb('#dbe5fb'), 255)
                    if r < .16 and yy+2 < H and m[yy+2, q]: a[yy+2, q] = (*rgb('#ffffff'), 255)
            x = e
    return big(a, 3)
def plain(m0):
    m = pad(m0, 4); a = paint(m.shape); d = m | sh(m,1,0) | sh(m,2,0); put(a, grow(d), '#04060f'); put(a, d, '#8f2338'); put(a, m, '#f1ede2'); put(a, m & ~sh(m,1,0), '#ffffff'); put(a, m & ~sh(m,-1,0), '#c9c4bd'); return big(a, 3)
V = {'1': lambda: snowblock(word2()), '2': lambda: snowblock(word2(), True), '3': lambda: snowblock(word2(5, 4)), '4': lambda: plain(word2())}
if __name__ == '__main__':
    bg = Image.open(sys.argv[1]).convert('RGBA').resize((640, 360), 0); out = Image.new('RGB', (1284, 640), '#fff')
    for i, (k, f) in enumerate(V.items()):
        im = f(); im.save(f'dot_{k}.png'); print(k, im.size); c = bg.copy(); c.alpha_composite(im, (16, 146 - im.height)); c = c.crop((0, 0, 428, 210)); ImageDraw.Draw(c).text((4, 2), k, fill='#fff')
        out.paste(c.convert('RGB').resize((642, 315), 0), (642*(i%2), 320*(i//2)))
    out.save(sys.argv[2])
