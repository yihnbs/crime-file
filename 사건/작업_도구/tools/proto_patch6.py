import io
R='/Users/yubin/whiteout/game/frontend/proto3d/js/'
def patch(name, pairs):
    p=R+name; s=io.open(p,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1, (name, s.count(a), a[:100])
        s=s.replace(a,b)
    io.open(p,'w',encoding='utf-8').write(s); print(name,'ok',len(pairs))
patch('art.js', [("off: scr('off', '#0e121d', (g, w, h) => { for (let i = 0; i < h * 0.7; i++) g.r(w * 0.62 + i, i, 2, 1, '#1b2233'); }),",
  "off: scr('off', '#1e2740', (g, w, h) => { g.r(0, 0, w, 1, '#33405f'); for (let i = 0; i < h * 0.7; i++) g.r(w * 0.62 + i, i, 2, 1, '#3a4869'); }),")])
patch('office.js', [("{ f: ART.boxFace, t: '#3a3038/plain', all: '#a08059/card' }); k.at(-5, 5.6, 0", "{ f: ART.boxFace, t: '#6e5b4c/plain', all: '#a08059/card' }); k.at(-5, 5.6, 0"),
 ("glow: { f: scr === ART.SCREEN.off ? 0.1 : 0.95 }", "glow: { f: scr === ART.SCREEN.off ? 0.22 : 0.95 }")])
