// 본 게임을 진짜 키 입력으로 모는 도우미 (3D 담당 전용)
import { launch, toOffice, fps } from './drive.mjs';
export { fps };
export const GAME = process.env.GAME || 'http://127.0.0.1:8742/';
export const OUT = '/private/tmp/claude-501/s/604077061137/scratchpad/proto_work/g';
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export async function begin({ map = '', width = 1280, height = 720, full = false, dpr = 1 } = {}) {
  const { browser, page, errors } = await launch({ width, height });
  const warns = []; page.on('console', (m) => { if (m.type() === 'warning') warns.push(m.text().slice(0, 300)); });
  if (dpr !== 1) { const c = await page.context().newCDPSession(page); await c.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: dpr, mobile: false }); }
  await toOffice(page, GAME + (map ? `?map=${map}` : ''), { full });
  return { browser, page, errors, warns };
}

/** 지금 상태. 예전 코드(player 스프라이트)와 새 코드(world) 둘 다 읽는다 */
export const peek = (page) => page.evaluate(async () => {
  const g = window.game; const m = await import('/js/stage.js'); const v = m.view?.() || g.scene.getScene('office'); const w = v?.world;
  const p = w ? w.me : v?.player; const t = v?.target; const boss = w ? w.who?.('boss') : v?.npcs?.boss;
  return { x: p?.x, y: p?.y, target: t ? `${t.kind}:${t.id}` : null, place: w ? w.id : v?.placeId, boss: boss ? [Math.round(boss.x), Math.round(boss.baseY ?? boss.y)] : null };
});

/** 한 점까지 방향키로 걷는다 (직선). 막히면 멈춘다 */
export async function walkTo(page, x, y, { tol = 2, max = 9000, keys = ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'] } = {}) {
  const down = new Set(); const set = async (k, on) => { if (on && !down.has(k)) { down.add(k); await page.keyboard.down(k); } if (!on && down.has(k)) { down.delete(k); await page.keyboard.up(k); } };
  const t0 = Date.now(); let p; let last = null; let stuck = 0;
  while (Date.now() - t0 < max) {
    p = await peek(page); const dx = x - p.x; const dy = y - p.y;
    if (Math.abs(dx) <= tol && Math.abs(dy) <= tol) break;
    await set(keys[1], dx > tol); await set(keys[0], dx < -tol); await set(keys[3], dy > tol); await set(keys[2], dy < -tol);
    stuck = last && Math.hypot(last.x - p.x, last.y - p.y) < 0.05 ? stuck + 1 : 0; if (stuck > 25) break;
    last = p; await sleep(14);
  }
  for (const k of [...down]) await set(k, false);
  await sleep(170); return peek(page);
}
export async function path(page, pts, o) { let p; for (const [x, y] of pts) p = await walkTo(page, x, y, o); return p; }

export const dialogOpen = (page) => page.evaluate(() => !document.getElementById('dialog').classList.contains('hidden'));
export const closed = (page, ms = 9000) => page.waitForFunction(() => document.getElementById('dialog').classList.contains('hidden'), null, { timeout: ms });
/** 대화 메뉴(물어보기·증거…)가 떠서 누를 수 있을 때까지 */
export const menu = (page, ms = 12000) => page.waitForFunction(() => { const d = document.getElementById('dialog'); const t = d.querySelector('.talk'); return !d.classList.contains('hidden') && !t.classList.contains('hidden') && !d.classList.contains('thinking') && [...t.querySelectorAll('.row button')].some((b) => !b.disabled); }, null, { timeout: ms });
export const shot = (page, name) => page.screenshot({ path: `${OUT}/${name}.png` });
/** 대사가 끝날 때까지 Space */
export async function flush(page, max = 20000) { const t0 = Date.now(); while (Date.now() - t0 < max) { if (!(await dialogOpen(page))) return true; await page.keyboard.press('Space'); await sleep(70); } return false; }
/** 지금 가리키는 대상이 want 가 될 때까지 기다린다 */
export async function aim(page, want, ms = 4000) { const t0 = Date.now(); let p; do { p = await peek(page); if (p.target === want) return p; await sleep(60); } while (Date.now() - t0 < ms); return p; }

// ------------------------------------------------------------------ 길 찾아 걷기 (길은 게임의 world.hit 로 찾고, 실제 이동은 진짜 키로만 한다)
const plan = (page, want) => page.evaluate(async (want) => {
  const w = (await import('/js/stage.js')).view()?.world; if (!w) return null;
  const sim = Object.assign(Object.create(Object.getPrototypeOf(w)), w, { me: { ...w.me } }); const FACE = [['up', false, 2], ['side', true, 0], ['side', false, 1], ['down', false, 3]]; sim.hold = null; const face = (x, y) => { for (const [row, flip, k] of FACE) { Object.assign(sim.me, { x, y, row, flip }); sim.hold = null; sim.pick(); if (sim.target && `${sim.target.kind}:${sim.target.id}` === want) return k; } return -1; }; const at = (x, y) => face(x, y) >= 0;
  const sx = Math.round(w.me.x); const sy = Math.round(w.me.y); const key = (x, y) => y * 1000 + x;
  // 넓은 길로 먼저 찾고, 없으면 좁은 틈까지 찾는다
  const search = (tight) => { const from = new Map([[key(sx, sy), null]]); const q = [[sx, sy]]; const ok = []; const good = new Set(); for (let i = 0; i < q.length && ok.length < 500; i++) { const [x, y] = q[i]; if (at(x, y)) { ok.push([x, y]); good.add(key(x, y)); } for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = x + dx; const b = y + dy; if (!from.has(key(a, b)) && !tight(a, b)) { from.set(key(a, b), [x, y]); q.push([a, b]); } } }
    let goal = null; let top = -1; for (const [x, y] of ok) { let n = 0; for (let i = -3; i <= 3; i++) for (let j = -3; j <= 3; j++) if (good.has(key(x + i, y + j))) n++; if (n > top) { top = n; goal = [x, y]; } } return { from, goal, top, cells: q.length }; };
  let r = search((a, b) => w.hit(a - 1, b) || w.hit(a + 1, b) || w.hit(a, b) || w.hit(a, b + 1) || w.hit(a, b - 1)); if (r.top < 12) r = search((a, b) => w.hit(a, b) || w.hit(a - 0.7, b) || w.hit(a + 0.7, b)); const { from, goal } = r;
  if (!goal) return { fail: '길 없음', cells: r.cells };
  const p = []; for (let c = goal; c; c = from.get(key(...c))) p.unshift(c); const o = []; for (let i = 1; i < p.length; i++) { const a = p[i - 1]; const b = p[i]; const c = p[i + 1]; if (!c || c[0] - b[0] !== b[0] - a[0] || c[1] - b[1] !== b[1] - a[1]) o.push(b); } return { path: o, goal, face: face(...goal) };
}, want);

/** want('spot:body' 같은 것)를 가리킬 때까지 걸어간다. 돌아다니는 대표에게 막히면 길을 다시 찾는다 */
export async function goTo(page, want, { tries = 6, wasd = false, tol = 1.6 } = {}) {
  const K = wasd ? ['KeyA', 'KeyD', 'KeyW', 'KeyS'] : ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown']; let held = null; const press = async (k) => { if (k === held) return; if (held) await page.keyboard.up(held); held = k; if (k) await page.keyboard.down(k); };
  let p; let last = null;
  for (let t = 0; t < tries; t++) {
    const r = await plan(page, want); if (!r?.path) { last = r; await sleep(700); continue; } last = r;
    let stop = false;
    for (const [gx, gy] of r.path) { let t1 = Date.now(); for (;;) { p = await peek(page); if (p.x === undefined) { stop = true; break; } const dx = gx - p.x; const dy = gy - p.y; const near = tol; if (Math.abs(dx) < near && Math.abs(dy) < near) break; if (Date.now() - t1 > 2600 + Math.hypot(dx, dy) * 14) { stop = true; break; } await press(Math.abs(dx) >= near && (Math.abs(dx) > Math.abs(dy) || Math.abs(dy) < near) ? (dx > 0 ? K[1] : K[0]) : dy > 0 ? K[3] : K[2]); await sleep(6); } if (stop) break; }
    await press(null); await sleep(150); p = await peek(page); if (p.target !== want && !stop) { await page.keyboard.down(K[r.face]); await sleep(40); await page.keyboard.up(K[r.face]); await sleep(120); p = await peek(page); } if (p.target === want) return { ok: true, ...p };
  }
  return { ok: false, last, ...p };
}

/** 지금 서버가 아는 상태 (게임이 들고 있는 store) */
export const state = (page) => page.evaluate(async () => { const { store } = await import('/js/api.js'); const s = store.state; return { ap: s.ap, search: s.searches_left, phase: s.phase, clues: s.clues.map((c) => c.id), said: s.testimonies.length, busy: store.busy }; });
/** 보이는 쪽만 그리고 있나 */
export const engines = (page, ms = 500) => page.evaluate(async (ms) => {
  const v = (await import('/js/stage.js')).view(); if (v?.set) window.__room = v; const g = window.game; const R = window.__room; const n = () => [g.loop.frame, R ? R.set.pipe.renderer.info.render.frame : 0]; const a = n(); await new Promise((r) => { setTimeout(r, ms); }); const b = n();
  return { 화면: v ? (v.set ? '3D' : `phaser:${v.scene.key}`) : null, phaser그림: b[0] - a[0], three그림: b[1] - a[1], phaser캔버스: getComputedStyle(g.canvas).visibility, three캔버스: R ? getComputedStyle(R.canvas).visibility : '-' };
}, ms);

/** 눈으로 볼 때만: 형사를 바로 옮겨 세우고 시야가 멎을 때까지 기다린다 */
export async function put(page, x, y, row = 'up', flip = false, ms = 900) { await page.evaluate(async ([x, y, row, flip]) => { const w = (await import('/js/stage.js')).view().world; Object.assign(w.me, { x, y, vx: 0, vy: 0, row, flip }); }, [x, y, row, flip]); await sleep(ms); }
