// 빛나는 테두리와 걷기: 조사 지점마다 가까이 서서 찍고, 바뀐 막힌 칸에서 모든 지점에 걸어서 닿는지 본다. node m_ab.mjs <저장폴더> <2d|3d> <a|b|->
import { launch } from './drive.mjs'; import { sleep } from './proto_game.mjs';
const [out, map, art] = process.argv.slice(2); const { browser, page, errors } = await launch(); let bad = 0;
await page.goto(`${process.env.GAME}?map=${map}${art === '-' ? '' : '&art=' + art}`);
await page.evaluate(async () => { const s = await import('/js/stage.js'); if (window.game instanceof HTMLElement) await s.start({ place: 'ward', x: 82, y: 112, row: 'down', flip: false }); });
await page.addStyleTag({ content: 'body *:not(:has(canvas)):not(canvas){visibility:hidden!important} #home,#cases,#cover{display:none!important} #game{filter:none!important;opacity:1!important;visibility:visible!important} #game canvas:not(.off){visibility:visible!important}' });
for (const ch of [1, 2, 3, 4]) {
  const r = await page.evaluate(async (ch) => {
    const { seat } = await import('/js/witness/places.js'); const { PLACES } = await import('/js/places.js'); const s = await import('/js/stage.js'); seat(ch); await s.reopen('ward', { x: 82, y: 112, row: 'down', flip: false });
    const w = s.view().world; const P = PLACES.ward; const R = 5; const B = w.blocks ?? P.blocks; const open = (x, y) => !B.some(([a, b, c, d]) => x + R > a && x - R < c && y + 1 > b && y - 2 < d);
    const seen = new Set(['82,112']); const q = [[82, 112]]; while (q.length) { const [x, y] = q.pop(); for (const [a, b] of [[2, 0], [-2, 0], [0, 2], [0, -2]]) { const k = `${x + a},${y + b}`; if (!seen.has(k) && open(x + a, y + b)) { seen.add(k); q.push([x + a, y + b]); } } }
    const near = (t) => { let best = null; for (const k of seen) { const [x, y] = k.split(',').map(Number); const d = Math.hypot(x - t.x, y - t.y); if (!best || d < best[2]) best = [x, y, d]; } return best; };
    return { cells: seen.size, blocks: B.length, spots: [...P.spots, ...P.exits.map((e) => ({ ...e, id: 'exit' }))].map((t) => [t.id, ...near(t), t.r]) };
  }, ch);
  for (const [id, x, y, d, rr] of r.spots) { const ok = d < rr; if (!ok) { bad++; console.log(ch, id, '안 닿음', x, y, d, rr); }
    if (ch === 2 && id !== 'exit') { await page.evaluate(async ([x, y]) => { const s = await import('/js/stage.js'); await s.reopen('ward', { x, y, row: 'up', flip: false }); }, [x, y]); await sleep(900); const t = await page.evaluate(async () => (await import('/js/stage.js')).view().target?.id ?? null); await page.screenshot({ path: `${out}/${art}_${id}.png` }); console.log(art, id, '→ 잡힌 대상', t); } }
  console.log(art, ch + '장', '걸을 수 있는 칸', r.cells, '막힌 칸', r.blocks);
}
console.log(art, '안 닿는 곳', bad, '에러', errors.length, errors.slice(0, 3)); await browser.close();
