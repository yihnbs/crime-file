import io
R='/Users/yubin/whiteout/game/frontend/proto3d/js/'
def patch(name, pairs):
    p=R+name; s=io.open(p,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1, (name, s.count(a), a[:100])
        s=s.replace(a,b)
    io.open(p,'w',encoding='utf-8').write(s); print(name,'ok',len(pairs))
patch('office.js', [("cb(261, 10.4, 124.6, 14, 9.4, 12, 0.16);", "cb(253.8, 10.4, 124.8, 13.6, 9.4, 12, -0.05);")])
patch('stage.js', [
 ("'#ffb062', 92 * look.lamp, 120, 1.18, 0.85, 1.25", "'#ffc284', 92 * look.lamp, 120, 1.18, 0.85, 1.25"),
 ("new THREE.PointLight('#ff9c4e', 30 * look.lamp, 80, 1)", "new THREE.PointLight('#ffb878', 26 * look.lamp, 62, 1)"),
])
patch('pixel.js', [("+ 2.2 * ((p.l[1] - y) ** 2", "+ 5 * ((p.l[1] - y) ** 2")])
patch('looks.js', [("moon: { color: '#93b0f6', power: 5.4, from: [-0.3, 0.46, -0.84], ceiling: true, soft: 1.2 },", "moon: { color: '#93b0f6', power: 8.5, from: [-0.3, 0.36, -0.86], ceiling: true, soft: 1.2 },")])
