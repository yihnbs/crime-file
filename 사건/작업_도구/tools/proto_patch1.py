import io
R='/Users/yubin/whiteout/game/frontend/proto3d/js/'
def patch(name, pairs):
    p=R+name; s=io.open(p,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1, (name, s.count(a), a[:90])
        s=s.replace(a,b)
    io.open(p,'w',encoding='utf-8').write(s); print(name,'ok',len(pairs))

patch('office.js', [
 ("clock: [199, 41, 58], balloons: [198, 34, 73]", "clock: [199, 41, 58], balloons: [197, 30, 73]"),
 # 깔개
 ("    k.box(-4, -0.4, 180, 328, 0.8, 3, '#6b748e/metal');\n",
  "    k.box(-4, -0.4, 180, 328, 0.8, 3, '#6b748e/metal');\n    k.quad([9, 0.08, 179.4], [59, 0.08, 179.4], [59, 0.08, 163], [9, 0.08, 163], k.atlas.face(ART.rug, 50, 16.4, 't'));\n"),
 # 감식 가방: 시신 앞을 비우고 오른쪽으로
 ("    sheet(k, 243, 83, 0.6, ART.approval); sheet(k, 289, 82, -0.35); sheet(k, 296, 86.5, 0.9, ART.approval); sheet(k, 301, 80.6, 0.2);",
  "    sheet(k, 243, 84.4, 0.6, ART.approval); sheet(k, 286.6, 80, -0.35); sheet(k, 294, 78, 0.9, ART.approval); sheet(k, 300.6, 77.4, 0.2);"),
 ("    k.box(218, 0.1, 82, 14, 3.4, 7, { t: ART.caseTop, all: M.alu }); k.at(225, 3.5, 82, { rx: -0.35 }, () => k.box(-7, 0, -1, 14, 6.6, 1, { f: '#39415a/plain', all: M.alu }));",
  "    k.box(287, 0.1, 83, 14, 3.4, 7, { t: ART.caseTop, all: M.alu }); k.at(301, 3.5, 86.5, { rz: -0.5 }, () => k.box(0, 0, -3.5, 1, 6, 7, { l: '#39415a/plain', all: M.alu }));"),
 # 폴리스 라인: 트로피를 안 가리는 높이로
 ("tape(k, [211, 27.5, 93.2], [253.4, 26.6, 93.2], 1.6, 3.4, ART.tapeText)", "tape(k, [211, 27.8, 93.2], [253.4, 27, 93.2], 0.9, 3.4, ART.tapeText)"),
 ("    tape(k, [253.6, 33, 93], [271, 12.5, 93], 0.7, 2.2, ART.tape); tape(k, [253.6, 14, 93.2], [271, 30, 93.2], 1.2, 2.2, ART.tape);",
  "    tape(k, [253.6, 37, 93], [271, 14, 93], 0.5, 2.2, ART.tape); tape(k, [253.6, 6, 93.2], [271, 32, 93.2], 0.7, 2.2, ART.tape);"),
 # 간판: 유리벽 난간 위에 세운다
 ("    const s = sign(k, 285.6, 35.6, 92.9, '재무이사실', { bg: '#e3e8f2', fg: '#1b2338' });\n    k.box(285.6 - s.W / 2, 35.6 - s.H / 2 - 0.9, 92.9, s.W, 0.8, 0.8, '#d9b964/flat');",
  "    sign(k, 232, null, 92, '재무이사실', { bg: '#dbe3f2', fg: '#1b2338', glow: 0.2, on: top + 1.8 });"),
 ("function sign(k, cx, cy, z, str, o = {}) {\n  const p = ART.plate(str, o); const [fx, fy] = k.atlas.density.f; const W = p.w / fx; const H = p.h / fy;",
  "function sign(k, cx, cy, z, str, o = {}) {\n  const p = ART.plate(str, o); const [fx, fy] = k.atlas.density.f; const W = p.w / fx; const H = p.h / fy; if (o.on !== undefined) cy = o.on + H / 2;   // on: 이 높이 위에 세운다"),
 ("sign(k, 301, 34.4, 142, '서버실', { bg: '#cfd7e6', fg: '#1b2338', pad: [3, 1] });", "sign(k, 301, null, 142, '서버실', { bg: '#cfd7e6', fg: '#1b2338', pad: [3, 1], glow: 0.12, on: 31.6 });"),
 # 풍선: 벽시계 아래로
 ("[[205.6, 43, 74, 5.2, '#dcbf6c'], [194.4, 38.4, 75, 5, '#eceff8'], [200, 48.6, 70, 5, '#5673b8'], [189.6, 46, 71.4, 4.8, '#dcbf6c']]",
  "[[204.6, 33, 74, 5.2, '#dcbf6c'], [194, 28.6, 76, 5, '#eceff8'], [198.4, 36.6, 70, 5, '#5673b8'], [188.4, 35.4, 71.4, 4.8, '#dcbf6c']]"),
 # 스탠드: 갓이 보이게
 ("() => { k.cyl(0, 0, 0, 3.5, 1.5, 3.4, 9, '#f0a860/plain', { top: '#f0a860/flat', glow: 0.62 }); k.cyl(0, -0.3, 0, 2.9, 2.9, 0.3, 9, '#ffd9a0/flat', { glow: 1.4 }); }",
  "() => { k.cyl(0, 0.5, 0, 4.1, 1.7, 3.8, 10, '#cfc6bb/plain', { top: '#a79f98/flat', glow: 0.1 }); k.cyl(0, 0, 0, 4.2, 4.1, 0.6, 10, '#ffcf96/flat', { top: null, glow: 1 }); k.cyl(0, -0.2, 0, 3.4, 3.4, 0.2, 9, '#ffe2b8/flat', { glow: 1.2 }); }"),
])
p=R+'office.js'; s=io.open(p,encoding='utf-8').read()
a=s.index("function city(k, rnd) {"); b=s.index("/** 감식용 LED 스탠드."); c=s.index("export function buildOffice(")
city='''function city(k, rnd) {
  // 내려다보는 각도에 맞춰 지붕 높이를 정한다: 가까운 줄은 창 아래쪽에, 먼 줄은 위쪽에 겹겹이 보인다
  const { pitch, yaw } = k.atlas.rig; const s = Math.tan(pitch) / Math.cos(yaw); const ROWS = 8; const G = 10 - s * 270 - 40;
  k.part('city', () => {
    k.quad([-420, G, 40], [900, G, 40], [900, G, -520], [-420, G, -520], k.atlas.face(ART.street, 300, 200, 't'));
    for (let row = 0; row < ROWS; row++) {
      const z = 42 - row * 30; const haze = Math.min(2, (row / 2.6) | 0);
      for (let x = -260 + rnd() * 12; x < 760;) {
        const w = 9 + ((rnd() * 4) | 0) * 4; const d = rnd() < 0.6 ? 6 : 9; const seen = 9 + row * 5.4 + rnd() * rnd() * 19; const top = seen - s * (55 - z); const i = (rnd() * 5) | 0; const f = ART.tower(i, haze); const H = 52;
        k.box(x, top - H, z - d, w, H, d, { f, l: f, r: f, t: ART.roof(haze), b: null });
        if (rnd() < 0.35) k.box(x + w * 0.25, top, z - d * 0.75, w * 0.35, 1.6 + rnd() * 1.6, d * 0.4, ['#1d2542/flat', '#26325a/flat', '#314071/flat'][haze]);
        if (rnd() < 0.1) { k.box(x + w * 0.5, top, z - d * 0.5, 0.6, 6, 0.6, '#3a466e/flat'); k.box(x + w * 0.5 - 0.3, top + 6, z - d * 0.5, 1.2, 1.2, 1.2, '#ff6a6a/flat'); }
        x += w + 1.6 + rnd() * 4;
      }
    }
  });
}

'''
led='''/** 감식용 LED 스탠드. 조명 설정(looks.js)이 자리와 방향을 정한다 */
export function ledStand(k, { pos: [x, h, z], aim }) {
  k.at(x, 0, z, () => {
    for (let i = 0; i < 3; i++) { const a = i * 2.094 + 0.5; k.rod([0, 10, 0], [Math.cos(a) * 4.8, 0, Math.sin(a) * 4.8], 0.35, M.dsteel); }
    k.rod([0, 5, 0], [0, h - 3, 0], 0.42, M.steel);
    const dx = aim[0] - x; const dz = aim[2] - z; const flat = Math.hypot(dx, dz);
    k.at(0, h, 0, { ry: Math.atan2(dx, dz), rx: Math.atan2(h - aim[1], flat) }, () => {
      k.box(-6.6, -4.4, -1.6, 13.2, 8.8, 1.7, '#3b445e/metal', { under: true });
      k.quad([-5.8, -3.6, 0.2], [5.8, -3.6, 0.2], [5.8, 3.6, 0.2], [-5.8, 3.6, 0.2], null, '#eef4ff', 1.5);
      for (const u of [-2, 2]) k.box(u - 0.2, -3.6, 0.2, 0.4, 7.2, 0.2, '#9fb0cf/flat', { glow: 0.5 });
      // 빛이 새지 않게 막는 날개 셋
      k.at(0, 4.4, 0, { rx: -0.5 }, () => k.box(-6.6, 0, 0, 13.2, 0.5, 4.4, M.ink, { under: true }));
      for (const u of [-1, 1]) k.at(u * 6.6, 0, 0, { ry: u * 0.5 }, () => k.box(-0.25, -3.8, 0, 0.5, 7.6, 3.8, M.ink));
    });
  });
}

'''
s=s[:a]+city+led+s[c:]
io.open(p,'w',encoding='utf-8').write(s)

patch('art.js', [
 ("  const C = ['#5b6483', '#525b79'];", "  const C = ['#616a87', '#5a6380']; const D = ['#4e5775', '#48516e'];   // 통로는 밝은 타일, 책상 구역은 어두운 타일"),
 ("    const c = C[(i + j) & 1]; g.r(x0, y0", "    const c = (i > 2 && i < 12 && j > 0 && j < 5 ? D : C)[(i + j) & 1]; g.r(x0, y0"),
 ("export const plank = P('plank'", "export const rug = P('rug', (g, w, h, r) => { g.r(0, 0, w, h, '#3d4a5e'); for (let i = 0; i < w * h * 0.12; i++) g.r(r() * w, r() * h, 1, 1, r() < 0.5 ? '#465469' : '#354153'); for (const q of [2, 4]) { g.r(q, q, w - q * 2, 1, '#8d97a8'); g.r(q, h - 1 - q, w - q * 2, 1, '#8d97a8'); g.r(q, q, 1, h - q * 2, '#8d97a8'); g.r(w - 1 - q, q, 1, h - q * 2, '#8d97a8'); } });\nexport const plank = P('plank'"),
 ("for (const [q, t, a] of [[0.1, 4, 0.05], [0.34, 1, 0.09]]) for (let y = 0; y < h; y++) g.r(w * q + (h - y) * 0.45, y, t, 1, A('170,200,255', a));", "for (let y = 0; y < h; y++) g.r(w * 0.1 + (h - y) * 0.45, y, 7, 1, A('170,200,255', 0.045));"),
])
p=R+'art.js'; s=io.open(p,encoding='utf-8').read()
a=s.index("export const tower = (i, dim)")
s=s[:a]+'''/** haze: 0 가까운 줄 … 2 먼 줄. 멀수록 밤안개에 잠겨 푸르스름해지고 불빛은 잘아진다 */
export const tower = (i, haze) => P(`tower_${i}_${haze}`, (g, w, h, r) => {
  const base = [['#0f1428', '#121930', '#0d1224'], ['#182142', '#1b2549', '#151d3a'], ['#243159', '#283763', '#202b50']][haze][i % 3];
  g.r(0, 0, w, h, base); g.r(0, 0, 1, h, shade(base, 0.1)); g.r(0, 0, w, 1, shade(base, 0.16));
  const lit = [['#e6eefc', '#b9d0f6', '#efe2b8', '#8fb0e6'], ['#bccdee', '#93b1e4', '#d2c9a8', '#7391c9'], ['#8fa6d6', '#7a94c9', '#aaa695', '#6a83ba']][haze];
  const p = [0.2, 0.42, 0.3, 0.55, 0.14][i]; const sx = i === 1 ? 2 : 3; const c = lit[i % 4];
  for (let y = 3; y < h - 1; y += 3) {
    const whole = r() < 0.08;                                                          // 야근하는 층은 한 줄이 통째로 켜져 있다
    for (let x = 2; x < w - 1; x += sx) g.r(x, y, i === 3 ? 2 : 1, 1, whole || r() < p ? (r() < 0.75 ? c : lit[(r() * 4) | 0]) : shade(base, 0.05));
  }
});
export const roof = (haze) => P(`roof_${haze}`, (g, w, h, r) => { const c = ['#161c33', '#1f2a4e', '#2c3b69'][haze]; g.r(0, 0, w, h, c); g.r(0, h - 1, w, 1, shade(c, 0.12)); for (let i = 0; i < w * h * 0.03; i++) g.r(r() * w, r() * h, 2, 1, shade(c, 0.07)); });
export const street = P('street', (g, w, h, r) => { g.r(0, 0, w, h, '#0c1122'); for (let i = 0; i < w * h * 0.004; i++) g.r(r() * w, r() * h, 1, 1, ['#7d8fb8', '#c9b98f', '#9a4c55'][(r() * 3) | 0]); });
'''
io.open(p,'w',encoding='utf-8').write(s)

patch('pixel.js', [
 ("  c = mix(c, .78+.22*(1.-exp(-(c-.78)/.22)), step(.78,c));          // 밝은 곳만 부드럽게 눌러 준다",
  "  float m = max(c.r,max(c.g,c.b)); c = mix(c, vec3(m), .5*smoothstep(.7,2.6,m));   // 아주 밝으면 흰 쪽으로 → 스탠드 밑이 불처럼 타지 않는다\n  c = mix(c, .78+.22*(1.-exp(-(c-.78)/.22)), step(.78,c));          // 밝은 곳만 부드럽게 눌러 준다"),
])

patch('stage.js', [
 ("function lights(scene, look) {", "function lights(scene, look, rig) {"),
 ("  const M = look.moon; const mid", "  // 카메라 쪽에서 아주 약하게 받쳐 주는 빛: 의자에 걸린 외투처럼 앞을 보는 면이 새까맣게 뭉치지 않게\n  all.front = new THREE.DirectionalLight(...look.front); all.front.position.copy(rig.back).addScaledVector(rig.right, -0.35).multiplyScalar(200); scene.add(all.front);\n  // 하얀 블라인드와 책상에 되튄 이사실 안쪽 빛 (그림자 없음)\n  all.room = new THREE.PointLight('#e8f0ff', look.room, 92, 1.1); all.room.position.set(258, 45, 79); scene.add(all.room);\n  const M = look.moon; const mid"),
 ("new THREE.SpotLight('#ff9d4a', 430 * look.lamp, 90, 1.05, 0.75, 1.5)", "new THREE.SpotLight('#ffb974', 250 * look.lamp, 100, 1.12, 0.8, 1.35)"),
 ("all.bounce = new THREE.PointLight('#ff9a48', 70 * look.lamp, 46, 1.4); all.bounce.position.set(LAMP[0] - 1, LAMP[1] - 6, LAMP[2] + 5);", "all.bounce = new THREE.PointLight('#ffa45c', 30 * look.lamp, 62, 1); all.bounce.position.set(LAMP[0] - 2, LAMP[1] - 1, LAMP[2] + 9);"),
 ("const L = lights(scene, look);", "const L = lights(scene, look, rig);"),
])
