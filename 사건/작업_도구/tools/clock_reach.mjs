// 벽시계를 잡을 수 있는 자리 수 (게임의 blocked 와 pick 규칙 그대로)
import { readFileSync, writeFileSync } from 'fs';
const J = '/Users/yubin/whiteout/game/frontend/js/'; const T = '/private/tmp/claude-501/s/604077061137/scratchpad/clock/'; import { mkdirSync } from 'fs'; mkdirSync(T, { recursive: true });
for (const f of ['walk', 'places']) writeFileSync(`${T}${f}.mjs`, readFileSync(`${J}${f}.js`, 'utf8').replace(/from '\.\/(\w+)\.js'/g, "from './$1.mjs'"));
try { writeFileSync(`${T}keys.mjs`, readFileSync(`${J}keys.js`, 'utf8')); } catch {}
globalThis.document = { addEventListener() {} }; globalThis.addEventListener = () => {};
const { blocked, REACH } = await import(`${T}walk.mjs`); const { PLACES } = await import(`${T}places.mjs`); const P = PLACES.office;
const seen = new Set(['157,150']); const q = [[157, 150]];
while (q.length) { const [x, y] = q.pop(); for (const [a, b] of [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]]) { const k = `${a},${b}`; if (!seen.has(k) && a > 0 && a < 320 && b > 0 && b < 180 && !blocked(P.blocks, a, b)) { seen.add(k); q.push([a, b]); } } }
for (const R of [22, 26, 30, 34, 38]) {
  const c = {}; const at = [];
  for (const k of seen) { const [x, y] = k.split(',').map(Number); let best = null; let bd = 9; for (const s of P.spots) { const r = (s.id === 'clock' ? R : s.r) + REACH; const d = Math.hypot(s.x - x, s.y - y) / r; if (d < 1 && d < bd) { bd = d; best = s.id; } } if (best) c[best] = (c[best] ?? 0) + 1; if (best === 'clock') at.push(k); }
  console.log(R, JSON.stringify(c), at.slice(0, 3).join(' '));
}
