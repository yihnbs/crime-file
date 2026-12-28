// 3D 사무실의 배경 색 묶음(팔레트)을 뽑는 도구. 조명이나 색을 바꾸면 다시 돌려야 한다.
//   node design/3d_시안/도구/proto_palette.mjs            → ab 만 128색으로 다시 뽑는다
//   node design/3d_시안/도구/proto_palette.mjs a,b,c 96   → 고른 시안만, 색 수를 바꿔서
// 필요한 것: 켜져 있는 게임 서버(기본 http://127.0.0.1:8741, 환경변수 GAME_URL 로 바꿈. 저장할 곳은 OUT), 크롬, Node 22 이상. 설치할 패키지는 없다.
// 하는 일: 색 제한을 끄고 장면을 그린다 → 방의 색을 모은다 (인물은 다른 층이라 안 섞인다) → 비슷한 색끼리 묶는다 → game/frontend/js/office3d/palettes.js 에 쓴다.
//          걸으면 시야가 도는 시안은 방 왼쪽 끝부터 오른쪽 끝까지 다섯 자리에서 본 색을 합친다.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';

const names = (process.argv[2] || 'ab').split(','); const K = +(process.argv[3] || 128);
const BASE = process.env.GAME_URL || 'http://127.0.0.1:8741';
const CHROME = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const FILE = process.env.OUT || path.resolve(import.meta.dirname, '../../../game/frontend/js/office3d/palettes.js');

/** 페이지 안에서 도는 부분: 장면 색을 모아 K 묶음으로 나눈다 */
async function extract(K) {
  const { oklab } = await import('/js/office3d/pixel.js'); const { room } = window.proto; room.run(false);
  const { pipe, look } = room.set; const u = pipe.mCompose.uniforms; const shot = () => { room.dirty = true; room.draw(); return pipe.read(); }; u.uPal.value = false; u.uLevels.value = 600; u.uChroma.value = 1200; u.uDither.value = 0;
  const bins = new Map();
  for (const x of look.sway ? [8, 84, 160, 236, 312] : [160]) {
    room.sway.jump(x); const px = shot();   // 방 그림에는 인물이 없다
    for (let i = 0; i < px.length; i += 4) {
      const [r, g, b] = [px[i], px[i + 1], px[i + 2]]; if (r + g + b < 6) continue;
      const k = ((r >> 2) << 12) | ((g >> 2) << 6) | (b >> 2); const e = bins.get(k); if (e) { e[0]++; e[1] += r; e[2] += g; e[3] += b; } else bins.set(k, [1, r, g, b]);
    }
  }
  // 넓은 면이 색을 독차지하지 않게 개수는 0.35 제곱으로 눌러 세고, 색조 차이를 밝기 차이보다 크게 본다 → 초록 화분, 노란 테이프가 남는다
  const pts = [...bins.values()].map(([n, r, g, b]) => { const [x, y, z] = oklab(r / n / 255, g / n / 255, b / n / 255); return { w: n ** 0.35, p: [x, y * 2.2, z * 2.2], c: [r / n, g / n, b / n] }; });
  let seed = 7; const rnd = () => ((seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff); const D = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
  const C = [[0.09, 0, -0.01]]; const near = pts.map((q) => D(q.p, C[0]));
  while (C.length < K) { let s = 0; for (let i = 0; i < pts.length; i++) s += near[i] * pts[i].w; let t = rnd() * s; let j = 0; while (j < pts.length - 1 && (t -= near[j] * pts[j].w) > 0) j++; C.push([...pts[j].p]); for (let i = 0; i < pts.length; i++) near[i] = Math.min(near[i], D(pts[i].p, C[C.length - 1])); }
  let own;
  for (let it = 0; it < 24; it++) {
    own = pts.map((q) => { let b = 0; let bd = 9; for (let k = 0; k < K; k++) { const d = D(q.p, C[k]); if (d < bd) { bd = d; b = k; } } return b; });
    const acc = C.map(() => [0, 0, 0, 0]); pts.forEach((q, i) => { const a = acc[own[i]]; a[0] += q.w; for (let j = 0; j < 3; j++) a[j + 1] += q.w * q.p[j]; }); acc.forEach((a, k) => { if (a[0]) C[k] = [a[1] / a[0], a[2] / a[0], a[3] / a[0]]; });
  }
  const sum = C.map(() => [0, 0, 0, 0]); pts.forEach((q, i) => { const a = sum[own[i]]; a[0] += q.w; for (let j = 0; j < 3; j++) a[j + 1] += q.w * q.c[j]; });
  const L = (c) => oklab(c[0] / 255, c[1] / 255, c[2] / 255)[0]; const list = sum.filter((a) => a[0]).map((a) => a.slice(1).map((v) => Math.round(v / a[0]))).sort((a, b) => L(a) - L(b));
  return { n: bins.size, hex: list.map((c) => `#${c.map((v) => v.toString(16).padStart(2, '0')).join('')}`) };
}

/** 창 없는 크롬을 따로 켠다 (쓰던 크롬과 섞이지 않게 프로필도 새로 만든다) */
async function chrome() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'palette-')); const p = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${dir}`, '--no-first-run', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
  const url = await new Promise((ok, no) => { let s = ''; p.stderr.on('data', (d) => { s += d; const m = s.match(/ws:\/\/\S+/); if (m) ok(m[0]); }); p.on('error', no); p.on('exit', () => no(new Error('크롬이 바로 꺼졌다'))); });
  const ws = new WebSocket(url); await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no; }); let id = 0; const wait = new Map();
  ws.onmessage = (e) => { const m = JSON.parse(e.data); const w = wait.get(m.id); if (w) { wait.delete(m.id); if (m.error) w[1](new Error(m.error.message)); else w[0](m.result); } };
  const send = (method, params = {}, sessionId) => new Promise((ok, no) => { wait.set(++id, [ok, no]); ws.send(JSON.stringify({ id, method, params, sessionId })); });
  const close = async () => {
    const gone = new Promise((r) => p.once('exit', r)); send('Browser.close').catch(() => {});
    if (await Promise.race([gone.then(() => false), new Promise((r) => setTimeout(r, 3000, true))])) { p.kill(); await gone; }
    fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
  };
  return { send, close };
}

const { PALETTES } = await import(`${FILE}?t=${Date.now()}`); const out = { ...PALETTES }; const c = await chrome();
try {
  for (const v of names) {
    const { targetId } = await c.send('Target.createTarget', { url: `${BASE}/proto3d/index.html?v=${v}` }); const { sessionId } = await c.send('Target.attachToTarget', { targetId, flatten: true });
    const run = async (expression) => { const r = await c.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }, sessionId); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
    for (let i = 0; !(await run('!!window.proto?.ready').catch(() => false)); i++) { if (i > 200) throw new Error(`${v}: 장면이 안 열린다. 서버(${BASE})가 켜져 있는지 봐`); await new Promise((r) => setTimeout(r, 100)); }
    const r = await run(`(${extract})(${K})`); out[v] = r.hex; console.log(`${v}: 원래 색 묶음 ${r.n} → ${r.hex.length}색`); await c.send('Target.closeTarget', { targetId });
  }
} finally { await c.close(); }
const fmt = (l) => { const rows = []; for (let i = 0; i < l.length; i += 16) rows.push(`    ${l.slice(i, i + 16).map((h) => `'${h}'`).join(', ')},`); return `[\n${rows.join('\n')}\n  ]`; };
fs.writeFileSync(FILE, `// 시안별 배경 팔레트 (어두운 색 → 밝은 색). 색 제한을 끄고 그린 장면에서 뽑았다.\n// 조명이나 색을 바꾸면 다시 뽑아야 한다: node design/3d_시안/도구/proto_palette.mjs ab\nexport const PALETTES = {\n${Object.entries(out).map(([v, l]) => `  ${v}: ${fmt(l)},`).join('\n')}\n};\n`);
console.log('저장:', FILE);
