// 실제 이동은 한 프레임에 1.47칸씩이라 좌표가 딱 떨어지지 않는다 → 어긋난 격자로 다시 본다. 발 크기를 줄였을 때도 비교.
import { readFileSync } from 'fs';
const { PLACES } = await import('data:text/javascript,' + encodeURIComponent(readFileSync('/Users/yubin/whiteout/game/frontend/js/places.js', 'utf8')));
const obj = JSON.parse(readFileSync('/Users/yubin/whiteout/game/backend/content/objects.json', 'utf8'));
const P = PLACES.office;
const run = (body, depth, reach) => {
  const blocked = (x, y) => P.blocks.some(([x0, y0, x1, y1]) => x + body > x0 && x - body < x1 && y > y0 && y - depth < y1);
  const ok = (x, y) => !blocked(x, y) && !P.npcs.some((n) => Math.abs(n.x - x) < 12 && Math.abs(n.y - y) < 6);
  const st = 0.25; const s = [P.spawn._.x + 0.13, P.spawn._.y + 0.13];
  const seen = new Set(['0,0']); const q = [[0, 0]]; const cells = [];
  while (q.length) {
    const [i, j] = q.pop(); cells.push([s[0] + i * st, s[1] + j * st]);
    for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const k = `${i + a},${j + b}`;
      if (!seen.has(k) && ok(s[0] + (i + a) * st, s[1] + (j + b) * st)) { seen.add(k); q.push([i + a, j + b]); }
    }
  }
  return P.spots.map((t) => [t, cells.reduce((m, [x, y]) => Math.min(m, Math.hypot(t.x - x, t.y - y)), Infinity) < t.r + reach]);
};
const now = run(3, 2, 0); const small = run(2, 1, 0);
now.forEach(([t, a], i) => console.log(`${t.label.padEnd(8, '　')} 지금: ${a ? '닿음' : '안 닿음'} | 발을 1칸 줄이면: ${small[i][1] ? '닿음' : '안 닿음'} | 단서: ${JSON.stringify(obj[t.id]?.clue ?? null)}`));
