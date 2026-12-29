// 페이지 안에서 쓰는 검사 도구 (시야가 도는 것까지 똑같이 따라 한다)
export const TOOLS = `
window.T3 = (() => {
  const { stage: S, play } = window.proto; const { THREE: T, scene, rig, pipe, parts, actors, place: P } = S; const R = pipe.renderer; const W = 640; const H = 360;
  const rt = new T.WebGLRenderTarget(W, H, { type: T.FloatType, minFilter: T.NearestFilter, magFilter: T.NearestFilter });
  const VS = 'attribute float az; uniform vec4 uSway; uniform float uDrop; varying vec2 vU; varying vec3 vP; void main(){ vU = uv; vec3 q = position; q.y = mix(q.y, min(q.y,3.4), uDrop); vec4 w = modelMatrix*vec4(q,1.); vP = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; gl_Position.x += floor(uSway.x*(az-uSway.y)*uSway.z+.5)*uSway.w; }';
  const VA = 'uniform float uShift; varying vec2 vU; varying vec3 vP; void main(){ vU = uv; vec4 w = modelMatrix*vec4(position,1.); vP = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; gl_Position.x += uShift*2./640.; }';
  const sway = { value: rig.sway };
  const flat = (m, val) => { const a = m.name === 'actor'; const map = a ? m.material.map : null; const act = a && Object.values(actors).find((q) => q.mesh === m);
    return new T.ShaderMaterial({ side: T.DoubleSide, vertexShader: a ? VA : VS, fragmentShader: 'varying vec2 vU; varying vec3 vP; uniform sampler2D map; void main(){ ' + (a ? 'if (texture2D(map,vU).a < .5) discard;' : '') + ' gl_FragColor = ' + val + '; }', uniforms: { map: { value: map }, uSway: sway, uDrop: m.material.userData?.drop || { value: 0 }, uShift: act ? act.shift : { value: 0 } } }); };
  const solid = Object.values(parts).filter((m) => !['mask', 'city', 'glass', 'ceiling', 'lid'].includes(m.name));
  const pass = (list) => { const keep = []; scene.traverse((o) => { if (o.isMesh) { keep.push([o, o.visible, o.material]); o.visible = false; } }); for (const [m, mat] of list) { m.visible = true; m.material = mat; }
    const sh = R.shadowMap.enabled; R.shadowMap.enabled = false; const cc = R.getClearColor(new T.Color()); const ca = R.getClearAlpha(); R.setClearColor(0, 0); R.setRenderTarget(rt); R.render(scene, rig.camera); R.shadowMap.enabled = sh; R.setClearColor(cc, ca); for (const [o, v, m] of keep) { o.visible = v; o.material = m; } for (const [, m] of list) m.dispose(); };
  const read = (x = 0, y = 0, w = W, h = H) => { const a = new Float32Array(w * h * 4); R.readRenderTargetPixels(rt, x, y, w, h, a); return a; };
  const count = (a) => { let n = 0; for (let i = 3; i < a.length; i += 4) if (a[i] > 0.5) n++; return n; };
  const lum = (px, i) => 0.2126 * px[i * 4] + 0.7152 * px[i * 4 + 1] + 0.0722 * px[i * 4 + 2];
  const free = (x, y) => x > 5 && x < 315 && !P.blocks.some(([a, b, c, e]) => x + 2 > a && x - 2 < c && y > b && y - 1 < e);
  /** 픽셀마다 [월드 x, y, z, 종류(1 방, 2 창밖, 3 인물)] */
  const world = () => { pass([...solid.map((m) => [m, flat(m, 'vec4(vP,1.)')]), [parts.mask, flat(parts.mask, 'vec4(vP,2.)')], ...Object.values(actors).map((a) => [a.mesh, flat(a.mesh, 'vec4(0.,0.,0.,3.)')])]); return read(); };
  return { S, T, play, rig, pipe, parts, actors, P, R, W, H, flat, solid, pass, read, count, lum, free, world };
})();
`;
/** 걸을 수 있는 바닥과 볼거리가 얼마나 밝은지 */
export const LIGHT = `
window.lightReport = () => {
  const { S, pipe, parts, W, H, lum, free, world, solid, flat, pass, read } = window.T3; S.render(); const px = pipe.read(); const w = world(); const L = new Float32Array(W * H); const g = {}; const fl = {};
  const put = (o, k, v) => (o[k] ||= []).push(v);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = y * W + x; const j = ((H - 1 - y) * W + x) * 4; const l = L[i] = lum(px, i); const [X, Y, Z, a] = [w[j], w[j + 1], w[j + 2], w[j + 3]]; if (a !== 1) continue;
    if (X > 209 && Z < 93.6) put(g, Y < 20 ? '이사실 안(바닥·책상·시신)' : '이사실 벽·블라인드', l); else if (X > 50 && X < 84 && Z > 97 && Z < 127) put(g, '수아 자리', l); else if (X > 84 && X < 182 && Z > 70 && Z < 127 && Y > 0.3) put(g, '나머지 책상', l); else if (Z < 60) put(g, '왼쪽 뒷벽', l); else if (Y > 0.6) put(g, X < 100 ? '왼쪽 가구' : X > 205 ? '오른쪽 가구(캐비닛·상자·서버실)' : '게이트·풍선', l);
    if (Y < 0.6 && free(X, Z)) put(fl, X < 105 ? '왼쪽 바닥' : X < 205 ? (Z > 140 ? '입구 바닥' : '가운데 바닥') : Z < 142 ? '오른쪽 바닥(가구 앞)' : '오른쪽 아래 바닥', l); }
  const st = (v) => { v.sort((a, b) => a - b); return [+(v.reduce((a, b) => a + b, 0) / v.length).toFixed(0), +v[(v.length * 0.1) | 0].toFixed(0), +v[(v.length * 0.95) | 0].toFixed(0)]; };
  const spot = {}; for (const [n, m] of Object.entries(parts)) if (n.startsWith('spot:')) { pass([...solid.filter((o) => o !== m).map((o) => [o, flat(o, 'vec4(0.)')]), [m, flat(m, 'vec4(1.)')]]); const q = read(); const v = []; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (q[((H - 1 - y) * W + x) * 4 + 3] > 0.5) v.push(L[y * W + x]); spot[n.slice(5)] = v.length ? st(v) : null; }
  let best = [0]; let out = [0]; for (let y = 0; y + 24 <= H; y += 8) for (let x = 0; x + 24 <= W; x += 8) { let s = 0; let inn = 0; for (let j = 0; j < 24; j += 2) for (let i = 0; i < 24; i += 2) { const k = (y + j) * W + x + i; s += L[k]; const q = ((H - 1 - y - j) * W + x + i) * 4; if (w[q] > 208 && w[q + 2] < 96) inn++; } s /= 144; if (inn > 72) { if (s > best[0]) best = [+s.toFixed(0), x + 12, y + 12]; } else if (s > out[0]) out = [+s.toFixed(0), x + 12, y + 12]; }
  const fmt = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, st(v).join('/')]));
  return { 구역: fmt(g), 바닥: fmt(fl), 조사: Object.fromEntries(Object.entries(spot).map(([k, v]) => [k, v && v.join('/')])), 밝은칸: { 이사실: best, 밖: out } };
};
`;
