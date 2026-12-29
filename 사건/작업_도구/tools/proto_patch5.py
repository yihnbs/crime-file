import io
R='/Users/yubin/whiteout/game/frontend/proto3d/js/'
def patch(name, pairs):
    p=R+name; s=io.open(p,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1, (name, s.count(a), a[:100])
        s=s.replace(a,b)
    io.open(p,'w',encoding='utf-8').write(s); print(name,'ok',len(pairs))
patch('stage.js', [
 ("const CEILING_LAYER = 3; const LID_LAYER = 4;", "const CEILING_LAYER = 3; const LID_LAYER = 4; const WINDOW_LAYER = 5;   // 그림자 지도마다 골라 그리는 것들"),
 ("  scene.add(moon, moon.target);\n", """  scene.add(moon, moon.target);
  // 창 모양 달빛. 창틀·블라인드·인물만 그림자를 만들고 책상은 무시한다 → 바닥에 창살 무늬가 조각나지 않고 깔린다
  if (look.pane) {
    const w = all.pane = new THREE.DirectionalLight(look.pane.color, look.pane.power); w.position.copy(mid).addScaledVector(new THREE.Vector3(...look.pane.from).normalize(), 320); w.target.position.copy(mid); w.castShadow = true;
    Object.assign(w.shadow.camera, { left: -190, right: 190, top: 130, bottom: -130, near: 10, far: 700 }); w.shadow.mapSize.set(2048, 2048); w.shadow.bias = -0.0006; w.shadow.normalBias = 0.5; w.shadow.radius = 1.2;
    w.shadow.camera.layers.set(WINDOW_LAYER); w.shadow.camera.layers.enable(CEILING_LAYER); w.shadow.camera.layers.enable(SHADOW_LAYER); scene.add(w, w.target);
  }
"""),
 ("if (name === 'lid') m.layers.set(LID_LAYER); }", "if (name === 'lid') m.layers.set(LID_LAYER); if (name === 'shell') m.layers.enable(WINDOW_LAYER); }"),
])
patch('looks.js', [
 ("moon: { color: '#93b0f6', power: 8.5, from: [-0.3, 0.36, -0.86], ceiling: true, soft: 1.2 },",
  "moon: { color: '#93b0f6', power: 2.6, from: [-0.34, 0.74, -0.8], ceiling: true, soft: 1.2 },\n    pane: { color: '#8fadf8', power: 3.6, from: [-0.36, 0.42, -0.84] },"),
 ("// top: 이사실 천장 등,", "// pane: 바닥에 깔리는 창 모양 달빛, top: 이사실 천장 등,"),
])
