// walk.js 검사: (1) 무작위 걷기에서 벽을 뚫거나 지도 밖으로 나가나 (2) 조사 지점마다 닿나. 인자: walk.js 가 있는 폴더
import { pathToFileURL } from 'node:url';
const dir = process.argv[2] || '/Users/yubin/whiteout/game/frontend/js';
const { PLACES } = await import(pathToFileURL('/Users/yubin/whiteout/game/frontend/js/places.js'));
const W = await import(pathToFileURL(`${dir}/walk.js`)); const { newWalker, walk, blocked, REACH } = W;
let seed = 11; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const people = (P) => [...P.npcs, ...P.extras];
const solid = (P) => (x, y) => blocked(P.blocks, x, y) || people(P).some((n) => Math.abs(n.x - x) < 12 && Math.abs(n.y - y) < 6);
/** 발이 진짜로 벽 안에 있거나 지도 밖인가 (엄격한 판정: 가운데 점) */
const inside = (P, x, y) => x < 0 || x > 320 || y < 0 || y > 180 || P.blocks.some(([a, b, c, d]) => x > a + 0.01 && x < c - 0.01 && y > b + 0.01 && y < d - 0.01);
for (const [id, P] of Object.entries(PLACES)) {
  const hit = solid(P); let out = 0; let bad = 0; let first = null; let jump = 0; let steps = 0;
  for (const dt of [1 / 240, 1 / 144, 1 / 60, 1 / 30, 0.05, 0.1, 0.25]) {
    for (let run = 0; run < 60; run++) {
      const s = P.spawn._; const w = newWalker(s.x, s.y); let dx = 0; let dy = 0;
      const N = Math.min(3000, Math.ceil(40 / dt));
      for (let i = 0; i < N; i++) {
        if (rnd() < 0.06 / Math.max(1, 1 / (dt * 60))) { dx = Math.floor(rnd() * 3) - 1; dy = Math.floor(rnd() * 3) - 1; }
        const ox = w.x; const oy = w.y; walk(w, dx, dy, dt, hit); steps++;
        if (Math.hypot(w.x - ox, w.y - oy) > 88 * dt * 1.3 + 0.6) jump++;
        if (w.x < 0 || w.x > 320 || w.y < 0 || w.y > 180) { out++; first ||= [dt.toFixed(4), w.x.toFixed(1), w.y.toFixed(1)]; break; }
        if (inside(P, w.x, w.y)) { bad++; first ||= [dt.toFixed(4), w.x.toFixed(1), w.y.toFixed(1)]; break; }
      }
    }
  }
  console.log(`${id}: 걸음 ${steps} · 지도 밖 ${out}번 · 벽 속 ${bad}번 · 순간이동 ${jump}`, first ? `첫 사례 dt=${first[0]} (${first[1]}, ${first[2]})` : '');
}
/** 0.5칸 격자로 번져 가며 설 수 있는 자리를 다 찾고, 조사 지점까지 가장 가까운 거리를 잰다 */
function reach(P, hit) {
  const S = 2; const w = 320 * S + 1; const h = 200 * S; const seen = new Uint8Array(w * h); const s = P.spawn._; const q = [[Math.round(s.x * S), Math.round(s.y * S)]]; seen[q[0][1] * w + q[0][0]] = 1; const list = [];
  while (q.length) { const [a, b] = q.pop(); list.push([a / S, b / S]); for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const c = a + i; const d = b + j; if (c < 0 || c >= w || d < 0 || d >= h || seen[d * w + c]) continue; seen[d * w + c] = 1; if (!hit(c / S, d / S)) q.push([c, d]); } }
  return list;
}
const oldHit = (P) => (x, y) => { for (const [x0, y0, x1, y1] of P.blocks) if (x + 3 > x0 && x - 3 < x1 && y > y0 && y - 2 < y1) return true; return people(P).some((n) => Math.abs(n.x - x) < 12 && Math.abs(n.y - y) < 6); };
for (const [id, P] of Object.entries(PLACES)) {
  const A = reach(P, oldHit(P)); const B = reach(P, solid(P)); const rows = [];
  const see = (list, t, r) => { let n = 0; let best = Infinity; for (const [x, y] of list) { const d = Math.hypot(t.x - x, t.y - y); if (d < best) best = d; if (d < r) n++; } return [best, n]; };
  for (const [kind, arr, plus] of [['조사', P.spots, REACH], ['출구', P.exits, 0], ['인물', people(P), 0]]) for (const t of arr) {
    const r = t.r ?? 22; const [a, an] = see(A, t, r); const [b, bn] = see(B, t, r + plus);
    if (!an || !bn || process.argv[3] === 'all') rows.push(`${kind} ${t.id || t.to} r${r}: 예전 ${a.toFixed(1)}(${an}자리) → 지금 ${b.toFixed(1)}(${bn}자리)${bn ? '' : '  <<< 안 닿음'}`);
  }
  const maxy = B.reduce((m, v) => Math.max(m, v[1]), 0); console.log(`[${id}] 설 수 있는 자리 ${A.length} → ${B.length}, 가장 아래 y=${maxy}`); rows.forEach((r) => console.log('  ', r));
}
