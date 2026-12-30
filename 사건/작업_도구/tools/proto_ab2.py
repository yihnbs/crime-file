import io,re
R='/Users/yubin/whiteout/game/frontend/proto3d/js/'
def patch(name, pairs):
    p=R+name; s=io.open(p,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1, (name, s.count(a), a[:110])
        s=s.replace(a,b)
    io.open(p,'w',encoding='utf-8').write(s); print(name,'ok',len(pairs))

patch('play.js', [
 ("const look = (list, kind, name) => { for (const t of list) { const d = Math.hypot(t.x - x, t.y - y); if (d < (t.r ?? 22) + REACH && d < bd)", "const look = (list, kind, name, reach = 0) => { for (const t of list) { const d = Math.hypot(t.x - x, t.y - y); if (d < (t.r ?? 22) + reach && d < bd)"),
 ("look(P.spots, 'spot', (t) => t.label);", "look(P.spots, 'spot', (t) => t.label, REACH);"),
])

patch('stage.js', [
 ("function materials(map) {\n", """/** 시야가 돈 만큼 꼭짓점을 옆으로 민다. 화면 위치만 바꾸므로 빛과 그림자 계산은 그대로다 */
const skew = (s, sway) => {
  s.uniforms.uSway = sway;
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\\nattribute float az; uniform vec4 uSway;').replace('#include <project_vertex>', '#include <project_vertex>\\n gl_Position.x += floor(uSway.x*(az-uSway.y)*uSway.z+.5)*uSway.w;');
};

function materials(map, sway) {
"""),
 ("  room.onBeforeCompile = (s) => {   // glow: 화면·LED·전구처럼 스스로 빛나는 면\n", "  const lit = (s) => {   // glow: 화면·LED·전구처럼 스스로 빛나는 면\n    skew(s, sway);\n"),
 ("totalEmissiveRadiance += diffuseColor.rgb*vGlow;');\n  };\n  return {\n    room,\n", """totalEmissiveRadiance += diffuseColor.rgb*vGlow;');
  };
  room.onBeforeCompile = lit;
  // 옆벽: 카메라가 그 벽 바깥으로 돌아가면 밑동만 남기고 스르륵 낮춘다. 안 그러면 벽이 방을 가린다
  const wall = () => { const m = room.clone(); const drop = m.userData.drop = { value: 0 }; m.onBeforeCompile = (s) => { lit(s); s.uniforms.uDrop = drop; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\\nuniform float uDrop;').replace('#include <begin_vertex>', '#include <begin_vertex>\\n transformed.y = mix(transformed.y, min(transformed.y, 3.4), uDrop);'); }; return m; };
  const bare = (o) => { const m = new THREE.MeshBasicMaterial(o); m.onBeforeCompile = (s) => skew(s, sway); return m; };
  return {
    room, wallL: wall(), wallR: wall(),
"""),
 ("    city: new THREE.MeshBasicMaterial({ map,", "    city: bare({ map,"),
 ("    mask: new THREE.MeshBasicMaterial({", "    mask: bare({"),
 ("    glass: new THREE.MeshBasicMaterial({ map, vertexColors: true, side: THREE.DoubleSide, ...keepMask(false) }),\n  };\n}\n",
  """    glass: bare({ map, vertexColors: true, side: THREE.DoubleSide, ...keepMask(false) }),
  };
}

/** 인물 발밑의 둥근 그늘 */
function blobMaterial(map, shift) {
  const m = new THREE.MeshBasicMaterial({ map, vertexColors: true, ...keepMask(false) });
  m.onBeforeCompile = (s) => { s.uniforms.uShift = shift; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\\nuniform float uShift;').replace('#include <project_vertex>', '#include <project_vertex>\\n gl_Position.x += uShift*2./640.;'); };
  return m;
}
"""),
 ("const mat = materials(map); const parts = {};", "const sway = { value: rig.sway }; const mat = materials(map, sway); const parts = {};"),
 ("mat[name] || mat.room); m.name = name;", "mat[name] || mat.room); m.name = name; m.frustumCulled = false;"),
 ("  for (const c of cast) actors[c.id] = new Actor(scene, rig, sheets[c.id], actorMaterial(sheets[c.id], look.fill), mat.glass, atlas, c);",
  "  for (const c of cast) { const shift = { value: 0 }; actors[c.id] = new Actor(scene, rig, sheets[c.id], actorMaterial(sheets[c.id], look.fill, shift), blobMaterial(map, shift), atlas, shift, c); }\n  /** 카메라가 벽 바깥으로 1.5도만 돌아가도 그 벽은 다 낮아진다 */\n  const walls = () => { const t = rig.turn / 1.5; if (parts.wallL) mat.wallL.userData.drop.value = Math.max(0, Math.min(1, -t)); if (parts.wallR) mat.wallR.userData.drop.value = Math.max(0, Math.min(1, t)); };"),
 ("return { THREE, scene, rig, pipe, parts, actors, lights: L, look, place: P, render:", "return { THREE, scene, rig, pipe, parts, actors, lights: L, look, place: P, walls, render:"),
])

p=R+'office.js'; s=io.open(p,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]); s=s.replace(a,b)
r("import * as ART from './art.js';", "import * as ART from './art.js';\nimport { slab } from './kit.js';")
r("const at = (k, x, z, ry, fn, y = 0) => k.at(x, y, z, { ry }, fn);", "const at = (k, x, z, ry, fn, y = 0) => k.at(x, y, z, { ry }, () => k.hold(slab(k.m.elements[14]), fn));   // 통째로 한 깊이를 따른다")
r("const desktop = (k, kx = 0, dev = false) => { k.box(kx - 5,", "const desktop = (k, kx = 0, dev = false) => at(k, 0, 0, 0, () => { k.box(kx - 5,")
# 의자: 좌판과 등받이를 따로 묶는다
r("""  k.at(x, 0, z, { ry }, () => {
    for (let i = 0; i < 5; i++) k.at(0, 0, 0, { ry: (i * Math.PI * 2) / 5 }""", """  const back = slab(z + 4 * Math.cos(ry));   // 좌판과 등받이가 따로 밀려야 의자에도 앞뒤가 생긴다
  k.at(x, 0, z, { ry }, () => {
    k.hold(slab(z), () => {
    for (let i = 0; i < 5; i++) k.at(0, 0, 0, { ry: (i * Math.PI * 2) / 5 }""")
r("""    k.box(-0.8, 7.4, 3.8, 1.6, 4, 0.9, M.dsteel);
    k.at(0, 9.8, 3.6, { rx: 0.1 }, () => k.box(-4.5, 0, 0, 9, 9.8, 1.3, c));
    for (const s of [-1, 1]) {""", """    for (const s of [-1, 1]) {""")
r("""k.box(s * 5.4 - 0.4, 7, 0.2, 0.8, 3.6, 1, M.dsteel); }
""", """k.box(s * 5.4 - 0.4, 7, 0.2, 0.8, 3.6, 1, M.dsteel); }
    });
    k.hold(back, () => {
    k.box(-0.8, 7.4, 3.8, 1.6, 4, 0.9, M.dsteel);
    k.at(0, 9.8, 3.6, { rx: 0.1 }, () => k.box(-4.5, 0, 0, 9, 9.8, 1.3, c));
""")
r("""k.box(-3, 3.2, 3, 2, 8.4, 0.7, `${o.scarf}/weave`); }
      });
    }
  });""", """k.box(-3, 3.2, 3, 2, 8.4, 0.7, `${o.scarf}/weave`); }
      });
    }
    });
  });""")
# 바닥들은 화면 한 줄씩
r("    k.quad([0, 0.01, 180], [320, 0.01, 180], [320, 0.01, 57], [0, 0.01, 57], k.atlas.face(ART.carpet, 320, 123, 't'));",
  "    k.quad([-4, -0.05, 183], [324, -0.05, 183], [324, -0.05, 53], [-4, -0.05, 53], null, '#343c58');   // 줄마다 밀릴 때 벽과의 틈으로 어둠이 새지 않게 받친다\n    k.floor(0, 57, 320, 180, 0.01, k.atlas.face(ART.carpet, 320, 123, 't'));")
r("    k.quad([9, 0.08, 179.4], [59, 0.08, 179.4], [59, 0.08, 163], [9, 0.08, 163], k.atlas.face(ART.rug, 50, 16.4, 't'));", "    k.floor(9, 163, 59, 179.4, 0.08, k.atlas.face(ART.rug, 50, 16.4, 't'));")
r("    k.quad([211, 0.1, 91.4], [320, 0.1, 91.4], [320, 0.1, 57], [211, 0.1, 57], k.atlas.face(ART.plank, 109, 34.4, 't'));", "    k.floor(211, 57, 320, 91.4, 0.1, k.atlas.face(ART.plank, 109, 34.4, 't'));")
r("    k.box(145.6, 0.05, 170, 23, 0.4, 9, '#3a4362/weave');", "    k.floor(145.6, 170, 168.6, 179, 0.3, k.atlas.mat('#3a4362/weave', 23, 9, 't'));")
# 옆벽: 바깥면은 없애고(바깥에서 보면 방 안이 보이게) 밑동만 남긴다
r("""    k.poly([...shape].reverse().map(([z, y]) => [-4, y, z]), uv, null, '#0d101b');
    k.box(0, 0, 57, 0.7, 3, 123, '#4c546d/plain');""", """    k.quad([-4, 0, 53], [-4, 0, 183], [-4, 3.4, 183], [-4, 3.4, 53], null, '#39425f');
    k.box(0, 0, 57, 0.7, 3, 123, { l: null, all: '#4c546d/plain' });""")
r("k.box(0, 20, 88, 0.8, 19, 26, { r: ART.cork, all: M.trim }); k.box(0, 17, 120, 0.5, 18, 13, { r: ART.poster, all: M.white });", "k.box(0, 20, 88, 0.8, 19, 26, { r: ART.cork, l: null, all: M.trim }); k.box(0, 17, 120, 0.5, 18, 13, { r: ART.poster, l: null, all: M.white });")
r("""    k.poly(shape.map(([z, y]) => [324, y, z]), uv, null, '#0d101b');
    k.box(319.3, 0, 57, 0.7, 3, 123, '#4c546d/plain');
    k.box(318.6, 11, 156, 1.4, 6.4, 3.2, '#b23a44/plain');""", """    k.quad([324, 0, 183], [324, 0, 53], [324, 3.4, 53], [324, 3.4, 183], null, '#39425f');
    k.box(319.3, 0, 57, 0.7, 3, 123, { r: null, all: '#4c546d/plain' });
    k.box(317.4, 11, 156, 2.6, 6.4, 3.2, { r: null, all: '#b23a44/plain' });""")
r("k.box(319, 24, 66, 1, 13, 10, { l: ART.photo, all: M.dsteel });", "k.box(319, 24, 66, 1, 13, 10, { l: ART.photo, r: null, all: M.dsteel });")
# 흩어진 묶음들을 한 덩어리로
r("    k.at(305.5, 4.8, 69, { ry: 0.5, rz: 1.5 }, () => {", "    k.hold(70, () => k.at(305.5, 4.8, 69, { ry: 0.5, rz: 1.5 }, () => {")
r("Math.sin(i * 1.257) * 4.6], 0.5, M.dsteel); });", "Math.sin(i * 1.257) * 4.6], 0.5, M.dsteel); }));")
r("    k.at(279, 1.3, 84.5, { rz: 1.57, ry: 0.4 }, () => mug(k, 0, 0, '#dfe3ec'));\n    k.poly(", "    k.hold(84, () => { k.at(279, 1.3, 84.5, { rz: 1.57, ry: 0.4 }, () => mug(k, 0, 0, '#dfe3ec'));\n    k.poly(")
r("[[0, 0], [0, 0], [0, 0], [0, 0], [0, 0]], null, '#3b2c2b');", "[[0, 0], [0, 0], [0, 0], [0, 0], [0, 0]], null, '#3b2c2b'); });")
r("  k.part('spot:body', () => {\n", "  k.part('spot:body', () => k.hold(70, () => {\n")
r("[[0, 0], [0, 0], [0, 0], [0, 0], [0, 0]], null, '#4a1824');\n  });", "[[0, 0], [0, 0], [0, 0], [0, 0], [0, 0]], null, '#4a1824');\n  }));")
r("k.part('spot:phone', () => k.at(268, 14.3, 65, { ry: 0.25 }, () => {", "k.part('spot:phone', () => at(k, 268, 65, 0.25, () => {")
r("'#7f8cab/flat'); tent(k, -3.9, 0.6, 3); }));", "'#7f8cab/flat'); tent(k, -3.9, 0.6, 3); }, 14.3));")
r("k.part('spot:diary', () => k.at(284, 14, 66.5, { ry: -0.14 }, () => {", "k.part('spot:diary', () => at(k, 284, 66.5, -0.14, () => {")
r("'#c9d0de/flat'); tent(k, -6.6, 1.4, 4); }));", "'#c9d0de/flat'); tent(k, -6.6, 1.4, 4); }, 14));")
r("  k.part('spot:trophy', () => {\n    k.at(254, 1.5, 79.4,", "  k.part('spot:trophy', () => {\n    k.hold(80, () => { k.at(254, 1.5, 79.4,")
r("[[0, 0], [0, 0], [0, 0], [0, 0]], null, '#4a1824');\n    tent(", "[[0, 0], [0, 0], [0, 0], [0, 0]], null, '#4a1824'); });\n    tent(")
r("function tent(k, x, z, n) { k.at(x, 0, z, () => {", "function tent(k, x, z, n) { at(k, x, z, 0, () => {")
r("    k.at(26.5, 17, 78, { rx: -0.5 }, () => {", "    k.hold(78, () => k.at(26.5, 17, 78, { rx: -0.5 }, () => {")
r("k.box(2.6, 1.2, -1, 0.9, 0.3, 0.9, '#7fe0a4/flat', { glow: 1.4 }); });", "k.box(2.6, 1.2, -1, 0.9, 0.3, 0.9, '#7fe0a4/flat', { glow: 1.4 }); }));")
r("const cb = (x, y, z, w, h, d, r) => at(k, x, z, r, () => k.box(-w / 2, 0, -d / 2, w, h, d, { f: ART.boxFace, t: ART.boxTop, all: '#a08059/card' }), y);", "const cb = (x, y, z, w, h, d, r) => k.at(x, y, z, { ry: r }, () => k.box(-w / 2, 0, -d / 2, w, h, d, { f: ART.boxFace, t: ART.boxTop, all: '#a08059/card' }));")
r("function leaves(k, x, y, z, n, len, up, seed) {\n", "function leaves(k, x, y, z, ...o) { k.hold(slab(z), () => leaf(k, x, y, z, ...o)); }\nfunction leaf(k, x, y, z, n, len, up, seed) {\n")
r("    k.at(17, 6.6, 153, { rz: -0.25, ry: 0.2 }, () => k.box(", "    at(k, 17, 153, 0, () => k.at(0, 6.6, 0, { rz: -0.25, ry: 0.2 }, () => k.box(")
r("-5, 0, -4, 10, 2.6, 8, '#cfd6e4/cloth'));", "-5, 0, -4, 10, 2.6, 8, '#cfd6e4/cloth')));")
# 스탠드 전체를 한 덩어리로
r("    k.cyl(82, DESK, 102.6, 2.3, 2.1, 0.9, 9, M.black", "    k.hold(104, () => { k.cyl(82, DESK, 102.6, 2.3, 2.1, 0.9, 9, M.black")
r("'#ffe2b8/flat', { glow: 1.2 }); });", "'#ffe2b8/flat', { glow: 1.2 }); }); });")
# 감식등
r("export function ledStand(k, { pos: [x, h, z], aim }) {\n  k.at(x, 0, z, () => {", "export function ledStand(k, { pos: [x, h, z], aim }) {\n  at(k, x, z, 0, () => {")
# 창밖 건물: 한 채씩 묶고, 먼 줄일수록 더 많이 밀린다 (실제 거리의 절반만큼만. 다 주면 너무 빨리 미끄러진다)
r("        k.box(x, top - H, z - d, w, H, d, {", "        k.hold(57 + (z - 57) * 0.5, () => {\n        k.box(x, top - H, z - d, w, H, d, {")
r("1.2, 1.2, 1.2, '#ff6a6a/flat'); }\n        x += w", "1.2, 1.2, 1.2, '#ff6a6a/flat'); }\n        });\n        x += w")
io.open(p,'w',encoding='utf-8').write(s); print('office.js ok')
