// 장소 하나에서 벌어지는 일: 걷기, 부딪힘, 대표 순찰, 가까운 대상 고르기, 서로 돌아보기, 안내 글씨.
// 그리는 방식과 상관없는 규칙은 전부 여기 있다. 2D(scenes/OfficeScene.js)와 3D(office3d/scene.js)는
// 이 값을 읽어서 그리기만 하므로 두 맵의 결과가 늘 같다. 행동력·증거 같은 게임 규칙은 서버에 있다.
// 좌표는 places.js 의 칸(320×180), 시간은 초.
import { store } from './api.js';
import { sfx } from './audio.js';
import { heading } from './keys.js';
import { PLACES } from './places.js';
import { newWalker, walk, blocked, REACH, SPEED } from './walk.js';

const NEAR = 70;                 // 이 거리 안이면 '옆에 있다' (권위 압박 판정)
// 강태오 순찰: 이사실 앞 ↔ 재무팀 쪽 복도. 대표가 근처면 백수아가 말을 아낀다.
const PATROL = { home: { x: 262, y: 150, wait: 9 }, post: { x: 140, y: 147, wait: 12 }, speed: 26 };
const CYCLE = [1, 0, 2, 0];      // 걷는 그림: 왼발 → 모은 발 → 오른발 → 모은 발
const STRIDE = 6.2;              // 형사는 이만큼 갈 때마다 그림을 바꾼다. 다리 벌린 폭(6칸)에 가까울수록 발이 덜 미끄러진다
const BOSS_STRIDE = 4;
const EASY = 0.7;               // 사람은 물건보다 이만큼 쉽게 잡힌다. 계산대 뒤의 사장처럼 앞에 물건이 놓인 사람에게도 말을 걸 수 있게
const FLOOR = { office: 'carpet', lobby: 'marble', gukbap: 'vinyl' };   // 바닥마다 발소리가 다르다 (js/audio.js)

const promptEl = document.getElementById('prompt');

/** 화면에 서는 사람. row = 보는 쪽(down·side·up), flip = 옆모습이 왼쪽을 보나, col = 걷는 그림 0~2, up = 숨쉬느라 1칸 들썩였나 */
const person = (kind, p) => ({ kind, id: p.id, x: p.x, y: p.y, row: p.row, flip: !!p.flip, r: p.r ?? 22, col: 0, trip: 0, up: false, walking: false,
  phase: Math.random(), period: 0.52 + Math.random() * 0.16 });

export class World {
  /** id: places.js 의 장소, from: 어디서 왔나 (서는 자리가 달라진다) */
  constructor(id, from = '_') {
    const P = PLACES[id]; const s = P.spawn[from] || P.spawn._;
    this.id = id; this.place = P; this.floor = P.floor ?? FLOOR[id];
    this.me = { ...person('me', { id: P.me ?? 'det', ...s, row: s.facing }), ...newWalker(s.x, s.y) };
    this.cast = [...P.npcs.map((p) => person('npc', p)), ...P.extras.map((p) => person('extra', p))];
    this.people = [...this.cast, this.me];
    this.patrol = this.who('boss') ? { to: 'post', wait: PATROL.home.wait } : null;
    this.target = null;          // 지금 말 걸거나 조사할 수 있는 대상 {kind, id, label, x, y}
    this.leaving = false;        // 다른 장소로 가는 중
    this.time = 0; this.trod = -1;
    this.glow = { id: null, power: 0 };   // 조사할 물건의 빛. 그리는 쪽이 읽어 간다
    this.blocks = P.blocks;      // 막힌 곳. 3D 맵에서는 그 맵에만 있는 물건(props)이 더해진다 → furnish()
    this.hit = (x, y) => blocked(this.blocks, x, y) || this.cast.some((n) => Math.abs(n.x - x) < 12 && Math.abs(n.y - y) < 6);
    this.pick();
  }

  who(id) { return this.cast.find((n) => n.id === id); }

  /** 3D 맵에만 놓인 물건(places 의 props)을 막힌 곳에 넣거나 뺀다. 그리는 쪽이 정해지면 부른다. 그 물건 속에 서 있게 되면 가장 가까운 빈자리로 비킨다 */
  furnish(on) {
    const P = this.place; this.blocks = on && P.props ? [...P.blocks, ...P.props] : P.blocks; const me = this.me; if (!this.hit(me.x, me.y)) return;
    for (let r = 2; r < 60; r += 2) for (let a = 0; a < 16; a++) { const x = me.x + Math.cos(a * 0.3927) * r; const y = me.y + Math.sin(a * 0.3927) * r; if (!this.hit(x, y)) { me.x = x; me.y = y; this.pick(); return; } }
  }

  /** 저장해 둔 자리에 세운다. 맵이 바뀌어 막힌 자리면 문 앞에 그대로 둔다 */
  stand({ x, y, row, flip }) { if (!this.hit(x, y)) Object.assign(this.me, { x, y, row, flip }); this.pick(); }

  /** 한 프레임. 대화·수첩·노트북·장소 이동 중에는 걷지 못한다 */
  step(dt) {
    dt = Math.min(dt, 0.1); this.time += dt;
    const free = !store.busy && !this.leaving && !document.querySelector('.modal:not(.hidden)');
    const [dx, dy] = free ? heading() : [0, 0];
    const me = this.me; walk(me, dx, dy, dt, this.hit);
    if (dx || dy) { me.row = Math.abs(dx) > Math.abs(dy) ? 'side' : dy < 0 ? 'up' : 'down'; if (me.row === 'side') me.flip = dx < 0; }
    const going = me.walking; me.walking = me.speed > 4;
    if (me.walking) {
      const was = me.col; me.trip += me.speed * dt; me.col = CYCLE[Math.floor(me.trip / STRIDE) % 4];
      // 발이 바닥에 닿는 그림(1 왼발, 2 오른발)으로 바뀌는 순간에 발소리. 모서리에 비비적거릴 때 따다닥거리지 않게 사이를 둔다
      if (me.col && me.col !== was && this.time - this.trod > 0.12) { this.trod = this.time; sfx.step(this.floor, me.col - 1, me.speed / SPEED); }
    } else if (going) { me.trip = Math.floor(me.trip / STRIDE) % 4 < 2 ? STRIDE * 2 : 0; me.col = 0; }   // 막 멈췄다. 다음에는 반대쪽 발부터 내딛는다
    me.up = me.walking && !me.col;               // 다리가 모일 때 1칸 올라갔다가 디딜 때 내려온다. 몸무게가 실려 보인다
    if (this.patrol) this.stepPatrol(dt);
    // 숨쉬기: 늘였다 줄이면 도트가 꿀렁거린다 → 걷지 않는 인물은 덩어리째 1칸 들썩
    for (const n of this.cast) n.up = !n.walking && Math.floor(this.time / n.period + n.phase) % 2 === 1;
    this.pick(); this.shine(dt);
  }

  /** 조사할 수 있는 물건은 숨 쉬듯 은은하게 빛난다. 이미 본 물건은 약하게 켜져만 있다 */
  shine(dt) {
    const id = !store.busy && !this.leaving && this.target?.kind === 'spot' ? this.target.id : null; const g = this.glow;
    if (id && id !== g.id) { g.id = id; g.power = 0; }
    const goal = !id ? 0 : store.seen.has(id) ? 0.4 : 0.8 + 0.2 * Math.sin(this.time * 4);
    g.power += (goal - g.power) * (1 - Math.exp(-dt * 12)); if (!id && g.power < 0.02) { g.id = null; g.power = 0; }
  }

  /** 강태오가 이사실 앞과 재무팀 복도를 오간다. 대화 중이거나 형사가 앞을 막으면 멈춘다 */
  stepPatrol(dt) {
    const st = this.patrol; const b = this.who('boss'); const me = this.me; const was = b.col;
    b.walking = false; b.col = 0;
    if (store.busy) return;
    if (st.wait > 0) { st.wait -= dt; return; }
    const goal = PATROL[st.to]; const dx = goal.x - b.x; const dy = goal.y - b.y; const dist = Math.hypot(dx, dy);
    b.row = 'side'; b.flip = dx < 0;
    if (Math.hypot(me.x - (b.x + Math.sign(dx) * 10), me.y - b.y) < 12) return;
    if (dist < 1) {              // 도착. 이사실 앞에서는 왼쪽, 복도에서는 오른쪽을 보고 선다
      b.x = goal.x; b.y = goal.y; b.flip = st.to === 'home';
      st.wait = goal.wait; st.to = st.to === 'home' ? 'post' : 'home'; return;
    }
    const go = Math.min(dist, PATROL.speed * dt);
    b.x += (dx / dist) * go; b.y += (dy / dist) * go; b.walking = true;
    b.trip += go; b.col = CYCLE[Math.floor(b.trip / BOSS_STRIDE) % 4];
    // 왼발만 '딱'. 형사에게서 멀면 작게, 있는 쪽 귀로
    if (b.col && b.col !== was) sfx[b.col === 1 ? 'heel' : 'sole'](1 / (1 + (Math.hypot(b.x - me.x, b.y - me.y) / 60) ** 2), Math.max(-1, Math.min(1, (b.x - me.x) / 120)));
  }

  /** 지금 할 수 있는 대상 하나. 저마다 닿는 거리에 견주어 가장 가까운 것 */
  pick() {
    const { x, y } = this.me; const P = this.place; let best = null; let bestD = Infinity;
    const look = (kind, list, r, make) => {
      for (const t of list) { const d = (Math.hypot(t.x - x, t.y - y) / r(t)) * (kind === 'npc' || kind === 'extra' ? EASY : 1); if (Math.hypot(t.x - x, t.y - y) < r(t) && d < bestD) { bestD = d; best = { kind, x: t.x, y: t.y, ...make(t) }; } }
    };
    for (const kind of ['npc', 'extra']) look(kind, this.cast.filter((n) => n.kind === kind), (n) => n.r, (n) => ({ id: n.id, label: '대화' }));
    look('spot', P.spots, (s) => s.r + REACH, (s) => ({ id: s.id, label: s.label }));
    look('exit', P.exits, (e) => e.r, (e) => ({ id: e.to, label: `▶ ${e.label}` }));
    this.target = best;
  }

  /** 이 인물 옆(NEAR 칸)에 있는 다른 용의자 id 목록 */
  nearbyOf(id) {
    const n = this.who(id); if (!n) return [];
    return this.cast.filter((o) => o.kind === 'npc' && o !== n && Math.hypot(o.x - n.x, o.y - n.y) < NEAR).map((o) => o.id);
  }

  /** 백수아가 식은땀을 흘리나 (대표가 가까이 있을 때만) */
  get sweat() { return this.nearbyOf('sua').includes('boss'); }

  /** 형사와 대상이 서로 돌아본다. 대상이 물건이면 형사만 그쪽을 본다 */
  face(id) {
    const n = this.who(id); const me = this.me; const t = n || this.place.spots.find((s) => s.id === id); if (!t) return;
    const side = Math.abs(t.x - me.x) > Math.abs(t.y - me.y) * (n ? 1 : 1.4) + (n ? 0 : 2);   // 물건은 대개 벽 쪽(위)에 있다
    me.row = side ? 'side' : t.y < me.y + (n ? 0 : 3) ? 'up' : 'down'; if (side) me.flip = t.x < me.x;
    if (n) { n.row = side ? 'side' : me.y < n.y ? 'up' : 'down'; if (side) n.flip = me.x < n.x; }
  }

  /** 'Space · 시신' 안내. at(대상) = 그 대상이 지금 화면 어디에 있는지 [가로, 세로] (0~1). 그리는 쪽이 매 프레임 부른다 */
  prompt(at) {
    const t = store.busy || this.leaving ? null : this.target;
    promptEl.classList.toggle('hidden', !t);
    if (!t) return;
    const text = `Space · ${t.label}`; if (promptEl.textContent !== text) promptEl.textContent = text;
    const [x, y] = at(t); promptEl.style.left = `${x * 100}%`; promptEl.style.top = `${y * 100}%`;
  }
}
