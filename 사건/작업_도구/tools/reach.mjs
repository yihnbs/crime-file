// 모든 장소에서: 서는 자리부터 걸어서 닿는 칸을 채우고, 조사 지점·출구·사람마다 "그게 골라지는 칸"이 있는지 본다.
const F = '/Users/yubin/whiteout/game/frontend/js/';
const { PLACES } = await import(F + 'places.js'); const W = await import(F + 'witness/places.js'); const { blocked, REACH } = await import(F + 'walk.js');
const EASY = 0.7; let bad = 0;
function check(id, tag, furnished) {
  const P = PLACES[id]; const blocks = furnished && P.props ? [...P.blocks, ...P.props] : P.blocks;
  const cast = [...P.npcs, ...P.extras].map((n) => ({ ...n, r: n.r ?? 22 }));
  const hit = (x, y) => blocked(blocks, x, y) || cast.some((n) => Math.abs(n.x - x) < 12 && Math.abs(n.y - y) < 6);
  const seen = new Uint8Array(321 * 181); const q = [];
  for (const [from, s] of Object.entries(P.spawn)) { if (hit(s.x, s.y)) { console.log(`  ✗ ${id} ${tag}: 서는 자리 ${from} (${s.x},${s.y}) 가 막혀 있다`); bad++; continue; } const i = Math.round(s.y) * 321 + Math.round(s.x); if (!seen[i]) { seen[i] = 1; q.push(i); } }
  while (q.length) { const i = q.pop(); const x = i % 321; const y = (i / 321) | 0; for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nx = x + dx; const ny = y + dy; if (nx < 0 || nx > 320 || ny < 0 || ny > 180) continue; const j = ny * 321 + nx; if (seen[j] || hit(nx, ny)) continue; seen[j] = 1; q.push(j); } }
  const T = [...cast.map((n) => ({ kind: 'npc', id: n.id, x: n.x, y: n.y, r: n.r, k: EASY })), ...P.spots.map((s) => ({ kind: 'spot', id: s.id, x: s.x, y: s.y, r: s.r + REACH, k: 1 })), ...P.exits.map((e) => ({ kind: 'exit', id: e.to, x: e.x, y: e.y, r: e.r, k: 1 }))];
  const won = new Map(T.map((t) => [t, 0]));
  for (let i = 0; i < seen.length; i++) { if (!seen[i]) continue; const x = i % 321; const y = (i / 321) | 0; let best = null; let bd = Infinity; for (const t of T) { const d = Math.hypot(t.x - x, t.y - y); if (d < t.r && (d / t.r) * t.k < bd) { bd = (d / t.r) * t.k; best = t; } } if (best) won.set(best, won.get(best) + 1); }
  const out = []; for (const [t, n] of won) { if (n < 12) { bad++; out.push(`✗ ${t.kind} ${t.id}: 골라지는 칸 ${n}`); } else if (n < 60) out.push(`△ ${t.id} ${n}`); }
  for (const p of P.props || []) if (furnished) for (const n of cast) if (n.x > p[0] - 2 && n.x < p[2] + 2 && n.y > p[1] && n.y < p[3] + 1) { bad++; out.push(`✗ ${n.id} 가 물건 [${p}] 안에 서 있다`); }
  console.log(`${id} ${tag} ${furnished ? '3D' : '2D'}: 걸을 수 있는 칸 ${seen.reduce((a, b) => a + b, 0)}, 대상 ${T.length}${out.length ? '\n  ' + out.join('\n  ') : ' 전부 닿음'}`);
}
for (const f of [true, false]) { for (const id of ['office', 'lobby', 'gukbap']) check(id, '', f); for (const ch of [1, 2, 3, 4]) { W.seat(ch); for (const id of ['ward', 'hall']) check(id, `${ch}장`, f); } }
console.log(bad ? `문제 ${bad}건` : '문제 없음'); process.exit(bad ? 1 : 0);
