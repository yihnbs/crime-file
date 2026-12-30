// 걷는 동안의 연속 프레임 비교. node proto_flicker.mjs [모드들] [각도들] [축]
// 모드: ours(정수 픽셀로 밀기) raw(소수점 그대로 밀기) turn(카메라를 진짜로 회전)  — 인물은 숨기고 배경만 본다
import fs from 'node:fs';
import { open, URL0 } from './proto_lib.mjs';
import { launch } from './drive.mjs';
const modes = (process.argv[2] || 'ours,raw,turn').split(','); const degs = (process.argv[3] || '10').split(',').map(Number); const pivot = +(process.argv[4] || 72);
const SRC = '/Users/yubin/whiteout/game/frontend/proto3d/js/stage.js';
async function start(mode) {
  if (mode !== 'raw') return open('ab');
  const { browser, page, errors } = await launch(); const code = fs.readFileSync(SRC, 'utf8'); const fixed = code.replace('floor(uSway.x*(az-uSway.y)*uSway.z+.5)*uSway.w', 'uSway.x*(az-uSway.y)*uSway.z*uSway.w'); if (fixed === code) throw new Error('바꿀 곳을 못 찾음');
  await page.route('**/proto3d/js/stage.js', (r) => r.fulfill({ contentType: 'text/javascript', body: fixed }));
  await page.goto(`${URL0}?v=ab`); await page.waitForFunction(() => window.proto?.ready, null, { timeout: 25000 }); await page.evaluate(() => window.proto.pause(true)); return { browser, page, errors };
}
const run = async ({ mode, deg, pivot }) => {
  const { stage: S, play } = window.proto; const { rig, pipe } = S; const { Rig } = await import('/proto3d/js/rig.js'); const W = 640; const H = 360; const dt = 1 / 60;
  play.sway.max = deg; rig.sway.y = pivot; for (const a of Object.values(S.actors)) { a.mesh.visible = a.blob.visible = false; a.caster.visible = false; }
  play.put(8, 130); play.held.clear(); const pack = (px) => { const o = new Uint32Array(W * H); for (let i = 0; i < o.length; i++) o[i] = (px[i * 4] << 16) | (px[i * 4 + 1] << 8) | px[i * 4 + 2]; return o; };
  const shot = () => { if (mode === 'turn') { const r = new Rig({ ...S.look, yaw: rig.turn, target: [160, 0, 87] }); const keep = rig.sway.x; rig.sway.x = 0; pipe.render(S.scene, r); rig.sway.x = keep; } else S.render(); return pack(pipe.read()); };
  // 왼쪽 끝 → 오른쪽 끝. 실제 걷기 계산을 쓰되 길 찾기는 빼려고 x 만 걷는 속도로 옮긴다
  const f = [shot()]; const T = Math.ceil((304 / 88) / dt); let x = 8;
  for (let i = 0; i < T; i++) { x = Math.min(312, x + 88 * dt); play.sway.step(x, dt); S.walls(); f.push(shot()); if (f.length > 4) f[f.length - 5] = null; if (f.length >= 4) { const [a, b, c, d] = f.slice(-4); let ch = 0; let fl = 0; for (let k = 0; k < a.length; k++) { if (b[k] !== a[k]) { ch++; if (c[k] === a[k] || d[k] === a[k]) fl++; } } (run.s ||= []).push([ch, fl]); } }
  const s = run.s; const mean = (j) => s.reduce((q, v) => q + v[j], 0) / s.length; const max = (j) => Math.max(...s.map((v) => v[j]));
  // 멈춤: 완전히 정지할 때까지 몇 프레임, 그 뒤 60프레임 동안 바뀐 픽셀
  let settle = 0; while (play.sway.step(x, dt)) settle++; S.walls(); const r0 = shot(); let still = 0; for (let i = 0; i < 60; i++) { play.sway.step(x, dt); const r = shot(); for (let k = 0; k < r.length; k++) if (r[k] !== r0[k]) still++; }
  return { 바뀜평균: Math.round(mean(0)), 바뀜최대: max(0), 깜빡임평균: +mean(1).toFixed(1), 깜빡임최대: max(1), '깜빡임/바뀜%': +((100 * mean(1)) / mean(0)).toFixed(2), 멈추는데ms: Math.round((settle * 1000) / 60), 정지후바뀐픽셀: still };
};
const jobs = []; for (const mode of modes) for (const deg of degs) jobs.push({ mode, deg, pivot });
const out = await Promise.all(jobs.map(async (j) => { const { browser, page, errors } = await start(j.mode); try { return [j, await page.evaluate(`(${run.toString().replace(/^async \(/, 'async function run(').replace(') => {', ') {')})(${JSON.stringify(j)})`), errors.length]; } finally { await browser.close(); } }));
for (const [j, r, e] of out) console.log(`${j.mode} ${j.deg}도 축${j.pivot}`, JSON.stringify(r), '오류', e);
