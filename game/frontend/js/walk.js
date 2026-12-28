// 걷는 느낌: 가속·감속, 벽 타고 미끄러지기, 모서리 비켜 가기.
// 그리는 방식과 상관없는 계산이라 2D·3D 맵이 같이 쓸 수 있다. 좌표는 places.js 의 칸(320×180), 시간은 초.

export const SPEED = 76;        // 최고 속도 (칸/초). 더 빠르면 발놀림이 못 따라가서 미끄러져 보인다
const ACCEL = 1100;             // 출발: 0.07초 만에 최고 속도
const BRAKE = 2400;             // 멈춤: 0.03초, 1칸 남짓 더 나간다
const TURN = 2400;              // 반대로 꺾을 때는 더 빠르게
const BODY = 2;                 // 발 너비의 절반
const DEPTH = 1;                // 발 앞뒤 두께
const NUDGE = 5;                // 모서리에 이만큼까지 걸리면 옆으로 비켜 준다
const SLICE = 1 / 60;           // 한 번에 계산하는 가장 긴 시간. 더 길면 한 걸음이 얇은 벽보다 길어진다
export const REACH = 2;         // 조사 지점의 r 에 더해 주는 손 길이

/** 발이 막힌 곳에 닿는가. 지도 밖도 막힌 곳이다 (로비·국밥집은 문 앞에 아래쪽 벽이 없다) */
export function blocked(blocks, x, y) {
  if (x < 0 || x > 320 || y < 0 || y > 180) return true;
  for (const [x0, y0, x1, y1] of blocks) {
    if (x + BODY > x0 && x - BODY < x1 && y > y0 && y - DEPTH < y1) return true;
  }
  return false;
}

export const newWalker = (x, y) => ({ x, y, vx: 0, vy: 0, speed: 0 });

/** 한 프레임 걷는다. dx, dy = 누른 방향 (-1, 0, 1), hit(x, y) = 거기 설 수 없으면 true */
export function walk(w, dx, dy, dt, hit) {
  const x0 = w.x; const y0 = w.y;
  const n = Math.max(1, Math.ceil(dt / SLICE - 1e-6));
  for (let i = 0; i < n; i++) slice(w, dx, dy, dt / n, hit);
  w.speed = dt ? Math.min(SPEED, Math.hypot(w.x - x0, w.y - y0) / dt) : 0;
}

function slice(w, dx, dy, dt, hit) {
  const len = Math.hypot(dx, dy) || 1;
  const gx = (dx / len) * SPEED; const gy = (dy / len) * SPEED;        // 가고 싶은 속도
  const rate = !(dx || dy) ? BRAKE : w.vx * gx + w.vy * gy < 0 ? TURN : ACCEL;
  const ex = gx - w.vx; const ey = gy - w.vy;
  const need = Math.hypot(ex, ey);
  const k = need ? Math.min(1, (rate * dt) / need) : 0;
  w.vx += ex * k; w.vy += ey * k;

  const x0 = w.x; const y0 = w.y;
  if (w.vx) { if (hit(w.x + w.vx * dt, w.y)) w.vx = 0; else w.x += w.vx * dt; }
  if (w.vy) { if (hit(w.x, w.y + w.vy * dt)) w.vy = 0; else w.y += w.vy * dt; }
  // 한 방향으로만 미는데 모서리에 살짝 걸렸으면 비켜 갈 수 있는 쪽으로 밀어 준다
  if (dx && !dy && w.x === x0) nudge(w, dx, 0, dt, hit);
  if (dy && !dx && w.y === y0) nudge(w, 0, dy, dt, hit);
}

/** 양옆을 가까운 데부터 더듬는다. 더듬다 막히면 그쪽은 거기서 끝 — 벽 너머의 빈자리로 밀려나지 않는다 */
function nudge(w, dx, dy, dt, hit) {
  const sides = [1, -1];
  for (let d = 0.5; d <= NUDGE; d += 0.5) {
    for (const s of [...sides]) {
      const x = w.x + (dx ? 0 : s * d); const y = w.y + (dx ? s * d : 0);
      if (hit(x, y)) { sides.splice(sides.indexOf(s), 1); continue; }
      if (hit(x + dx, y + dy)) continue;
      const m = Math.min(d, SPEED * 0.7 * dt) * s;
      if (dx) w.y += m; else w.x += m;
      return;
    }
  }
}
