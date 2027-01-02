// 사람들이 가만히 서 있지 않게: 제자리 둘레를 서성이고, 가끔 다른 데를 본다. 부르면 걸어온다.
// 자리는 world.js 의 cast 가 들고 있고, 2D·3D 맵은 그 값을 읽어 그리기만 한다. 좌표는 places.js 의 칸, 시간은 초.
import { clear, flood, route } from './route.js';
import { blocked } from './walk.js';

// 제자리에서 이만큼까지 돌아다닌다. rail = 계산대 뒤처럼 옆으로만 움직이는 사람 [왼쪽 끝, 오른쪽 끝]. 0 = 앉아 있거나 해서 고개만 돌린다
const ROAM = { sua: 14, sunja: 26, det: 34, doyun: 44, sera: 30, mansu: 30, guard: { rail: [64, 88] }, owner: { rail: [240, 264] }, kim: 0 };
const PACE = { sunja: 14, mansu: 17, owner: 16, guard: 16 };      // 걷는 빠르기 (칸/초). 나이 든 사람은 천천히
const CYCLE = [1, 0, 2, 0]; const STRIDE = 4;
const LINGER = 3;                 // 얘기가 끝난 뒤나, 내가 다가갔을 때 이만큼은 그 자리에 있다
const rand = (a, b) => a + Math.random() * (b - a);

export class Roam {
  /** skip = 따로 걷는 사람(대표 순찰) */
  constructor(world, skip) {
    this.w = world; this.call = null;
    this.folk = world.cast.filter((n) => n.id !== skip).map((n) => ({ n, home: { x: n.x, y: n.y, row: n.row, flip: n.flip }, range: ROAM[n.id] ?? 0, wait: rand(0.5, 3), path: null, near: 0 }));
  }

  step(dt, busy) {
    const me = this.w.me; this.folk = this.folk.filter((f) => !f.lent || f.led || this.call?.f === f);
    for (const f of this.folk) {
      const { n } = f; if (f.go) { this.march(f, dt); continue; } if (f.chat) continue; if (this.call?.f === f) { this.come(dt); continue; }
      if (!busy && n.tail?.()) { this.trail(f, dt); continue; }
      if (f.led && !busy) { f.path ??= route((x, y) => (f.lent || f.back ? this.shut(n, x, y) : blocked(this.w.blocks, x, y)), n, f.home); if (!f.path.length || Math.hypot(n.x - f.home.x, n.y - f.home.y) < 4) { f.led = false; this.still(f); n.row = f.back ? f.home.row : 'down'; if (f.back) { n.flip = f.home.flip; f.back = false; } } else if (this.walk(f, dt, 24) && !f.back) f.led = false; continue; }
      if (busy) { this.still(f); f.wait = Math.max(f.wait, LINGER); continue; }
      // 내가 말을 걸러 오거나 마우스를 올리면 서서 기다린다. 길목에서 마주쳤을 때는 조금 있다가 제 갈 길을 간다
      const mine = [this.w.goal, this.w.hold, this.w.hover].some((t) => t?.id === n.id); const near = Math.hypot(me.x - n.x, me.y - n.y) < 24; if (near && !f.near && f.range && !f.range.rail) this.look(n, me); f.near = near ? f.near + dt : 0;
      if (mine || (near && f.near < LINGER)) { this.still(f); f.wait = Math.max(f.wait, 0.6); continue; }
      if (f.path) this.walk(f, dt, PACE[n.id] ?? 22); else if ((f.wait -= dt) <= 0) this.next(f);
    }
  }

  /** 내 뒤를 졸졸 따라온다. 서 있는 사람은 돌아서 오고, 돌아갈 틈도 없으면 그 사람 옆을 비집고 지나온다. 세 걸음 뒤에서 멈추고, 내가 돌아보면 딴 데를 본다 */
  trail(f, dt) {
    const { n } = f; const me = this.w.me; const far = Math.hypot(me.x - n.x, me.y - n.y); f.wait -= dt;
    if (far < (f.path ? 27 : 42)) { this.still(f); this.look(n, me); const seen = me.row === 'side' ? Math.abs(n.y - me.y) < 14 && (n.x < me.x) === me.flip : (n.y < me.y) === (me.row === 'up') && Math.abs(n.x - me.x) < 14; if (seen && !me.walking) { n.row = 'side'; n.flip = me.x > n.x; } return; }
    if (!f.path || f.wait <= 0) { f.wait = 0.5;
      const wall = (x, y) => blocked(this.w.blocks, x, y); const on = (o, x, y, k) => Math.abs(o.x - x) < 14 + k && Math.abs(o.y - y) < 8 + k;      // 한 칸 더 넉넉히 돌아간다. 딱 붙어 가면 옷깃이 걸려 못 간다
      const others = this.w.cast.filter((o) => o !== n && !on(o, n.x, n.y, 0)).map((o) => [o, on(o, n.x, n.y, 1) ? 0 : 1]);
      f.path = route((x, y) => wall(x, y) || others.some(([o, k]) => on(o, x, y, k)), n, me, 24); const end = f.path.at(-1) ?? [n.x, n.y];
      const shy = Math.hypot(end[0] - me.x, end[1] - me.y) > 27; if (shy) f.path = route(wall, n, me, 24); f.slip = shy || others.length < this.w.cast.length - 1;      // 이미 누구와 겹쳐 있어도 비집고 나온다
      if (!f.path.length) { this.still(f); return; } }
    if (this.walk(f, dt, Math.min(70, 30 + far * 0.5))) this.still(f);
  }

  still(f) { if (f.n.walking) { f.n.walking = false; f.n.col = 0; } f.path = null; f.slip = false; }

  /** 다음에 할 일: 고개를 돌리거나, 둘레의 빈 데로 걸어간다 */
  next(f) {
    const { n, home, range } = f; f.wait = rand(1.5, 4.5);
    if (!range || Math.random() < 0.25) { if (!range) { n.row = home.row; n.flip = Math.random() < 0.3 ? !home.flip : home.flip; } else this.turn(n); return; }
    if (range.rail) { f.path = [[rand(...range.rail), home.y]]; return; }
    for (let i = 0; i < 40; i++) {
      const a = rand(0, Math.PI * 2); const r = range * Math.sqrt(rand(0.1, 1)); const x = Math.round(home.x + Math.cos(a) * r); const y = Math.round(home.y + Math.sin(a) * r * 0.7);
      if (Math.hypot(x - n.x, y - n.y) < 10 || !this.roomy(n, x, y)) continue;
      const path = route((u, v) => this.shut(n, u, v), n, { x, y }); const end = path.at(-1); if (!end || Math.hypot(end[0] - x, end[1] - y) > 2) continue;
      let long = 0; path.reduce((p, q) => { long += Math.hypot(q[0] - p[0], q[1] - p[1]); return q; }, [n.x, n.y]); if (long > range * 3) continue;
      f.path = path; return;
    }
  }
  /** 이쪽을 돌아본다 */
  look(n, t) { const side = Math.abs(t.x - n.x) > Math.abs(t.y - n.y); n.row = side ? 'side' : t.y < n.y ? 'up' : 'down'; if (side) n.flip = t.x < n.x; }
  turn(n) { const k = Math.floor(rand(0, 3)); n.row = k ? 'side' : 'down'; n.flip = k === 2; }

  /** 이 사람이 지나갈 수 없는 자리인가. 나와 다른 사람은 조금 넉넉히 비켜 간다 */
  shut(n, x, y) { return blocked(this.w.blocks, x, y) || this.w.people.some((o) => o !== n && Math.abs(o.x - x) < 14 && Math.abs(o.y - y) < 8); }
  /** 한 걸음 더 가면 벽이나 사람에게 부딪히나. 이미 바짝 붙어 있으면 멀어지는 쪽으로만 갈 수 있다. 나에게 파고들어 가두지 않게. 따라오는 사람의 길은 벽을 보고 깔았으니 모서리에 반 칸 스치는 것은 봐준다 */
  bumps({ n, range, slip, sure }, x, y) {
    if (sure) return false;
    if (!range?.rail && !n.tail?.() && blocked(this.w.blocks, x, y) && !blocked(this.w.blocks, n.x, n.y)) return true;
    return this.w.people.some((o) => o !== n && !(slip && o !== this.w.me) && Math.abs(o.x - x) < 14 && Math.abs(o.y - y) < 8 && Math.hypot(o.x - x, o.y - y) < Math.hypot(o.x - n.x, o.y - n.y));
  }
  /** 멈춰 서도 길을 막지 않는 자리인가: 둘레가 트여 있고, 조사할 것과 문 앞이 아니다 */
  roomy(n, x, y) {
    const { blocks, place, people } = this.w;
    for (const [i, j] of [[-18, 0], [18, 0], [0, -10], [0, 10], [-18, -10], [18, -10], [-18, 10], [18, 10], [-9, -10], [9, -10], [-9, 10], [9, 10]]) if (blocked(blocks, x + i, y + j)) return false;
    return !people.some((o) => o !== n && Math.abs(o.x - x) < 32 && Math.abs(o.y - y) < 18) && ![...place.spots, ...place.exits].some((s) => Math.hypot(s.x - x, s.y - y) < s.r + 6);
  }

  /** 길을 따라 한 걸음. 다 왔으면 true */
  walk(f, dt, pace) {
    const { n } = f; const [x, y] = f.path[0]; const dx = x - n.x; const dy = y - n.y; const far = Math.hypot(dx, dy); const go = Math.min(far, pace * dt);
    if (far < 0.5) { f.path.shift(); if (f.path.length) return false; this.still(f); return true; }
    const u = n.x + (dx / far) * go; const v = n.y + (dy / far) * go; if (this.bumps(f, u, v)) { this.still(f); f.wait = rand(1, 3); return false; }   // 누가 앞을 막았다
    n.x = u; n.y = v; n.walking = true; n.trip += go; n.col = CYCLE[Math.floor(n.trip / STRIDE) % 4];
    if (Math.abs(dx) > Math.abs(dy) * 0.8) { n.row = 'side'; n.flip = dx < 0; } else n.row = dy < 0 ? 'up' : 'down';
    return false;
  }

  /** 앞장서서 한 곳까지 걸어간다. 닿으면 거기 서 있는다 */
  guide(id, [x, y]) { const f = this.folk.find((o) => o.n.id === id); if (!f) return; f.home = { x, y, row: 'down', flip: false }; f.led = true; }

  /** 장면 도중에 여럿이 저마다의 자리까지 걸어온다. {id: [x, y, 누구]}, 누구를 적으면 서로 마주 본다. 다 서면 끝난다. 길이 막혀도 5초 뒤에는 그 자리에 선다 */
  gather(to) {
    const all = Object.entries(to).map(([id, [x, y, who]]) => { const f = this.folk.find((o) => o.n.id === id); if (!f) return null; const path = route((u, v) => blocked(this.w.blocks, u, v), f.n, { x, y }); return new Promise((done) => { f.go = { x, y, who, path, left: 5, done }; }); });
    return Promise.all(all);
  }
  /** 이 사람이 저 사람을 찾아가 마주 선다. 저 사람은 그 자리에서 기다리고, 얘기가 끝나면 part 로 놓아준다. 그러면 저마다 있던 데로 걸어 돌아간다 */
  visit(id, to) {
    const [f, g] = [id, to].map((k) => this.folk.find((o) => o.n.id === k)); for (const o of [f, g]) { this.still(o); o.chat = true; o.led = false; }
    const path = this.meet(f.n, g.n) ?? []; const [x, y] = path.at(-1) ?? [f.n.x, f.n.y]; let long = 0; path.reduce((p, q) => { long += Math.hypot(q[0] - p[0], q[1] - p[1]); return q; }, [f.n.x, f.n.y]);
    return new Promise((done) => { f.go = { x, y, who: to, path, left: long / 46 + 1, done }; });
  }
  part(...ids) { for (const f of this.folk) if (ids.includes(f.n.id)) { f.chat = false; f.home = { ...f.base }; f.led = true; } }
  /** 한자리에 있던 사람들도 둘레를 서성이게 한다 */
  loose(on) { for (const f of this.folk) { f.range = on ? 26 : ROAM[f.n.id] ?? 0; f.chat = false; f.base = { ...f.home }; } }
  march(f, dt) {
    const { n, go } = f; go.left -= dt; let step = 46 * dt;
    while (step > 0 && go.path.length) { const [x, y] = go.path[0]; const dx = x - n.x; const dy = y - n.y; const far = Math.hypot(dx, dy); if (far <= step) { n.x = x; n.y = y; step -= far; go.path.shift(); continue; }
      n.x += (dx / far) * step; n.y += (dy / far) * step; n.trip += step; step = 0; n.row = Math.abs(dx) > Math.abs(dy) * 0.8 ? 'side' : dy < 0 ? 'up' : 'down'; n.flip = n.row === 'side' && dx < 0; }
    if (go.path.length && go.left > 0) { n.walking = true; n.col = CYCLE[Math.floor(n.trip / STRIDE) % 4]; return; }
    n.x = go.x; n.y = go.y; f.go = null; this.still(f); f.home = { x: n.x, y: n.y, row: 'up', flip: false }; n.row = 'up'; n.flip = false;
    const t = go.who === 'me' ? this.w.me : this.w.who(go.who); if (t) { this.look(n, t); if (t !== this.w.me) this.look(t, n); } go.done();
  }

  /** 나와 마주 설 자리와 거기까지의 길. 가구를 돌아 내 바로 옆까지 온다. 다른 사람은 비켜 가고, 길목이 막혔으면 옆을 비집고 지난다 */
  meet(n, me = this.w.me) {
    const wall = (x, y) => blocked(this.w.blocks, x, y); const on = (o, x, y, a, b) => Math.abs(o.x - x) < a && Math.abs(o.y - y) < b;
    const others = this.w.people.filter((o) => o !== n && o !== me); const seats = [];
    for (const r of [20, 24, 17]) for (let a = 0; a < 16; a++) {      // 옆자리가 먼저다. 앞뒤로 서면 둘이 겹쳐 보인다
      const x = Math.round(me.x + Math.cos(a * 0.3927) * r); const y = Math.round(me.y + Math.sin(a * 0.3927) * r * 0.8);
      if (!wall(x, y) && !on(me, x, y, 14, 8) && !others.some((o) => on(o, x, y, 14, 8)) && clear(wall, [x, y], [me.x, me.y])) seats.push([x, y, Math.abs(Math.sin(a * 0.3927)) * 60 + Math.abs(r - 20)]);
    }
    for (const [a, b] of [[14, 8], [8, 4], [0, 0]]) {
      const hit = (x, y) => wall(x, y) || on(me, x, y, 13, 7) || others.some((o) => on(o, x, y, a, b) && !on(o, n.x, n.y, a, b)); const steps = flood(hit, n);
      const best = seats.map(([x, y, cost]) => [x, y, steps(x, y) < 0 ? Infinity : steps(x, y) + cost]).sort((p, q) => p[2] - q[2])[0];
      if (best?.[2] < Infinity) return route(hit, n, { x: best[0], y: best[1] });
    }
    return null;
  }
  /** 이 사람이 내 앞까지 걸어온다. 마주 섰거나 올 길이 아예 없으면 끝난다 */
  approach(id) {
    const f = this.folk.find((o) => o.n.id === id) ?? this.lend(id); const me = this.w.me; if (!f) return Promise.resolve(); const { n } = f;
    if (Math.hypot(n.x - me.x, n.y - me.y) < 22 && clear((x, y) => blocked(this.w.blocks, x, y), [n.x, n.y], [me.x, me.y])) return Promise.resolve();
    this.still(f); f.path = this.meet(n); if (!f.path?.length) { f.path = null; return Promise.resolve(); }
    let long = 0; f.path.reduce((p, q) => { long += Math.hypot(q[0] - p[0], q[1] - p[1]); return q; }, [n.x, n.y]); f.sure = true;      // 다들 멈춰 있는 동안이고 길을 미리 다 보았다. 가다가 서지 않는다
    return new Promise((done) => { this.call = { f, pace: Math.max(46, long / 5), done }; });
  }
  /** 따로 걷는 사람(대표)도 잠깐 맡는다. 얘기가 끝나면 제자리로 걸어 돌아가고, 그때까지 순찰은 쉰다 */
  lend(id) {
    const n = this.w.who(id); if (!n) return null; const f = { n, home: { ...this.w.place.npcs.find((p) => p.id === id) }, range: 1, wait: 0, path: null, near: 0, led: true, lent: true }; this.folk.push(f); return f;
  }
  lent(id) { return this.folk.some((f) => f.lent && f.n.id === id); }
  come(dt) {
    const c = this.call; const over = this.walk(c.f, dt, c.pace) || !c.f.path;
    if (over) { this.still(c.f); c.f.sure = false; this.call = null; if (!c.f.range) c.f.led = c.f.back = true; c.done(); }      // 늘 한자리에 있는 사람은 얘기가 끝나면 제자리로 돌아간다
  }
}
