// 누른 곳까지 가는 길. 한 칸 간격으로 퍼져 나가며 찾고(이사실처럼 한 칸짜리 틈이 있다), 곧게 갈 수 있는 데는 곧게 편다. 좌표는 places.js 의 칸.
const W = 321; const H = 181; const SIDE = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];

/** 두 점 사이를 곧장 걸어갈 수 있나 */
export function clear(hit, [ax, ay], [bx, by]) {
  const n = Math.ceil(Math.hypot(bx - ax, by - ay) * 2); for (let i = 1; i <= n; i++) if (hit(ax + ((bx - ax) * i) / n, ay + ((by - ay) * i) / n)) return false; return true;
}
/** from 에서 걸어서 닿는 데를 다 짚는다. (x, y) 까지 몇 걸음인지 알려 주고, 못 가는 데는 -1 */
export function flood(hit, from) {
  const at = (x, y) => Math.round(y) * W + Math.round(x); const step = new Int32Array(W * H).fill(-1); const line = [at(from.x, from.y)]; step[line[0]] = 0;
  const shut = (x, y) => x < 0 || y < 0 || x >= W || y >= H || hit(x, y);
  for (let i = 0; i < line.length; i++) { const k = line[i]; const x = k % W; const y = Math.floor(k / W);
    for (const [dx, dy] of SIDE.slice(0, 4)) { const n = k + dy * W + dx; if (step[n] >= 0 || shut(x + dx, y + dy)) continue; step[n] = step[k] + 1; line.push(n); } }
  return (x, y) => (x < 0 || y < 0 || x >= W || y >= H ? -1 : step[at(x, y)]);
}
/** from 에서 to 로 가는 꺾이는 점들 [[x, y] …]. r 이 있으면 to 에서 그만큼 안에 드는 데까지만 (넉넉히 안쪽으로 먼저 찾는다). 못 가는 데면 갈 수 있는 데까지 */
export function route(hit, from, to, r = 0) {
  const x0 = Math.round(from.x); const y0 = Math.round(from.y); const back = new Int32Array(W * H).fill(-1); const wall = new Int8Array(W * H);
  const shut = (x, y) => { if (x < 0 || y < 0 || x >= W || y >= H) return true; const k = y * W + x; return (wall[k] ||= hit(x, y) ? 1 : 2) === 1; };
  const far = (k) => Math.hypot((k % W) - to.x, Math.floor(k / W) - to.y); const line = [y0 * W + x0]; back[line[0]] = line[0]; let best = line[0]; let near = far(best); let edge = -1;
  for (let i = 0; i < line.length; i++) {
    const k = line[i]; const d = far(k); if (d < near) { near = d; best = k; } if (r && edge < 0 && d < r * 0.95) edge = k; if (r && d < r * 0.75) { best = edge = k; break; }
    const x = k % W; const y = Math.floor(k / W);
    for (const [dx, dy] of SIDE) { const n = k + dy * W + dx; if (shut(x + dx, y + dy) || back[n] >= 0 || (dx && dy && (shut(x + dx, y) || shut(x, y + dy)))) continue; back[n] = k; line.push(n); }
  }
  const cells = []; for (let k = edge >= 0 ? edge : best; ; k = back[k]) { cells.unshift([k % W, Math.floor(k / W)]); if (back[k] === k) break; }
  if (!hit(from.x, from.y) && cells[1] && clear(hit, [from.x, from.y], cells[1])) cells[0] = [from.x, from.y]; else cells.unshift([from.x, from.y]);
  const path = []; for (let i = 0; i < cells.length - 1;) { let j = cells.length - 1; while (j > i + 1 && !clear(hit, cells[i], cells[j])) j--; path.push(cells[j]); i = j; }
  return path;
}
