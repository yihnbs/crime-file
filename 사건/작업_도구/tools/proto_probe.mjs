// 구역별 밝기, 가려짐, 걸을 수 있는 자리에서 형사가 보이는지, 프레임 시간, 도트 1:1, 카메라 스냅 검사
import { open } from './proto_lib.mjs';
const vs = (process.argv[2] || 'a,b,c').split(','); const what = new Set((process.argv[3] || 'light,hide,walk,ms,texel,snap,colors').split(','));
const run = async (what) => {
  const { stage: S } = window.proto; const { THREE: T, scene, rig, pipe, parts, actors, place: P } = S; const R = pipe.renderer; const W = 640; const H = 360; const out = {}; const has = (k) => what.includes(k);
  const rt = new T.WebGLRenderTarget(W, H, { type: T.FloatType, minFilter: T.NearestFilter, magFilter: T.NearestFilter });
  const VS = 'varying vec2 vU; varying vec3 vP; void main(){ vU = uv; vec4 w = modelMatrix*vec4(position,1.); vP = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }';
  const flat = (val, map) => new T.ShaderMaterial({ side: T.DoubleSide, vertexShader: VS, fragmentShader: `varying vec2 vU; varying vec3 vP; uniform sampler2D map; void main(){ ${map ? 'if (texture2D(map,vU).a < .5) discard;' : ''} gl_FragColor = ${val}; }`, uniforms: { map: { value: map || null } } });
  const A = Object.values(actors); const drawn = Object.values(parts).filter((m) => !['mask', 'city', 'glass', 'ceiling'].includes(m.name));
  const pass = (list) => {   // list: [[mesh, material]] 만 보이게 그린다
    const keep = []; scene.traverse((o) => { if (o.isMesh) { keep.push([o, o.visible, o.material]); o.visible = false; } });
    for (const [m, mat] of list) { m.visible = true; m.material = mat; }
    const sh = R.shadowMap.enabled; R.shadowMap.enabled = false; const cc = R.getClearColor(new T.Color()); const ca = R.getClearAlpha(); R.setClearColor(0, 0); R.setRenderTarget(rt); R.render(scene, rig.camera); R.shadowMap.enabled = sh; R.setClearColor(cc, ca);
    for (const [o, v, m] of keep) { o.visible = v; o.material = m; }
  };
  const read = (x = 0, y = 0, w = W, h = H) => { const a = new Float32Array(w * h * 4); R.readRenderTargetPixels(rt, x, y, w, h, a); return a; };
  const count = (a) => { let n = 0; for (let i = 3; i < a.length; i += 4) if (a[i] > 0.5) n++; return n; };
  const WHITE = 'vec4(1.)'; const NONE = 'vec4(0.)';

  if (has('light')) {
    S.render(); const px = pipe.read(); const pos = flat('vec4(vP, 1.)');
    pass([...drawn.map((m) => [m, pos]), [parts.mask, new T.ShaderMaterial({ vertexShader: VS, fragmentShader: 'varying vec3 vP; void main(){ gl_FragColor = vec4(vP, 2.); }' })], ...A.map((a) => [a.mesh, flat('vec4(0.,0.,0.,3.)', a.mesh.material.map)])]);
    const w = read(); const reg = (x, y, z, a) => {
      if (a > 2.5) return '인물'; if (a > 1.5) return '창밖'; if (a < 0.5) return null;
      if (x > 209 && z < 93.6) return y < 20 ? '이사실 바닥·책상·시신' : '이사실 벽·블라인드·틀';
      if (x > 50 && x < 84 && z > 97 && z < 127) return '수아 자리'; if (x > 50 && x < 182 && z > 70 && z < 127 && y > 0.3) return '나머지 책상';
      if (z < 60) return '왼쪽 뒷벽'; if (x < 100 && z > 134) return '휴게 공간'; if (x > 125 && x < 190 && z > 143) return '입구'; if (x > 209) return '오른쪽 바닥·가구'; return '가운데 바닥'; };
    const g = {}; const lum = new Float32Array(W * H); const name = new Array(W * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = y * W + x; const j = ((H - 1 - y) * W + x) * 4; const l = 0.2126 * px[i * 4] + 0.7152 * px[i * 4 + 1] + 0.0722 * px[i * 4 + 2]; lum[i] = l; const n = name[i] = reg(w[j], w[j + 1], w[j + 2], w[j + 3]); if (n) (g[n] ||= []).push(l); }
    out.light = Object.fromEntries(Object.entries(g).map(([n, v]) => { v.sort((a, b) => a - b); return [n, { mean: +(v.reduce((a, b) => a + b, 0) / v.length).toFixed(1), p95: +v[(v.length * 0.95) | 0].toFixed(0), max: +v[v.length - 1].toFixed(0), px: v.length }]; }).sort((a, b) => b[1].mean - a[1].mean));
    const B = 24; const blocks = []; for (let y = 0; y + B <= H; y += 12) for (let x = 0; x + B <= W; x += 12) { let s = 0; const c = {}; for (let j = 0; j < B; j++) for (let i = 0; i < B; i++) { const k = (y + j) * W + x + i; s += lum[k]; c[name[k]] = (c[name[k]] || 0) + 1; } blocks.push([+(s / B / B).toFixed(1), x + 12, y + 12, Object.entries(c).sort((a, b) => b[1] - a[1])[0][0]]); }
    blocks.sort((a, b) => b[0] - a[0]); out.top = blocks.slice(0, 6); const other = blocks.find((b) => !b[3].startsWith('이사실')); out.topOutside = other;
  }

  const wall = drawn.map((m) => [m, flat(NONE)]); const npcs = Object.entries(actors).filter(([k]) => k !== 'det').map(([, a]) => a); const npcBlock = npcs.map((a) => [a.mesh, flat(NONE, a.mesh.material.map)]);
  if (has('hide')) {
    out.hide = {}; const names = Object.keys(parts).filter((k) => k.startsWith('spot:'));
    for (const n of names) { const m = parts[n]; pass([[m, flat(WHITE)]]); const all = count(read()); pass([...wall.filter(([o]) => o !== m), ...npcBlock, [m, flat(WHITE)]]); out.hide[n.slice(5)] = [Math.round((100 * count(read())) / all), all]; }
    const e = new T.Mesh(new T.PlaneGeometry(24, 19).rotateX(-Math.PI / 2), flat(WHITE)); e.position.set(157, 0.6, 169.5); scene.add(e); pass([[e, e.material]]); const all = count(read()); pass([...wall, ...npcBlock, [e, e.material]]); out.hide['출구'] = [Math.round((100 * count(read())) / all), all]; scene.remove(e);
    for (const [id, a] of Object.entries(actors)) { const w = flat(WHITE, a.mesh.material.map); pass([[a.mesh, w]]); const n0 = count(read()); pass([...wall, ...npcBlock.filter(([o]) => o !== a.mesh), [a.mesh, w]]); out.hide[id === 'det' ? '형사(시작 자리)' : id] = [Math.round((100 * count(read())) / n0), n0]; }
  }
  if (has('walk')) {
    const d = actors.det; const keep = { ...d.pos }; const free = (x, y) => !P.blocks.some(([a, b, c, e]) => x > a && x < c && y > b && y < e); const w = flat(WHITE, d.mesh.material.map); const bad = []; let n = 0; let n0 = 0;
    d.place(110, 150); pass([[d.mesh, w]]); n0 = count(read());
    for (let z = 60; z < 178; z += 6) for (let x = 6; x < 316; x += 6) { if (!free(x, z)) continue; n++; d.place(x, z); pass([...wall, [d.mesh, w]]); const [a, b] = rig.project(x, 0, z); const y0 = Math.max(0, Math.floor(H - b) - 2); const x0 = Math.max(0, Math.min(W - 40, Math.floor(a) - 20)); const v = Math.round((100 * count(read(x0, y0, 40, Math.min(58, H - y0)))) / n0); if (v < 50) bad.push([x, z, v]); }
    d.place(keep.x, keep.z); out.walk = { cells: n, hidden: bad.length, list: bad.slice(0, 40) };
  }
  if (has('ms')) {
    const gl = R.getContext(); const p1 = new Uint8Array(4); const t = []; const cpu = []; const e = gl.getExtension('WEBGL_debug_renderer_info');
    for (let i = 0; i < 100; i++) { const a = performance.now(); S.render(); const b = performance.now(); R.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p1); const c = performance.now(); if (i >= 20) { t.push(c - a); cpu.push(b - a); } }
    t.sort((a, b) => a - b); cpu.sort((a, b) => a - b); out.ms = { median: +t[40].toFixed(2), p95: +t[76].toFixed(2), max: +t[79].toFixed(2), cpu: +cpu[40].toFixed(2), gpu: e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : '?', canvas: [R.domElement.width, R.domElement.height] };
  }
  const img = (id) => { const i = actors[id].mesh.material.map.image; const c = Object.assign(document.createElement('canvas'), { width: i.width, height: i.height }); const g = c.getContext('2d'); g.drawImage(i, 0, 0); return g.getImageData(0, 0, i.width, i.height); };
  if (has('texel')) {
    const u = pipe.mCompose.uniforms; u.uView.value = 4; const vis = {}; const all = Object.values(parts); all.forEach((m) => { vis[m.name] = m.visible; m.visible = false; }); S.render(); const px = pipe.read(); u.uView.value = 0; all.forEach((m) => { m.visible = vis[m.name]; }); out.texel = {};
    for (const [id, a] of Object.entries(actors)) { const im = img(id); const uv = a.geo.attributes.uv.array; const flip = uv[0] > uv[2]; const col = Math.round(Math.min(uv[0], uv[2]) * 3); const row = Math.round((1 - uv[1]) * 3); const [fx, fy] = rig.project(a.mesh.position.x, a.mesh.position.y, a.mesh.position.z); const x0 = Math.round(fx) - 18; const y0 = Math.round(fy) - 51; let ok = 0; for (let y = 0; y < 51; y++) for (let x = 0; x < 36; x++) { const s = im.data[((row * 51 + y) * im.width + col * 36 + (flip ? 35 - x : x)) * 4 + 3] > 127; const q = px[((y0 + y) * W + x0 + x) * 4] > 127; if (s === q) ok++; } out.texel[id] = `${ok}/${36 * 51}`; }
  }
  if (has('snap')) {   // 카메라를 정확히 몇 픽셀 옮기면 그림도 그대로 옮겨져야 한다 (비네트는 화면에 붙은 것이라 끈다)
    const u = pipe.mCompose.uniforms; const v = u.uVig.value; u.uVig.value = 0; const t0 = rig.target.clone(); S.render(); const a = pipe.read(); out.snap = [];
    for (const [dx, dy] of [[1, 0], [0, 1], [7, 4]]) { const t = t0.clone().addScaledVector(rig.right, dx / rig.ppu).addScaledVector(rig.up, dy / rig.ppu); rig.lookAt(t.x, t.y, t.z); S.render(); const b = pipe.read(); let same = 0; let near = 0; let n = 0; for (let y = 12; y < H - 12; y++) for (let x = 12; x < W - 12; x++) { const i = (y * W + x) * 4; const j = ((y + dy) * W + x - dx) * 4; const d = Math.max(Math.abs(a[i] - b[j]), Math.abs(a[i + 1] - b[j + 1]), Math.abs(a[i + 2] - b[j + 2])); n++; if (d === 0) same++; if (d <= 12) near++; } out.snap.push([dx, dy, `${((100 * same) / n).toFixed(2)}% 같음`, `${((100 * near) / n).toFixed(2)}% 거의 같음`]); }
    rig.lookAt(t0.x, t0.y, t0.z); u.uVig.value = v;
  }
  if (has('colors')) { S.render(); const px = pipe.read(); const u = pipe.mCompose.uniforms; u.uView.value = 4; S.render(); const who = pipe.read(); u.uView.value = 0; const bg = new Set(); const fg = new Set(); for (let i = 0; i < px.length; i += 4) (who[i] > 127 ? fg : bg).add((px[i] << 16) | (px[i + 1] << 8) | px[i + 2]); out.colors = { 배경: bg.size, 인물: fg.size }; }
  if (has('axis')) { const o = rig.project(160, 0, 110); const deg = (x, z) => { const p = rig.project(160 + x, 0, 110 + z); return Math.round((Math.atan2(o[1] - p[1], p[0] - o[0]) * 180) / Math.PI); }; out.axis = { '오른쪽(+x)이 화면에서': deg(40, 0), '위쪽(-z)이 화면에서': deg(0, -40) }; }
  return out;
};
const res = await Promise.all(vs.map(async (v) => { const { browser, page, errors, warns } = await open(v); try { return [v, await page.evaluate(run, [...what]), errors, warns]; } finally { await browser.close(); } }));
for (const [v, r, errors, warns] of res) {
  console.log(`\n===== ${v.toUpperCase()}  오류 ${errors.length} 경고 ${warns.length}`, errors.slice(0, 3), warns.slice(0, 3));
  if (r.light) { console.log('밝기(평균/상위5%/최대):', Object.entries(r.light).map(([n, q]) => `${n} ${q.mean}/${q.p95}/${q.max}`).join(' | ')); console.log('밝은 칸(24px):', JSON.stringify(r.top), '이사실 밖 최고:', JSON.stringify(r.topOutside)); }
  if (r.hide) console.log('보이는 비율%:', Object.entries(r.hide).map(([n, [p, c]]) => `${n} ${p}(${c}px)`).join(' | '));
  if (r.walk) console.log('형사가 반 넘게 가려지는 자리:', r.walk.hidden, '/', r.walk.cells, JSON.stringify(r.walk.list));
  for (const k of ['ms', 'texel', 'snap', 'colors', 'axis']) if (r[k] !== undefined) console.log(k, JSON.stringify(r[k]));
}
