import { launch, toOffice } from './drive.mjs'; import { sleep } from './proto_game.mjs';
const { browser, page } = await launch(); await toOffice(page, process.env.GAME); await sleep(500);
console.log(await page.evaluate(async () => { const w = (await import('/js/stage.js')).view().world; const from = new Set(); const q = [[Math.round(w.me.x), Math.round(w.me.y)]]; const key = (x, y) => y * 1000 + x; from.add(key(...q[0]));
  for (let i = 0; i < q.length; i++) { const [x, y] = q[i]; for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = x + dx, b = y + dy; if (!from.has(key(a, b)) && !w.hit(a, b)) { from.add(key(a, b)); q.push([a, b]); } } }
  const sim = Object.assign(Object.create(Object.getPrototypeOf(w)), w, { me: { ...w.me } }); const out = {};
  const P = w.place; for (const s of P.spots) { let best = [1e9]; let n = 0; const rival = {}; for (const [x, y] of q) { const d = Math.hypot(s.x - x, s.y - y); if (d < best[0]) best = [d, x, y]; for (const [row, flip] of [['up', false], ['side', true], ['side', false], ['down', false]]) { Object.assign(sim.me, { x, y, row, flip }); sim.hold = null; sim.pick(); if (sim.target?.id === s.id) n++; else if (d < s.r) rival[sim.target?.id] = (rival[sim.target?.id] || 0) + 1; } } out[s.id] = { r: s.r, near: best.map(Math.round), n, rival }; }
  return Object.entries(out).map(([k, v]) => k + ' ' + JSON.stringify(v)).join('\n') + ' cells ' + q.length; }));
await browser.close();
