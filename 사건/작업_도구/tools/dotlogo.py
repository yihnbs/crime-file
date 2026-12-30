"""제목 도트 시안. 글꼴 없이 격자에 직접 찍는다"""
import numpy as np, json, sys
from PIL import Image, ImageDraw
def rgb(h): return tuple(int(h[i:i+2], 16) for i in (1, 3, 5))
class G:
    def __init__(s, w, h): s.a = np.zeros((h, w), bool)
    def r(s, x, y, w, h): s.a[max(0, y):y+h, max(0, x):x+w] = 1; return s
    def leg(s, x0, y0, x1, y1, t):                    # 계단으로 내려가는 획
        for y in range(y0, y1 + 1):
            x = x0 + (x1 - x0) * (y - y0) / max(1, y1 - y0); s.r(int(round(x)), y, t, 1)
        return s
    def ring(s, x, y, w, h, t, c=3):                  # 모서리를 깎은 네모 고리
        def oct_(x, y, w, h, c):
            m = np.zeros_like(s.a)
            for i in range(h):
                k = max(0, c - i, c - (h - 1 - i)); m[y+i, x+k:x+w-k] = 1
            return m
        s.a |= oct_(x, y, w, h, c) & ~oct_(x+t, y+t, w-2*t, h-2*t, max(0, c-2)); return s
def word(t, W=26, H=29, sp=7, gap=2, c=3):
    """t = 획 굵기"""
    a = G(W, H); a.r(6, 0, t, 5).leg(6, 4, 0, 13, t).leg(7, 6, 15-t, 13, t); a.r(18, 0, t, 15).r(18, 5, 26-18, t-1); a.ring(4, 16, 19, 13, t, c)
    b = G(W, H); b.r(0, 1, 16, t-1).leg(6, 4, 0, 13, t).leg(7, 6, 16-t, 13, t); b.r(18, 0, t, 15).r(18, 5, 26-18, t-1); b.ring(4, 16, 19, 13, t, c)
    d = G(W, H); d.r(0, 1, 15, t-1).leg(6, 4, 0, 14, t).leg(7, 6, 15-t, 14, t); d.r(20, 0, t, 19).r(15, 7, 6, t-1); d.r(4, 18, t, 11).r(4, 29-t, 21, t)
    e = G(W, H); e.ring(0, 5, 16, 18, t, c+1); e.r(18, 0, t, 29).r(18, 7, 26-18, t-1).r(18, 15, 26-18, t-1)
    L = [a.a, b.a, np.zeros((H, sp-gap*1), bool), d.a, e.a]; g = np.zeros((H, gap), bool); o = []
    for q in L: o += [q, g]
    return np.hstack(o[:-1])
def up(m, k): return np.kron(m, np.ones((k, k), bool)).astype(bool)
def sh(m, dy, dx):
    o = np.zeros_like(m); h, w = m.shape; o[max(0,dy):h+min(0,dy), max(0,dx):w+min(0,dx)] = m[max(0,-dy):h+min(0,-dy), max(0,-dx):w+min(0,-dx)]; return o
def pad(m, p): return np.pad(m, p)
def grow(m):
    o = m.copy()
    for dy in (-1,0,1):
        for dx in (-1,0,1): o |= sh(m, dy, dx)
    return o
def paint(shape): return np.zeros((*shape, 4), np.uint8)
def put(a, m, c): a[m] = (*rgb(c), 255)
def big(a, k): return Image.fromarray(np.kron(a, np.ones((k, k, 1), np.uint8)))
rng = np.random.default_rng(3)
def A():      # 눈 쌓인 두꺼운 블록
    m = pad(word(5), 4); a = paint(m.shape); d = m.copy()
    for i in range(1, 4): d |= sh(m, i, i)
    put(a, grow(d), '#04060f'); put(a, d & ~m, '#2c3f78'); put(a, sh(m,1,1) & ~m, '#4a61a0'); put(a, m, '#c4d1ee')
    H = m.shape[0]; put(a, m & (np.arange(H)[:,None] > H*0.55), '#a3b4dc'); put(a, m & ~sh(m,0,-1), '#8093c4'); put(a, m & ~sh(m,-1,0), '#8093c4')
    top = m & ~sh(m,1,0); b = rng.random(m.shape[1]) > .5
    put(a, top, '#ffffff'); cap = sh(top,-1,0) & sh(top,-1,1) & sh(top,-1,-1); put(a, cap, '#ffffff'); drip = sh(top,1,0) & b[None,:]; put(a, drip & m, '#ffffff'); 
    return big(a, 3)
def B():      # 주식 시세 전광판
    m = pad(word(4), 3); k = 3; h, w = m.shape; a = np.zeros((h*k+4, w*k+4, 4), np.uint8); a[:] = (*rgb('#05070f'), 255)
    a[0,:]=a[-1,:]=a[:,0]=a[:,-1]=(*rgb('#3a4f8b'),255)
    for y in range(h):
        for x in range(w):
            c = '#ffffff' if m[y,x] and not m[y-1,x] else '#dbe5fb' if m[y,x] else '#111a38'
            a[2+y*k:2+y*k+2, 2+x*k:2+x*k+2] = (*rgb(c), 255)
    return Image.fromarray(a)
def C():      # 심전도 선에 베인 글씨
    m = pad(word(5), 5); H, W = m.shape; o = np.zeros_like(m); cut = np.zeros_like(m)
    for x in range(W):
        y = 19 - x * 5 // W
        o[:y, x] = m[:y, x]; 
        if x - 2 >= 0: o[y+1:, x] = m[y+1:, x-2]
        cut[y, x] = 1
    a = paint(m.shape); put(a, grow(o | sh(o,1,1)), '#04060f'); put(a, sh(o,1,1) & ~o, '#1c294e'); put(a, o, '#f1ede2'); put(a, o & ~sh(o,1,0), '#ffffff'); put(a, o & ~sh(o,-1,0), '#a9b3cc')
    put(a, cut & (np.arange(W)[None,:] > 1) & (np.arange(W)[None,:] < W-2), '#ff4d55'); return big(a, 3)
def D():      # 촘촘한 도트(2px), 얇고 각진 획
    m0 = word(3, c=2); m = pad(up(m0, 1), 3); a = paint(m.shape); put(a, grow(m), '#04060f'); put(a, sh(m,1,0) & ~m, '#7a2138'); put(a, m, '#f1ede2'); put(a, m & ~sh(m,1,0), '#ffffff')
    return big(a, 3)
if __name__ == '__main__':
    out = Image.new('RGB', (1284, 1000), '#fff')
    bg = Image.open(sys.argv[1]).convert('RGBA').resize((640, 360), 0)
    for i, f in enumerate((A, B, C, D)):
        im = f(); c = bg.copy(); c.alpha_composite(im, (22, 150 - im.height)); print('ABCD'[i], im.size)
        c = c.crop((0, 0, 428, 330)); d = ImageDraw.Draw(c); d.text((4, 2), 'ABCD'[i], fill='#fff'); out.paste(c.convert('RGB').resize((642*1, 495), 0), (642*(i%2), 500*(i//2)))
    out.save(sys.argv[2])
