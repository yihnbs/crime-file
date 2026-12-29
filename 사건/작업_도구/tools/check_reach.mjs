// 지금 게임(OfficeScene.js)의 이동 규칙 그대로, 시작 지점에서 걸어갈 수 있는 칸을 모두 찾고 조사 지점마다 닿는지 본다
import { readFileSync } from 'fs';
const src = readFileSync('/Users/yubin/whiteout/game/frontend/js/places.js', 'utf8');
const { PLACES } = await import('data:text/javascript,' + encodeURIComponent(src));
const blocked = (B, x, y) => B.some(([x0, y0, x1, y1]) => x + 3 > x0 && x - 3 < x1 && y > y0 && y - 2 < y1);
for (const [name, P] of Object.entries(PLACES)) {
  const people = [...P.npcs, ...P.extras];
  const ok = (x, y) => x > 0 && x < 320 && y > 0 && y < 180 && !blocked(P.blocks, x, y)
    && !people.some((n) => Math.abs(n.x - x) < 12 && Math.abs(n.y - y) < 6);
  const step = 0.5; const key = (x, y) => `${x},${y}`;
  const s = P.spawn._; const seen = new Set([key(s.x, s.y)]); const q = [[s.x, s.y]];
  while (q.length) {
    const [x, y] = q.pop();
    for (const [dx, dy] of [[step, 0], [-step, 0], [0, step], [0, -step]]) {
      const nx = x + dx; const ny = y + dy;
      if (!seen.has(key(nx, ny)) && ok(nx, ny)) { seen.add(key(nx, ny)); q.push([nx, ny]); }
    }
  }
  const cells = [...seen].map((k) => k.split(',').map(Number));
  const out = P.spots.map((t) => {
    const near = cells.filter(([x, y]) => Math.hypot(t.x - x, t.y - y) < t.r);
    // 게임은 가장 가까운 대상만 고르므로, 다른 대상보다 가까운 칸이 있어야 실제로 조사된다
    const pick = near.filter(([x, y]) => {
      const d = Math.hypot(t.x - x, t.y - y);
      return ![...P.spots.filter((o) => o !== t), ...P.exits].some((o) => { const e = Math.hypot(o.x - x, o.y - y); return e < o.r && e < d; });
    });
    const min = Math.min(...cells.map(([x, y]) => Math.hypot(t.x - x, t.y - y)));
    return `${t.id}(${t.label}) r=${t.r} 최단=${min.toFixed(1)} ${pick.length ? '닿음' : near.length ? '닿지만 다른 대상에 가려짐' : '*** 안 닿음'}`;
  });
  console.log(`[${name}] 걸을 수 있는 칸 ${cells.length}\n  ` + out.join('\n  '));
}
