import { launch, toOffice } from './drive.mjs';
const { browser, page } = await launch(); await toOffice(page, 'http://localhost:8855'); await page.waitForTimeout(500);
console.log(await page.evaluate(async () => { const w = (await import('/js/stage.js')).view().world; const sim = Object.assign(Object.create(Object.getPrototypeOf(w)), w, { me: { ...w.me } }); const out = {}; const pts = {};
  for (let x = 100; x < 320; x += 1) for (let y = 40; y < 90; y += 1) { if (w.hit(x, y)) continue; for (const [row, flip] of [['up', false], ['side', true], ['side', false]]) { Object.assign(sim.me, { x, y, row, flip }); sim.hold = null; sim.pick(); const t = sim.target; const k = t ? t.id : '-'; out[k] = (out[k] || 0) + 1; pts[k] ??= [x, y, row, flip]; } }
  let top = {}; for (let x = 130; x < 230; x += 10) { let y = 30; while (w.hit(x, y) && y < 120) y++; top[x] = y; } return JSON.stringify({ out, pts, top, me: [w.me.x, w.me.y], things: w.things().filter((t) => t.y < 80).map((t) => [t.id, t.x, t.y, t.r]) }); }));
await browser.close();
