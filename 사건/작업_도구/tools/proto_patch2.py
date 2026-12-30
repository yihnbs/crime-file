import io
R='/Users/yubin/whiteout/game/frontend/proto3d/js/'
def patch(name, pairs):
    p=R+name; s=io.open(p,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1, (name, s.count(a), a[:100])
        s=s.replace(a,b)
    io.open(p,'w',encoding='utf-8').write(s); print(name,'ok',len(pairs))

patch('office.js', [
 ("seat: '#3a4668/weave', seat2: '#2f3956/weave'", "seat: '#525e86/weave', seat2: '#475378/weave'"),
 # 미닫이 유리문
 ("    // 안으로 열린 유리문\n    k.box(270.8, 0.4, 76, 1, 40, 1, M.rail); k.box(270.8, 0.4, 76, 1, 1.2, 15, M.rail); k.box(270.8, 39.4, 76, 1, 1, 15, M.rail); k.box(269.6, 17, 78.6, 1, 6, 1, M.trim);",
  "    // 오른쪽으로 밀어 둔 유리 미닫이문. 안쪽으로 튀어나온 게 없어야 어느 각도에서도 책상 위가 안 가려진다\n    for (const x of [272, 289]) k.box(x, 0.4, 89.4, 0.9, 40, 0.9, M.rail); for (const y of [0.4, 39.6]) k.box(272, y, 89.4, 17.9, 1, 0.9, M.rail); k.box(287.4, 17, 90.4, 0.8, 6, 0.6, M.trim);"),
 ("    k.quad([271.3, 1.6, 77], [271.3, 1.6, 90.8], [271.3, 39.4, 90.8], [271.3, 39.4, 77], k.atlas.face(ART.glass, 13.8, 37.8, 'l'));\n", ""),
 # 글씨 테이프
 ("ART.tapeText); tape(k, [271.4, 26.8, 93.2], [319, 28, 93.2], 1.8, 3.4, ART.tapeText);",
  "ART.tape);\n    const th = 11 / k.atlas.density.f[1]; const words = th < 9;   // 글자 점이 다 들어갈 만큼 넓을 때만 글씨를 넣는다 (뭉개진 글씨는 안 쓴다)\n    if (words) tape(k, [271.4, 24.4, 93.2], [319, 25, 93.2], 0.7, th, ART.tapeText); else tape(k, [271.4, 26.8, 93.2], [319, 28, 93.2], 1.4, 3.4, ART.tape);"),
 # 시신: 덮개가 몸 선을 따라가게, 주름은 색으로도
 ("const c = (v - 0.5) * 2; const edge = 0.9 + 0.09 * Math.sin(u * 17) + 0.05 * Math.sin(u * 41); const cc = c * edge;",
  "const c = (v - 0.5) * 2; const edge = Math.min(1, pick(u, 1) + 0.17 + 0.05 * Math.sin(u * 17) + 0.04 * Math.sin(u * 41)); const cc = c * edge;"),
 ("(u, v) => (u < 0.17 && u > 0.03 && v > 0.42 && v < 0.74 ? '#8f5a63' : '#eef1f8'));",
  "(u, v) => (u < 0.17 && u > 0.03 && v > 0.42 && v < 0.74 ? '#8a4f59' : ['#8f9bb8', '#b4bfd6', '#d2daea', '#dfe5f1'][Math.min(3, Math.abs(Math.sin(u * 21 + (v - 0.5) * 6)) * 4 | 0)]));"),
 # 대표가 서 있는 상자: 캐비닛과 틈이 벌어져 빛이 실처럼 새던 것
 ("cb(254, 0, 125, 14.4, 10.4, 13, 0.04);", "cb(252.8, 0, 125, 14.4, 10.4, 13, 0.02);"),
 # 천장 등 구멍
 ("  k.part('ceiling', () =>", "  // 이사실 천장 등이 새어 나갈 구멍만 뚫린 천장 (이것도 그림자 전용)\n  k.part('lid', () => { for (const [x, z, w, d] of [[-60, 0, 274, 300], [316, 0, 100, 300], [214, 0, 102, 60], [214, 90, 102, 210]]) k.box(x, WALL, z, w, 1, d, '#000000/flat', { under: true }); });\n  k.part('ceiling', () =>"),
 # 감식등: 머리는 덜 숙여서 빛나는 면이 보이게
 ("rx: Math.atan2(h - aim[1], flat) }, () => {", "rx: Math.atan2((h - aim[1]) * 0.3, flat) }, () => {"),
 ("      // 빛이 새지 않게 막는 날개 셋\n      k.at(0, 4.4, 0, { rx: -0.5 }, () => k.box(-6.6, 0, 0, 13.2, 0.5, 4.4, M.ink, { under: true }));\n", "      // 빛이 새지 않게 막는 날개\n"),
 ("k.box(-0.25, -3.8, 0, 0.5, 7.6, 3.8, M.ink)", "k.box(-0.25, -3.8, 0, 0.5, 7.6, 2.6, '#3b445e/metal')"),
 ("tone: '#30384f' });", "tone: '#5a6586' });"),
])
s=io.open(R+'office.js',encoding='utf-8').read()
a="G(272, 23, 92);"; assert s.count(a)==1
s=s.replace(a,"G(272, 23, 92); G(272.9, 16.1, 89.8);"); io.open(R+'office.js','w',encoding='utf-8').write(s)

patch('art.js', [
 ("hoodie: coat('hoodie', '#30384f', (g, w, h) => { g.r(w * 0.22, 0, w * 0.56, h * 0.36, '#3f4967'); g.r(w * 0.3, h * 0.08, w * 0.4, h * 0.2, '#1f2538'); g.r(w * 0.3, h * 0.56, w * 0.4, 2, '#8fa2cc'); })",
  "hoodie: coat('hoodie', '#5a6586', (g, w, h) => { g.r(w * 0.2, 0, w * 0.6, h * 0.38, '#6d7a9e'); g.r(w * 0.3, h * 0.08, w * 0.4, h * 0.2, '#39425e'); g.r(w * 0.28, h * 0.56, w * 0.44, 2, '#b9c8ea'); })"),
 ("for (const [q, t, a] of [[0.16, 3, 0.1], [0.3, 1, 0.14], [0.68, 2, 0.08]]) for", "for (const [q, t, a] of [[0.2, 3, 0.07], [0.34, 1, 0.08]]) for"),
 ("write(g, '출입금지', x, (h - t.h) >> 1, '#1b1a22', 'small'); for", "write(g, '출입금지', x, Math.max(1, (h - t.h) >> 1), '#1b1a22', 'small'); for"),
])

patch('stage.js', [
 ("const CEILING_LAYER = 3;", "const CEILING_LAYER = 3; const LID_LAYER = 4;"),
 ("  const M = look.moon; const mid", "  // 이사실 천장 등. 천장을 걷어 낸 모형이라 등은 안 보이고 빛만 방 모양대로 떨어진다\n  const top = all.top = new THREE.SpotLight('#eef3ff', look.top, 0, 0.27, 0.2, 0); top.position.set(265, 300, 74); top.target.position.set(265, 0, 75); top.castShadow = true; top.shadow.mapSize.set(1024, 1024);\n  Object.assign(top.shadow.camera, { near: 200, far: 330 }); top.shadow.bias = -0.0008; top.shadow.normalBias = 0.4; top.shadow.radius = 2; for (const l of [SHADOW_LAYER, LID_LAYER]) top.shadow.camera.layers.enable(l); scene.add(top, top.target);\n  const M = look.moon; const mid"),
 ("if (name === 'ceiling') m.layers.set(CEILING_LAYER); }", "if (name === 'ceiling') m.layers.set(CEILING_LAYER); if (name === 'lid') m.layers.set(LID_LAYER); }"),
 ("'#ffb974', 250 * look.lamp, 100, 1.12, 0.8, 1.35", "'#ffb468', 150 * look.lamp, 110, 1.16, 0.85, 1.25"),
 ("new THREE.PointLight('#ffa45c', 30 * look.lamp, 62, 1)", "new THREE.PointLight('#ff9f52', 34 * look.lamp, 74, 1)"),
 ("const rig = new Rig(look); const pipe = new PixelPipeline(canvas); pipe.grade(look.grade);", "const rig = new Rig(look); const pipe = new PixelPipeline(canvas); pipe.grade(look.grade); pipe.palette(look.palette);"),
])

patch('pixel.js', [
 ("const HEAD = `precision highp float; precision highp int;", "const HEAD = `precision highp float; precision highp int; precision highp sampler3D;"),
 ("uniform vec3 uTint; uniform ivec2 uOff; uniform vec2 uEdge; uniform int uView;", "uniform vec3 uTint; uniform ivec2 uOff; uniform vec2 uEdge; uniform int uView; uniform sampler3D tLut; uniform bool uPal;"),
 ("  if (!empty || L.x > .02) { L.x = floor(L.x*nl+.5+b)/nl; L.yz = floor(L.yz*nc+.5+b*.5)/nc; }\n  vec3 f = srgb(rgb(L));",
  "  bool pal = uPal && !who;                                          // 배경은 정해 둔 색(팔레트)만 쓴다\n  if (pal) L.x += b*.045; else if (!empty || L.x > .02) { L.x = floor(L.x*nl+.5+b)/nl; L.yz = floor(L.yz*nc+.5+b*.5)/nc; }\n  vec3 f = srgb(rgb(L)); if (pal) f = empty && L.x < .03 ? vec3(0.) : texelFetch(tLut, ivec3(f*63.+.5), 0).rgb;"),
 ("uEdge: new THREE.Vector2(3, 1.05), uView: 0,", "uEdge: new THREE.Vector2(3, 1.05), uView: 0, tLut: null, uPal: false,"),
 ("  render(scene, rig) {\n", '''  /** 배경 팔레트(hex 목록). 어떤 색이 어느 팔레트 색이 될지 64³ 표로 미리 만들어 둔다. null 이면 끈다 */
  palette(list) {
    const u = this.mCompose.uniforms; u.uPal.value = !!list; if (!list) return;
    const N = 64; const P = list.map((h) => { const v = parseInt(h.slice(1), 16); const c = [v >> 16, (v >> 8) & 255, v & 255]; return { c, l: oklab(c[0] / 255, c[1] / 255, c[2] / 255) }; });
    const d = new Uint8Array(N * N * N * 4); let i = 0;
    for (let b = 0; b < N; b++) for (let g = 0; g < N; g++) for (let r = 0; r < N; r++) {
      const [x, y, z] = oklab(r / 63, g / 63, b / 63); let best = 9; let q = P[0];
      for (const p of P) { const e = (p.l[0] - x) ** 2 + 2.2 * ((p.l[1] - y) ** 2 + (p.l[2] - z) ** 2); if (e < best) { best = e; q = p; } }
      d[i++] = q.c[0]; d[i++] = q.c[1]; d[i++] = q.c[2]; d[i++] = 255;
    }
    const t = new THREE.Data3DTexture(d, N, N, N); t.minFilter = t.magFilter = THREE.NearestFilter; t.unpackAlignment = 1; t.needsUpdate = true; u.tLut.value = t;
  }

  render(scene, rig) {
'''),
 ("export class PixelPipeline {", '''/** sRGB(0~1) → OKLab. 셰이더의 lab() 과 같은 식 */
export function oklab(r, g, b) {
  const f = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); const [x, y, z] = [f(r), f(g), f(b)];
  const l = Math.cbrt(0.4122214708 * x + 0.5363325363 * y + 0.0514459929 * z); const m = Math.cbrt(0.2119034982 * x + 0.6806995451 * y + 0.1073969566 * z); const s = Math.cbrt(0.0883024619 * x + 0.2817188376 * y + 0.6299787005 * z);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}

export class PixelPipeline {'''),
])
