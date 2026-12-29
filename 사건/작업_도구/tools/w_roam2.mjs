// 사람들이 서성이는 동안: 벽 속에 안 들어가고, 서로 안 겹치고, 조사할 곳·문·사람에게 늘 갈 수 있는가. 게임 시간을 빨리 감아서 잰다
import { launch } from './drive.mjs';
const { browser, page, errors } = await launch(); await page.goto(process.env.GAME); await page.waitForTimeout(1500);
const out = await page.evaluate(async () => {
  const { World } = await import('/js/world.js'); await import('/js/witness/places.js'); const { seat } = await import('/js/witness/places.js'); const { PLACES } = await import('/js/places.js'); const { blocked } = await import('/js/walk.js'); const { store } = await import('/js/api.js'); store.busy = false; const res = [];
  const reach = (w) => { const W = 321; const seen = new Uint8Array(W * 181); const q = [Math.round(w.me.y) * W + Math.round(w.me.x)]; seen[q[0]] = 1; for (let i = 0; i < q.length; i++) { const x = q[i] % W; const y = (q[i] / W) | 0; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const u = x + a; const v = y + b; if (u < 0 || v < 0 || u > 320 || v > 180) continue; const k = v * W + u; if (!seen[k] && !w.hit(u, v)) { seen[k] = 1; q.push(k); } } } return w.things().filter((t) => !q.some((k) => Math.hypot((k % W) - t.x, ((k / W) | 0) - t.y) < t.r)).map((t) => `${t.kind}:${t.id}`); };
  const cases = [['office'], ['lobby'], ['gukbap'], ...[1, 2, 3, 4].flatMap((n) => [['ward', n], ['hall', n]])];
  for (const [id, ch] of cases) for (const three of [true, false]) {
    if (ch) seat(ch); const w = new World(id); w.furnish(three); const never = new Set(reach(w)); const bad = new Set(); const go = {}; let steps = 0; let close = 0; let worst = 0;
    for (let i = 0; i < 30 * 240; i++) { 
      // 6초마다 한 사람 바로 곁(말 거는 거리의 가장자리)에 가서 서 본다. 그 사람이 나에게 파고들어 갇히면 안 된다
      if (i % 180 === 0 && w.roam.folk.length) { const n = w.roam.folk[(i / 180) % w.roam.folk.length].n; const at = [[12.5, 0], [-12.5, 0], [0, 6.5], [0, -6.5], [12.2, 5]].map(([a, b]) => [n.x + a, n.y + b]).find(([x, y]) => !w.hit(x, y)); if (at) { [w.me.x, w.me.y] = at; close++; } }
      const t0 = performance.now(); w.step(1 / 30); if (w.hit(w.me.x, w.me.y)) bad.add(`내가 갇힘 ${w.me.x.toFixed(1)},${w.me.y.toFixed(1)}`); worst = Math.max(worst, performance.now() - t0);
      for (const f of w.roam.folk) { const n = f.n; (go[n.id] ??= { move: 0, x: [n.x, n.x], y: [n.y, n.y] }); const g = go[n.id]; if (n.walking) g.move++; g.x = [Math.min(g.x[0], n.x), Math.max(g.x[1], n.x)]; g.y = [Math.min(g.y[0], n.y), Math.max(g.y[1], n.y)]; if (!f.range?.rail && f.range && blocked(w.blocks, n.x, n.y)) bad.add(`벽 속 ${n.id} ${n.x | 0},${n.y | 0}`); for (const o of w.people) if (o !== n && Math.abs(o.x - n.x) < 11 && Math.abs(o.y - n.y) < 5) bad.add(`겹침 ${n.id}-${o.id}`); }
      if (i % 90 === 0) { steps++; for (const t of reach(w)) if (!never.has(t)) bad.add(`못 감 ${t} (${w.cast.map((n) => `${n.id} ${n.x | 0},${n.y | 0}`).join(' / ')})`); } }
    res.push({ 방: id + (ch ?? ''), 맵: three ? '3D' : '2D', 원래못감: [...never], 문제: [...bad].slice(0, 6), 가장느린프레임ms: +worst.toFixed(1), 움직임: Object.entries(go).map(([k, g]) => `${k} ${Math.round(g.move / 72)}% ${Math.round(g.x[1] - g.x[0])}×${Math.round(g.y[1] - g.y[0])}`).join(', ') });
  } return res;
});
let bad = 0; for (const r of out) { bad += r.문제.length; console.log(JSON.stringify(r)); } console.log(`끝 · 문제 ${bad} · 에러 ${errors.length} ${JSON.stringify(errors.slice(0, 3))}`); await browser.close();
