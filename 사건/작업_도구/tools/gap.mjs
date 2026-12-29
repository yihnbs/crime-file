const F = '/Users/yubin/whiteout/game/frontend/js/'; const { PLACES } = await import(F + 'places.js'); const { blocked, walk, newWalker, REACH } = await import(F + 'walk.js');
const P = PLACES.office; const hit = (x, y) => blocked(P.blocks, x, y) || P.npcs.some((n) => Math.abs(n.x - x) < 12 && Math.abs(n.y - y) < 6); const near = (w, id) => { const s = P.spots.find((q) => q.id === id); return Math.hypot(s.x - w.x, s.y - w.y) < s.r + REACH; };
const o = [];
for (let x = 176; x <= 212; x += 0.37) { if (hit(x, 134)) continue; const w = newWalker(x, 134); for (let i = 0; i < 240; i++) walk(w, 0, -1, 1 / 60, hit); const clock = near(w, 'clock'); const y = w.y; for (let i = 0; i < 40; i++) walk(w, -1, 0, 1 / 60, hit); o.push([x.toFixed(1), y.toFixed(0), clock ? '시계O' : '시계X', near(w, 'whiteboard') ? '보드O' : '보드X'].join(' ')); }
console.log(o.filter((_, i) => i % 3 === 0).join('\n')); console.log('들어감', o.filter((s) => s.includes('시계O')).length, '/', o.length);
