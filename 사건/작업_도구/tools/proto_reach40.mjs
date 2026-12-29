// 진짜 키를 눌러 걸어서 조사 지점까지 갈 수 있나 (walk.js 그대로). node proto_reach.mjs
import { open } from './proto_lib.mjs';
const { browser, page, errors } = await open('ab');
try {
  // 1) 걸어서 갈 수 있는 자리를 전부 훑는다 → 무엇이 어디서 잡히는지, 거기까지 가는 길
  const plan = await page.evaluate(() => {
    const { play, stage } = window.proto; const P = stage.place; const { x: sx, y: sy } = play.walker; const key = (x, y) => y * 1000 + x; const tight = (a, b) => play.hit(a - 1, b) || play.hit(a + 1, b) || play.hit(a, b); const from = new Map([[key(sx, sy), null]]); const q = [[sx, sy]]; const hits = {};
    for (let i = 0; i < q.length; i++) { const [x, y] = q[i]; play.walker.x = x; play.walker.y = y; const n = play.pick(); if (n) (hits[n.label === '대화' ? n.id : n.label] ||= []).push([x, y]); for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = x + dx; const b = y + dy; if (!from.has(key(a, b)) && !tight(a, b)) { from.set(key(a, b), [x, y]); q.push([a, b]); } } }
    play.put(sx, sy);
    const path = (g) => { const p = []; for (let c = g; c; c = from.get(key(...c))) p.unshift(c); const o = [p[0]]; for (let i = 1; i < p.length; i++) { const a = o[o.length - 1]; const b = p[i]; const c = p[i + 1]; if (!c || (c[0] - b[0] !== b[0] - (p[i - 1])[0]) || (c[1] - b[1] !== b[1] - (p[i - 1])[1])) o.push(b); } return o; };
    const all = [...P.spots.map((s) => s.label), ...P.npcs.map((n) => n.id), ...P.exits.map((e) => e.label)];
    return { cells: q.length, list: all.map((n) => { const h = hits[n]; if (!h) return { n, ok: false }; const g = h[Math.min(h.length - 1, 40)]; return { n, ok: true, count: h.length, goal: g, path: path(g) }; }) };
  });
  console.log('걸어서 닿는 칸', plan.cells); console.log(plan.list.map((p) => `${p.n}: ${p.ok ? `자리 ${p.count}곳, 예 (${p.goal})` : '못 감'}`).join('\n'));
  // 2) 진짜 키보드로 실시간 이동 (게임 루프 그대로)
  await page.evaluate(() => window.proto.pause(false)); const want = process.argv[2] ? process.argv[2].split(',') : ['시신', '다이어리', '화이트보드', '벽시계'];
  for (const n of want) {
    const p = plan.list.find((q) => q.n === n); if (!p?.ok) { console.log(n, '길 없음'); continue; }
    await page.evaluate(() => { const P = window.proto.stage.place.spawn._; window.proto.play.put(P.x, P.y); }); const t0 = Date.now(); let held = null; const press = async (k) => { if (k === held) return; if (held) await page.keyboard.up(held); held = k; if (k) await page.keyboard.down(k); }; let bad = '';
    for (const [gx, gy] of p.path.slice(1)) { const t1 = Date.now(); for (;;) { const [x, y] = await page.evaluate(() => [window.proto.play.walker.x, window.proto.play.walker.y]); const dx = gx - x; const dy = gy - y; if (Math.abs(dx) < 2.2 && Math.abs(dy) < 2.2) break; if (Date.now() - t1 > 2500) { bad = ''; break; } await press(Math.abs(dx) >= 2.2 && (Math.abs(dx) > Math.abs(dy) || Math.abs(dy) < 2.2) ? (dx > 0 ? 'ArrowRight' : 'ArrowLeft') : dy > 0 ? 'ArrowDown' : 'ArrowUp'); await page.waitForTimeout(8); } if (bad) break; }
    await press(null); await page.waitForTimeout(700); const r = await page.evaluate(() => { const { play, stage } = window.proto; return { at: [+play.walker.x.toFixed(1), +play.walker.y.toFixed(1)], near: play.near?.label, tag: document.getElementById('near').textContent, turn: +stage.rig.turn.toFixed(1) }; }); console.log(`키보드 → ${n}:`, bad || (r.near === n ? '도착' : `다른 것이 잡힘(${r.near})`), JSON.stringify(r), `${((Date.now() - t0) / 1000).toFixed(1)}초`);
  }
  console.log('오류', errors.length);
} finally { await browser.close(); }
