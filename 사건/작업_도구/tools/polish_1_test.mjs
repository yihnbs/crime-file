// 1 이동: 진짜 키로 걸으면서 출발·멈춤·꺾기 시간, 발소리와 그림이 맞는지, 대표 구두, 2D 카메라가 정수 픽셀인지 본다
import { boot, go, goTo, sleep, peek, put, until } from './polish_lib.mjs';
const map = process.argv[2] || '3d'; const { browser, page, errors, warns } = await boot({ map }); await sleep(900);
await page.evaluate(async () => {
  const { sfx } = await import('/js/audio.js'); const { view } = await import('/js/stage.js'); window.V = view; window.S = [];
  for (const k of ['step', 'heel', 'sole']) { const real = sfx[k]; sfx[k] = function (...a) { const w = view().world; S.push({ t: performance.now(), k, a, me: w.me.col, boss: w.who('boss')?.col }); return real.apply(sfx, a); }; }
  // 매 프레임 기록
  window.T = []; const f = (t) => { const v = view(); if (v?.world) { const m = v.world.me; const c = v.cam; T.push({ t, x: m.x, y: m.y, s: m.speed, col: m.col, b: v.world.who('boss')?.col ?? null, cam: c ? [c.cx * c.z, c.cy * c.z] : null }); } requestAnimationFrame(f); }; requestAnimationFrame(f);
});
const grab = () => page.evaluate(() => { const r = { T, S }; window.T = []; window.S = []; return r; });
const press = (k) => page.evaluate((k) => { window.K = performance.now(); return null; }, k);
await put(page, 60, 130, 'side', false, 300); if (map === '3d' || map === '2d') await page.evaluate(() => { V().world.patrol.wait = 99; });
// 출발 → 최고 속도 → 멈춤
await grab(); await press(); await page.keyboard.down('ArrowRight'); await sleep(900); await page.evaluate(() => { window.K2 = performance.now(); }); await page.keyboard.up('ArrowRight'); await sleep(400);
const { K, K2 } = await page.evaluate(() => ({ K, K2 })); let { T, S } = await grab(); const top = 88;
const first = T.find((p) => p.t > K && p.s > 1); const full = T.find((p) => p.t > K && p.s > top * 0.95); const stop = T.find((p) => p.t > K2 && p.s < 1); const atUp = T.filter((p) => p.t <= K2 + 17).pop(); const end = T[T.length - 1];
console.log(`출발: 첫 움직임 ${(first.t - K).toFixed(0)}ms · 최고 속도 ${(full.t - K).toFixed(0)}ms · 멈춤 ${(stop.t - K2).toFixed(0)}ms, 더 나간 거리 ${(end.x - atUp.x).toFixed(1)}칸`);
// 발소리와 그림
const change = T.filter((p, i) => i && p.col && p.col !== T[i - 1].col).map((p) => p.t); const steps = S.filter((s) => s.k === 'step');
console.log(`발이 닿은 그림 ${change.length}번, 발소리 ${steps.length}번, 어긋남 최대 ${Math.max(...steps.map((s) => Math.min(...change.map((c) => Math.abs(c - s.t))))).toFixed(0)}ms, 발 ${steps.map((s) => s.a[1]).join('')}, 간격 ${steps.slice(1).map((s, i) => Math.round(s.t - steps[i].t)).join(' ')}ms, 바닥 ${steps[0].a[0]}`);
// 톡톡 두드려 걷기: 발이 번갈아 나오나
for (let i = 0; i < 6; i++) { await page.keyboard.down('ArrowLeft'); await sleep(90); await page.keyboard.up('ArrowLeft'); await sleep(190); } ({ T, S } = await grab()); console.log('톡톡 여섯 번: 발', S.filter((s) => s.k === 'step').map((s) => s.a[1]).join(''));
// 벽에 대고 누르기: 발소리가 안 나야 한다
await put(page, 60, 130, 'side', false, 200); await page.keyboard.down('ArrowUp'); await sleep(900); await grab(); await sleep(900); ({ T, S } = await grab()); await page.keyboard.up('ArrowUp'); console.log('벽에 대고 0.9초: 발소리', S.filter((s) => s.k === 'step').length);
// 대표 구두
await put(page, 200, 160, 'side', true, 200); await page.evaluate(() => { const w = V().world; w.patrol.wait = 0; }); await grab(); await sleep(4600); ({ T, S } = await grab());
const heel = S.filter((s) => s.k === 'heel'); const sole = S.filter((s) => s.k === 'sole'); console.log(`대표가 한 번 지나갈 때: 딱 ${heel.length}번, 멀쩡한 발 ${sole.length}번, 딱 간격 ${heel.slice(1).map((s, i) => Math.round(s.t - heel[i].t)).join(' ')}ms, 딱 때 그림 ${[...new Set(heel.map((s) => s.boss))]}`); console.log('  크기', heel.map((s) => s.a[0].toFixed(2)).join(' '), '방향', heel.map((s) => s.a[1].toFixed(2)).join(' '));
for (const [place, dir] of [['lobby', 'ArrowRight'], ['gukbap', 'ArrowUp']]) {
  await go(page, place); await grab(); await page.keyboard.down(dir); await sleep(700); await page.keyboard.up(dir); await sleep(900); ({ T, S } = await grab()); const c = T.map((p) => p.cam);
  const frac = Math.max(...c.flat().map((v) => Math.abs(v - Math.round(v)))); const jump = Math.max(...c.slice(1).map((v, i) => Math.max(Math.abs(v[0] - c[i][0]), Math.abs(v[1] - c[i][1])))); const signs = new Set(c.slice(1).map((v, i) => Math.sign(v[0] - c[i][0])).filter(Boolean));
  console.log(`${place}: 바닥 ${[...new Set(S.map((s) => s.a[0]))]} · 카메라가 밀린 거리 ${(c[c.length - 1][0] - c[0][0]).toFixed(0)},${(c[c.length - 1][1] - c[0][1]).toFixed(0)}px · 정수에서 벗어난 최대 ${frac.toFixed(6)} · 한 프레임 최대 ${jump.toFixed(0)}px · 왔다 갔다 ${signs.size > 1}`);
  await page.screenshot({ path: `/private/tmp/claude-501/s/604077061137/scratchpad/polish_shots/1_${place}_${map}.png` });
}
console.log('에러', errors.length, errors.slice(0, 3), '경고', warns.length, warns.slice(0, 2)); await browser.close();
