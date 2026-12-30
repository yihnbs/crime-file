# 걷기 프레임 → GIF. 전체가 같은 색표를 쓰고(디더 없음), 안 바뀐 픽셀은 비워서 크기를 줄인다.
# python3 -I proto_gif.py 프레임폴더 나갈파일 배율 [fps]
import glob, sys, struct
from PIL import Image
src, out, k = sys.argv[1], sys.argv[2], int(sys.argv[3]); fps = float(sys.argv[4]) if len(sys.argv) > 4 else 25
files = sorted(glob.glob(src + '/*.png')); ims = [Image.open(f).convert('RGB') for f in files]; W, H = ims[0].size
cnt = {}
for m in ims:
    for n, c in m.getcolors(1 << 24): cnt[c] = cnt.get(c, 0) + n
print('프레임', len(ims), '쓰인 색', len(cnt))
cols = sorted(cnt, key=lambda c: -cnt[c]); keep = cols[:255]
if len(cols) > 255:   # 많이 쓰는 색부터 남기되, 멀리 떨어진 색이 빠지면 바꿔 넣는다
    d = lambda a, b: 2 * (a[0] - b[0]) ** 2 + 4 * (a[1] - b[1]) ** 2 + 3 * (a[2] - b[2]) ** 2
    keep = cols[:150]; rest = {c: min(d(c, q) for q in keep) for c in cols[150:]}
    while len(keep) < 255: c = max(rest, key=lambda q: rest[q] * cnt[q] ** 0.35); keep.append(c); del rest[c]; rest = {q: min(v, d(q, c)) for q, v in rest.items()}
    near = {c: min(range(len(keep)), key=lambda i: d(c, keep[i])) for c in cols}
    print('가장 크게 달라진 색 차이', max(max(abs(a - b) for a, b in zip(c, keep[near[c]])) for c in cols), '바뀐 픽셀 비율 %.2f%%' % (100 * sum(cnt[c] for c in cols if keep[near[c]] != c) / sum(cnt.values())))
else: near = {c: i for i, c in enumerate(keep)}
T = 255; pal = b''.join(bytes(c) for c in keep); pal += b'\0' * (768 - len(pal))
def index(m): b = m.tobytes(); return bytes(near[(b[i], b[i + 1], b[i + 2])] for i in range(0, len(b), 3))
def scale(b, w): 
    o = bytearray()
    for y in range(0, len(b), w):
        r = b[y:y + w]; big = bytes(v for v in r for _ in range(k)); o += big * k
    return bytes(o)
def lzw(data, bits=8):
    clear = 1 << bits; end = clear + 1; size = bits + 1; table = {bytes([i]): i for i in range(clear)}; nxt = end + 1; acc = clear; n = size; o = bytearray(); cur = b''
    def flush():
        nonlocal acc, n
        while n >= 8: o.append(acc & 255); acc >>= 8; n -= 8
    flush()
    for v in data:
        q = cur + bytes([v])
        if q in table: cur = q; continue
        acc |= table[cur] << n; n += size; flush()
        if nxt < 4096: table[q] = nxt; nxt += 1; size = size + 1 if nxt - 1 == 1 << size and size < 12 else size
        else: acc |= clear << n; n += size; flush(); table = {bytes([i]): i for i in range(clear)}; nxt = end + 1; size = bits + 1
        cur = bytes([v])
    acc |= table[cur] << n; n += size; flush(); acc |= end << n; n += size; flush()
    if n: o.append(acc & 255)
    s = bytearray([bits])
    for i in range(0, len(o), 255): c = o[i:i + 255]; s.append(len(c)); s += c
    s.append(0); return bytes(s)
f = bytearray(b'GIF89a' + struct.pack('<HHBBB', W * k, H * k, 0xF7, 0, 0) + pal + b'\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00'); prev = None; delay = round(100 / fps); pend = 0; frames = []
for m in ims:
    b = index(m)
    if prev is None: x0, y0, x1, y1 = 0, 0, W, H; d = b
    else:
        ch = [i for i in range(W * H) if b[i] != prev[i]]
        if not ch: frames[-1][0] += delay; continue
        ys = [i // W for i in (ch[0], ch[-1])]; y0, y1 = ys[0], ys[1] + 1; xs = [i % W for i in ch]; x0, x1 = min(xs), max(xs) + 1
        q = bytearray(b'\xff' * (W * H)); 
        for i in ch: q[i] = b[i]
        d = b''.join(bytes(q[y * W + x0:y * W + x1]) for y in range(y0, y1))
    frames.append([delay, x0, y0, x1, y1, d]); prev = b
for dl, x0, y0, x1, y1, d in frames:
    f += b'\x21\xf9\x04' + struct.pack('<BHB', 0b00000101, dl, T) + b'\0' + b'\x2c' + struct.pack('<HHHHB', x0 * k, y0 * k, (x1 - x0) * k, (y1 - y0) * k, 0) + lzw(scale(d, x1 - x0))
f += b'\x3b'; open(out, 'wb').write(f)
g = Image.open(out); n = 0; bad = 0; t = 0
import itertools
order = [i for i, m in enumerate(ims)]
for i in range(g.n_frames):
    g.seek(i); t += g.info['duration']
g.seek(0); a = g.convert('RGB').resize((W, H), 0); bad = sum(1 for p, q in zip(a.tobytes()[::3], bytes(c for v in index(ims[0]) for c in keep[v])[::3]) if p != q)
g.seek(g.n_frames - 1); a = g.convert('RGB').resize((W, H), 0); bad2 = sum(1 for p, q in zip(a.tobytes(), bytes(c for v in index(ims[-1]) for c in keep[v])) if p != q)
print('GIF', g.size, '프레임', g.n_frames, '%.2f초' % (t / 1000), '%.1fMB' % (len(f) / 1e6), '첫·끝 프레임 다시 읽어 틀린 값', bad, bad2)
