import io
R='/Users/yubin/whiteout/game/frontend/proto3d/js/'
def patch(name, pairs):
    p=R+name; s=io.open(p,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1, (name, s.count(a), a[:100])
        s=s.replace(a,b)
    io.open(p,'w',encoding='utf-8').write(s); print(name,'ok',len(pairs))
patch('art.js', [
 ("sheet: scr('sheet', '#bfd8f4', (g, w, h, r) => { g.r(0, 0, w, 2, '#2f64ac'); for (let y = 4; y < h; y += 2) g.r(0, y, w, 1, '#98bbe4'); for (let x = 5; x < w; x += 5) g.r(x, 2, 1, h, '#98bbe4');",
  "sheet: scr('sheet', '#94bcee', (g, w, h, r) => { g.r(0, 0, w, 2, '#2a5a9e'); for (let y = 4; y < h; y += 2) g.r(0, y, w, 1, '#739fd8'); for (let x = 5; x < w; x += 5) g.r(x, 2, 1, h, '#739fd8');"),
 ("mail: scr('mail', '#c4daf3', (g, w, h) => { g.r(0, 0, w * 0.25, h, '#2f64ac');", "mail: scr('mail', '#98bfee', (g, w, h) => { g.r(0, 0, w * 0.25, h, '#2a5a9e');"),
])
patch('office.js', [
 ("glow: { f: scr === ART.SCREEN.off ? 0.1 : 1.15 }", "glow: { f: scr === ART.SCREEN.off ? 0.1 : 0.95 }"),
 ("{ k.box(235.6, 0.1, z - 1, 3.6, 1.3, 2, '#1c1f2c/plain'); k.box(235.8, 1.3, z - 0.9, 1.6, 1.2, 1.8, '#1c1f2c/plain'); }",
  "{ k.box(235.4, 0.1, z - 1.1, 3.2, 1.4, 2.2, { r: '#a9a3a6/flat', all: '#4c4250/leather' }); k.box(235.4, 1.5, z - 0.9, 1.6, 1.4, 1.8, '#4c4250/leather'); }"),
 # 컵라면은 전구 바로 밑에서 비켜 둔다
 ("at(k, 11.2, 4, 0, () => { k.cyl(0, 0, 0, 1.9, 2.5, 4, 9, ART.ramen", "at(k, 12, 5.6, 0, () => { k.cyl(0, 0, 0, 1.9, 2.5, 4, 9, ART.ramen"),
 ("sheet(k, 6.6, 6.4, -0.12, ART.coupon, 5.4, 3); cactus(k, 14.2, 6.6);", "sheet(k, 6, 6.6, -0.12, ART.coupon, 5.4, 3); cactus(k, 14.4, -1.4);"),
])
patch('stage.js', [
 ("'#ffb468', 150 * look.lamp, 110, 1.16, 0.85, 1.25", "'#ffb062', 92 * look.lamp, 120, 1.18, 0.85, 1.25"),
 ("new THREE.PointLight('#ff9f52', 34 * look.lamp, 74, 1)", "new THREE.PointLight('#ff9c4e', 30 * look.lamp, 80, 1)"),
])
patch('looks.js', [
 ("fill: [0.4, 0.44, 0.64], room: 30, top: 2.5,", "fill: [0.4, 0.44, 0.64], room: 30, top: 3.0,"),
 ("{ pos: [311, 41, 73], aim: [234, 0, 102], power: 4200, angle: 0.8, soft: 0.8 },", "{ pos: [311, 41, 73], aim: [228, 0, 90], power: 3900, angle: 0.72, soft: 0.8 },"),
 ("{ pos: [217, 41, 64], aim: [254, 0, 104], power: 2000, angle: 0.62, soft: 1.2 },", "{ pos: [217, 41, 64], aim: [252, 0, 106], power: 2300, angle: 0.62, soft: 1.2 },"),
 ("lamp: 1.1, screens: 0.9, palette", "lamp: 1.25, screens: 0.9, palette"),
])
