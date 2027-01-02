// 장소 하나에서 벌어지는 일: 걷기, 부딪힘, 대표 순찰, 가까운 대상 고르기, 서로 돌아보기, 안내 글씨.
// 그리는 방식과 상관없는 규칙은 전부 여기 있다. 2D(scenes/OfficeScene.js)와 3D(office3d/scene.js)는
// 이 값을 읽어서 그리기만 하므로 두 맵의 결과가 늘 같다. 생명칸·증거 같은 게임 규칙은 서버에 있다.
// 좌표는 places.js 의 칸(320×180), 시간은 초.
import { tr } from './i18n.js';
import { ai, bus, store } from './api.js';
import { sfx } from './audio.js';
import { heading } from './keys.js';
import { talkLabel, who } from './people.js';
import { PLACES } from './places.js';
import { Roam } from './roam.js';
import { route } from './route.js';
import { newWalker, walk, blocked, REACH, SPEED } from './walk.js';

const NEAR = 70;                 // 이 거리 안이면 '옆에 있다' (권위 압박 판정)
// 강태오 순찰: 이사실 앞 ↔ 재무팀 쪽 복도. 대표가 근처면 백수아가 말을 아낀다.
const PATROL = { home: { x: 262, y: 150, wait: 9 }, post: { x: 140, y: 147, wait: 12 }, speed: 26 };
const CYCLE = [1, 0, 2, 0];      // 걷는 그림: 왼발 → 모은 발 → 오른발 → 모은 발
const STRIDE = 6.2;              // 형사는 이만큼 갈 때마다 그림을 바꾼다. 다리 벌린 폭(6칸)에 가까울수록 발이 덜 미끄러진다
const BOSS_STRIDE = 4;
const EASY = 0.7;               // 사람은 물건보다 이만큼 쉽게 잡힌다. 계산대 뒤의 사장처럼 앞에 물건이 놓인 사람에게도 말을 걸 수 있게
const FLOOR = { office: 'carpet', lobby: 'marble', gukbap: 'vinyl', server: 'marble' };   // 바닥마다 발소리가 다르다 (js/audio.js)

const LOOK = { side: [1, 0], up: [0, -1], down: [0, 1] };   // 보는 쪽
const FRONT = 0.5;              // 보고 있는 쪽의 것은 이만큼 가깝게, 등진 것은 이만큼 멀게 친다. 거울을 보고 섰는데 옆 사람이 잡히지 않게

const promptEl = document.getElementById('prompt'); const box = document.getElementById('game');
const aimEl = document.createElement('div'); aimEl.id = 'aim'; aimEl.className = 'hidden'; const marks = document.createElement('div'); marks.id = 'marks'; const flag = document.createElement('div'); flag.id = 'flag'; flag.className = 'hidden';
const bulbs = document.createElement('div'); bulbs.id = 'bulbs'; const legend = document.createElement('div'); legend.id = 'agents'; legend.className = 'hidden'; promptEl.before(marks, bulbs, aimEl, flag, legend);
let inTown = false; function tellAgents() { legend.innerHTML = `<i></i><b>AGENT</b><span></span>`; legend.lastChild.textContent = tr(ai.state === 'off' || ai.state === 'lost' ? 'agent.off' : store.state?.case === 'village' ? 'agent.town' : 'agent.what'); bulbs.classList.toggle('off', ai.state === 'off' || ai.state === 'lost'); } tellAgents(); bus.addEventListener('ai', tellAgents);
let live = null;                 // 지금 화면에 보이는 세계 (마우스가 여기에 말한다)
let mouse = null; let moved = 0;  // 마우스가 가리키는 자리 [가로, 세로] (0~1) 와 마지막으로 움직인 때. 가만히 두거나 방향키로 걷기 시작하면 잊는다

/** 화면에 서는 사람. row = 보는 쪽(down·side·up), flip = 옆모습이 왼쪽을 보나, col = 걷는 그림 0~2, up = 숨쉬느라 1칸 들썩였나 */
const person = (kind, p) => ({ kind, id: p.id, x: p.x, y: p.y, row: p.row, flip: !!p.flip, r: p.r ?? 22, tail: p.tail, behind: p.behind, lamp: p.lamp, col: 0, trip: 0, up: false, walking: false,
  phase: Math.random(), period: 0.52 + Math.random() * 0.16 });

/** 날이 바뀌면 달라지는 자리 (서버의 stage). id 가 같으면 덮어쓰고, 없으면 더하고, gone 이면 뺀다 */
const mend = (list, more = []) => [...list.map((o) => ({ ...o, ...more.find((m) => m.id === o.id) })), ...more.filter((m) => !list.some((o) => o.id === m.id))].filter((o) => !o.gone && o.x !== undefined);
const placeNow = (id) => { const P = PLACES[id]; const m = store.state?.stage?.[id]; return m ? { ...P, npcs: mend(P.npcs, m.npcs), extras: mend(P.extras, m.extras), spots: mend(P.spots, m.spots), hide: m.hide } : P; };
/** 이미 본 물건인가. 그 뒤에 글이 바뀌었으면 다시 새것이다 */
const seen = (id) => store.seen.has(id) && !store.state?.fresh?.includes(id);

const P_EDGE = (place, me, dx, dy) => place.edge?.(me, dx, dy) ?? null;
export class World {
  /** id: places.js 의 장소, from: 어디서 왔나 (서는 자리가 달라진다) */
  constructor(id, from = '_') {
    const P = placeNow(id); const s = P.spawn[from] || P.spawn._;
    this.id = id; this.place = P; this.floor = P.floor ?? FLOOR[id];
    this.me = { ...person('me', { id: P.me ?? 'det', ...s, row: s.facing }), ...newWalker(s.x, s.y) };
    this.cast = [...P.npcs.map((p) => person('npc', p)), ...P.extras.map((p) => person('extra', p))];
    this.people = [...this.cast, this.me];
    this.patrol = this.who('boss') ? { to: 'post', wait: PATROL.home.wait } : null;
    this.roam = new Roam(this, this.patrol ? 'boss' : null);   // 나머지는 제자리 둘레를 서성인다
    this.target = null;          // 지금 말 걸거나 조사할 수 있는 대상 {kind, id, label, x, y}
    this.leaving = false;        // 다른 장소로 가는 중
    this.time = 0; this.trod = -1; this.calm = 0; this.shove = 0;
    this.path = null; this.goal = null; this.hold = null;   // 눌러서 가는 길 [[x, y] …], 닿으면 할 일의 대상, 닿은 뒤 붙들고 있는 대상
    this.hover = null;           // 마우스가 가리키는 대상
    this.glow = { id: null, power: 0 };   // 조사할 물건의 빛. 그리는 쪽이 읽어 간다
    this.blocks = P.blocks;      // 막힌 곳. 3D 맵에서는 그 맵에만 있는 물건(props)이 더해진다 → furnish()
    this.hit = (x, y) => blocked(this.blocks, x, y) || this.cast.some((n) => !n.tail?.() && Math.abs(n.x - x) < 12 && Math.abs(n.y - y) < 6);
    this.pick();
  }

  who(id) { return this.cast.find((n) => n.id === id); }

  /** 3D 맵에만 놓인 물건(places 의 props)을 막힌 곳에 넣거나 뺀다. 그리는 쪽이 정해지면 부른다. 그 물건 속에 서 있게 되면 가장 가까운 빈자리로 비킨다 */
  furnish(on) {
    const P = this.place; this.blocks = on && P.props ? [...P.blocks, ...P.props] : P.blocks; this.budge();
  }

  /** 내가 막힌 자리에 서 있으면 가장 가까운 빈자리로 비킨다 */
  budge() {
    const me = this.me; if (!this.hit(me.x, me.y)) return;
    for (let r = 2; r < 60; r += 2) for (let a = 0; a < 16; a++) { const x = me.x + Math.cos(a * 0.3927) * r; const y = me.y + Math.sin(a * 0.3927) * r; if (!this.hit(x, y)) { me.x = x; me.y = y; this.pick(); return; } }
  }

  /** 저장해 둔 자리에 세운다. 맵이 바뀌어 막힌 자리면 문 앞에 그대로 두고, 돌아온 사람이 서 있으면 바로 옆에 선다 */
  stand({ x, y, row, flip }) { if (!blocked(this.blocks, x, y)) { Object.assign(this.me, { x, y, row, flip }); this.budge(); } this.pick(); }

  /** 한 프레임. 대화·수첩·노트북·장소 이동 중에는 걷지 못한다 */
  step(dt) {
    dt = Math.min(dt, 0.1); this.time += dt;
    const free = !store.busy && !this.leaving && !document.querySelector('.modal:not(.hidden)');
    this.calm = free ? this.calm + dt : 0; if (!free) this.halt();
    let [dx, dy] = free ? heading() : [0, 0]; if (dx || dy) { this.halt(); this.hold = null; mouse = null; this.budge(); }      // 걸어온 사람과 겹쳐 서서 끼었으면 먼저 비킨다
    const me = this.me;
    if (this.path) for (let n = Math.max(1, Math.ceil(dt * 60 - 1e-6)), i = 0; i < n; i++) { if (this.path) [dx, dy] = this.follow(dt / n); walk(me, dx, dy, dt / n, this.hit); if (!this.path) dx = dy = 0; } else walk(me, dx, dy, dt, this.hit);
    if (dx || dy) { me.row = Math.abs(dx) > Math.abs(dy) ? 'side' : dy < 0 ? 'up' : 'down'; if (me.row === 'side') me.flip = dx < 0; }
    const end = free && !this.path && (dx || dy) ? P_EDGE(this.place, me, dx, dy) : null;      // 맵 끝을 계속 밀면 왜 못 가는지 한 줄. 손을 떼거나 끝에서 물러나야 다시 나온다
    if (!end) { this.shove = 0; } else if (this.shove >= 0 && (this.shove += dt) > 0.22) { this.shove = -1; bus.dispatchEvent(new CustomEvent('edge', { detail: end })); }
    const going = me.walking; me.walking = me.speed > 4;
    if (me.walking) {
      const was = me.col; me.trip += me.speed * dt; me.col = CYCLE[Math.floor(me.trip / STRIDE) % 4];
      // 발이 바닥에 닿는 그림(1 왼발, 2 오른발)으로 바뀌는 순간에 발소리. 모서리에 비비적거릴 때 따다닥거리지 않게 사이를 둔다
      if (me.col && me.col !== was && this.time - this.trod > 0.12) { this.trod = this.time; sfx.step(this.floor, me.col - 1, me.speed / SPEED); }
    } else if (going) { me.trip = Math.floor(me.trip / STRIDE) % 4 < 2 ? STRIDE * 2 : 0; me.col = 0; }   // 막 멈췄다. 다음에는 반대쪽 발부터 내딛는다
    me.up = me.walking && !me.col;               // 다리가 모일 때 1칸 올라갔다가 디딜 때 내려온다. 몸무게가 실려 보인다
    if (this.patrol && !this.roam.lent('boss')) this.stepPatrol(dt);
    this.roam.step(dt, store.busy || this.leaving);
    // 숨쉬기: 늘였다 줄이면 도트가 꿀렁거린다 → 걷지 않는 인물은 덩어리째 1칸 들썩
    for (const n of this.cast) n.up = n.walking ? n.id !== 'boss' && !n.col : Math.floor(this.time / n.period + n.phase) % 2 === 1;   // 걸을 때는 다리가 모이는 순간에. 대표는 흔들림 없이 걷는다
    this.pick(); this.shine(dt);
  }

  /** 조사할 수 있는 물건은 숨 쉬듯 은은하게 빛난다. 이미 본 물건은 약하게 켜져만 있다 */
  shine(dt) {
    const t = this.hover ?? this.target; const id = !store.busy && !this.leaving && t?.kind === 'spot' ? t.id : null; const g = this.glow;
    if (id && id !== g.id) { g.id = id; g.power = 0; }
    const goal = !id ? 0 : seen(id) ? 0.4 : 0.8 + 0.2 * Math.sin(this.time * 4);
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
    const { x, y, row, flip } = this.me; let best = null; let bestD = Infinity; const [lx, ly] = LOOK[row] ?? LOOK.down; const sx = flip ? -lx : lx;
    if (this.hold && Math.hypot(this.hold.x - x, this.hold.y - y) < this.hold.r * 1.2) { this.target = this.hold; return; } this.hold = null;
    for (const t of this.things()) {
      const far = Math.hypot(t.x - x, t.y - y); const front = far < 3 ? 1 : ((t.x - x) * sx + (t.y - y) * ly) / far; const person = t.kind === 'npc' || t.kind === 'extra';
      if (far >= t.r * (person ? (front < -0.2 && !this.who(t.id)?.tail?.() ? 0.7 : 1) : t.kind === 'spot' ? 1 + 0.3 * Math.max(0, front) : 1)) continue;   // 보고 있는 물건은 조금 멀리서도, 등진 사람은 바짝 붙어야 잡힌다
      const d = (far / t.r) * (person ? EASY : 1) * (1.25 - FRONT * front) + (this.who(t.id)?.tail?.() ? 9 : 0);      // 졸졸 따라다니는 사람은 다른 것이 없을 때만 잡힌다
      if (d < bestD) { bestD = d; best = t; }
    }
    this.target = best;
  }

  /** 이 장소에서 말 걸거나 조사하거나 나갈 수 있는 것 전부 {kind, id, label, x, y, r(닿는 거리)} */
  things() {
    if (this.mute) return [];      // 소문이 도는 동안은 걷기만 한다 (js/village/gossip.js)
    const P = this.place; return [...this.cast.filter((n) => n.r).map((n) => ({ kind: n.kind, id: n.id, label: talkLabel(n.id), x: n.x, y: n.y, r: n.r })),
      ...P.spots.map((s) => ({ kind: 'spot', id: s.id, enter: s.enter, label: s.enter ? s.label : tr(seen(s.id) ? 'world.again' : 'world.look', s.label), x: s.x, y: s.y, r: s.r + REACH })), ...P.exits.map((e) => ({ kind: 'exit', id: e.to, label: e.label, x: e.x, y: e.y, r: e.r }))];
  }

  // ---------------------------------------------------------------- 마우스로 걷기
  halt() { this.path = null; this.goal = null; }
  /** 누른 데로 간다. t = 누른 대상 (바닥이면 null) */
  go(x, y, t = null) {
    if (store.busy || this.leaving || this.calm < 0.25) return;                              // 대사를 넘기던 클릭으로 걷지 않게 한 박자 쉰다
    this.hold = null; this.goal = t; this.tries = 3; this.lag = 0; this.lay(t ?? { x, y }, t?.r);
  }
  lay(to, r) { this.budge(); this.path = route(this.hit, this.me, to, r); }
  /** 길을 따라가는 방향. 다 왔으면 대상을 붙들고 알린다 (main.js · witness/main.js 가 듣고 말을 걸거나 조사한다) */
  follow(dt) {
    const me = this.me; while (this.path.length && Math.hypot(this.path[0][0] - me.x, this.path[0][1] - me.y) < 1.3) { const [x, y] = this.path.shift(); if (!this.hit(x, y)) { me.x = x; me.y = y; } }   // 꺾이는 점에는 딱 맞춰 선다. 좁은 틈에서 모서리에 걸리지 않게
    this.lag = me.speed < 8 ? this.lag + dt : 0; const stuck = this.lag > 0.4;
    if (this.path.length && !stuck) return [this.path[0][0] - me.x, this.path[0][1] - me.y];
    const t = this.goal && this.things().find((o) => o.id === this.goal.id && o.kind === this.goal.kind);
    if (t && Math.hypot(t.x - me.x, t.y - me.y) >= t.r && this.tries-- > 0) { this.lag = 0; this.lay(t, t.r); return [0, 0]; }   // 그새 걸어간 사람은 따라간다
    this.halt(); if (t && Math.hypot(t.x - me.x, t.y - me.y) < t.r) { this.hold = t; this.pick(); setTimeout(() => bus.dispatchEvent(new CustomEvent('arrive'))); } return [0, 0];
  }

  /** 이 사람이 나에게 걸어온다 (js/roam.js) */
  approach(id, left) { return this.roam.approach(id, left); }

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

  /** 화면 위에 얹는 것: 'Space · 거울 조사하기' 안내, 말 걸 사람을 감싸는 모서리, 아직 얘기 안 해 본 사람 머리 위의 말줄임표. 그리는 쪽이 매 프레임 부른다.
   *  v.where(대상) 안내 글이 놓일 자리 · v.bounds(대상) 대상이 차지한 네모 [x0, y0, x1, y1] · v.floor(x, y) 바닥의 한 점. 모두 화면 비율 0~1 */
  prompt(v) {
    live = this; this.view = v; this.shown = performance.now();
    const off = store.busy || this.leaving; this.hover = off || !mouse || this.path || performance.now() - moved > 2500 || document.querySelector('.modal:not(.hidden)') ? null : this.under(...mouse); box.style.cursor = this.hover ? 'pointer' : '';
    const t = off ? null : this.hover ?? this.target; promptEl.classList.toggle('hidden', !t);
    const near = !!t && this.target?.id === t.id && this.target.kind === t.kind;
    if (t) {
      const text = `${near ? 'Space' : tr('world.click')} · ${t.label}`; if (promptEl.textContent !== text) promptEl.textContent = text;
      const [x, y] = v.where(t); promptEl.style.left = `${Math.max(0.12, Math.min(0.88, x)) * 100}%`; promptEl.style.top = `${y * 100}%`;
    }
    const person = t && (t.kind === 'npc' || t.kind === 'extra'); aimEl.classList.toggle('hidden', !person); promptEl.classList.toggle('over', t?.kind === 'npc'); if (person) place(aimEl, v.bounds(t));
    const quiet = off ? [] : this.cast.filter((n) => this.mute ? n.mutter : n.r && (who(n.id)?.call || !who(n.id)?.met) && n.id !== t?.id); while (marks.children.length < quiet.length) marks.append(document.createElement('i')); while (marks.children.length > quiet.length) marks.lastChild.remove();
    quiet.forEach((n, i) => { const [x0, y0, x1] = v.bounds(n); marks.children[i].style.left = `${((x0 + x1) / 2) * 100}%`; marks.children[i].style.top = `${y0 * 100}%`; marks.children[i].className = `${n.kind === 'npc' ? 'over' : ''}${who(n.id)?.call ? ' call' : ''}`; });      // call: 물어볼 것이 새로 생긴 사람
    // AI 가 붙은 사람 머리 위의 전구. 혼자 수사하는 동안(store.digging)은 빠르게 깜빡인다
    const smart = off ? [] : this.cast.filter((n) => n.kind === 'npc'); while (bulbs.children.length < smart.length) bulbs.append(document.createElement('i')); while (bulbs.children.length > smart.length) bulbs.lastChild.remove();
    smart.forEach((n, i) => { const [x0, y0, x1] = v.bounds(n); const b = bulbs.children[i]; b.style.left = `${((x0 + x1) / 2) * 100}%`; b.style.top = `${y0 * 100}%`; b.classList.toggle('busy', store.digging === n.id); });
    const town = !off && store.state?.case === 'village'; if (town !== inTown) { inTown = town; tellAgents(); }      // 마을은 아홉 명이 모두 agent 라서 사람마다 전구를 안 붙이고 설명만 띄운다
    legend.classList.toggle('hidden', !smart.length && !town);
  }

  /** 화면의 그 자리에 있는 대상. 사람이 먼저고, 물건은 작은 것이 먼저다. 사람 앞을 가린 물건(places.js 의 behind)은 그려진 모양 위에서만 사람보다 먼저다 */
  under(fx, fy) {
    const size = (t) => { const [a, b, c, d] = this.view.bounds(t); return (c - a) * (d - b); }; const rank = { npc: 0, extra: 0, spot: 1, exit: 2 };
    const all = this.things().filter((t) => { const [a, b, c, d] = this.view.bounds(t); return fx > a - 0.006 && fx < c + 0.006 && fy > b - 0.01 && fy < d + 0.01; }).sort((a, b) => rank[a.kind] - rank[b.kind] || size(a) - size(b));
    const front = all.length > 1 && this.who(all[0].id)?.behind; return (front && all.find((t) => front.includes(t.id) && this.view.covers?.(t.id, fx, fy))) || (all[0] ?? null);
  }
  /** 화면의 한 점 → 바닥의 칸. 바닥은 거의 평평하게 찍히므로 몇 번 고쳐 가면 맞는다 */
  ground(fx, fy) {
    const f = this.view.floor; let x = 160; let y = 90; const o = f(x, y); const [ax, ay] = f(x + 40, y).map((k, i) => (k - o[i]) / 40); const [bx, by] = f(x, y + 40).map((k, i) => (k - o[i]) / 40); const det = ax * by - bx * ay;
    for (let i = 0; i < 4; i++) { const p = f(x, y); const u = fx - p[0]; const w = fy - p[1]; x += (u * by - w * bx) / det; y += (w * ax - u * ay) / det; }
    return [Math.max(0, Math.min(320, x)), Math.max(0, Math.min(180, y))];
  }
}
function place(e, [x0, y0, x1, y1]) { Object.assign(e.style, { left: `${x0 * 100}%`, top: `${y0 * 100}%`, width: `${(x1 - x0) * 100}%`, height: `${(y1 - y0) * 100}%` }); }

const at = (e) => { const r = box.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; };
const awake = () => live && performance.now() - live.shown < 300;                            // 심문실이나 까만 화면에서는 세계가 멈춰 있다
box.addEventListener('pointermove', (e) => { if (e.movementX || e.movementY) { mouse = at(e); moved = performance.now(); } });
box.addEventListener('pointerleave', () => { mouse = null; });
box.addEventListener('click', (e) => {
  if (!awake() || document.querySelector('.modal:not(.hidden)')) return; const [fx, fy] = at(e); const t = live.under(fx, fy);
  if (t) { live.go(t.x, t.y, t); return; }
  live.go(...live.ground(fx, fy)); const end = live.path?.at(-1); if (!end) return;
  const [x, y] = live.view.floor(...end); Object.assign(flag.style, { left: `${x * 100}%`, top: `${y * 100}%` }); flag.className = ''; flag.style.animation = 'none'; void flag.offsetWidth; flag.style.animation = '';
});
