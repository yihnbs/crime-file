// 3D 로 지은 장소들을 캔버스 하나에 그린다 (12층, 로비, 국밥집, 302호, 복도 … rooms.js). 방은 처음 들어설 때 한 번만 짓는다.
// 누가 어디서 뭘 하는지는 js/world.js 가 정하고, 여기서는 그 값을 읽어 그리기만 한다.
// main.js · dialog.js · fx.js 가 부르는 메서드는 js/stage.js 머리말에 적힌 것과 같다.
import { settings } from '../settings.js';
import { store } from '../api.js';
import { dday } from './art.js';
import { createDiorama } from './diorama.js';
import { PixelPipeline } from './pixel.js';
import { ROOMS } from './rooms.js';
import { W, H } from './rig.js';
import { Sway } from './sway.js';
import { TALL, WIDE } from './actors.js';
import { Fade, Lens, Quake, frame, hidden } from '../lens.js';

const FONTS = ['12px Galmuri11', 'bold 12px Galmuri11', '10px Galmuri9'];   // 간판·포스트잇 글씨. 방을 그리기 전에 받아 둬야 한다
const HEAD = TALL + 3;                 // 인물 발밑에서 머리 위 안내 글씨까지 (픽셀)
const TAG = [34, 12];            // 안내 글씨의 대략적인 크기: 절반 너비, 높이 (픽셀)
const THIN = 180;                // 물건을 가린 형사가 비쳐 보이기까지 (ms)
// 다가가는 구도. at: 대상이 놓일 화면 자리 (아래쪽은 대화창이 덮는다), up: 발밑에서 볼 곳까지 (픽셀), slack: 그림 바깥을 [옆, 위, 아래] 로 얼마나 봐줄지 (방 위쪽에 까만 여백이 있어서 위는 음수. 하늘이 있는 바깥 맵은 그림 밖을 안 비춘다), ms: 걸리는 시간
const SHOT = {
  look: { at: [0.5, 0.42], slack: [24, -34, 80], ms: 340 },
  talk: { zoom: 2, up: 26, at: [0.56, 0.38], slack: [68, -34, 60], ms: 320 },
  close: { zoom: 3, up: 34, at: [0.5, 0.4], slack: [68, -34, 60], ms: 260 },
};

/** parent 안에 캔버스를 만든다. looks: 장소의 look 을 바꿔 끼울 때 {장소 id: look} (시안 비교 페이지가 쓴다) */
export async function createRooms(parent, { assets = 'assets/', looks = {} } = {}) {
  const canvas = parent.appendChild(document.createElement('canvas')); canvas.className = 'off';
  try {
    await Promise.all(FONTS.map((f) => document.fonts.load(f, '가')));
    return new Rooms3D(canvas, new PixelPipeline(canvas), assets, looks);
  } catch (e) { canvas.remove(); throw e; }
}

class Rooms3D {
  constructor(canvas, pipe, assets, looks) {
    this.canvas = canvas; this.pipe = pipe; this.assets = assets; this.looks = looks; this.sets = new Map(); this.set = null; this.world = null; this.sway = null;
    this.raf = 0; this.last = 0; this.quake = null; this.frozen = false; this.thin = new Fade(); this.dark = new Fade(); this.star = null;
    this.lens = new Lens(() => [1, W / 2, H / 2]);
    this.dirty = true;           // 지난번 그림에서 달라진 게 있나. 화면을 바꾸는 코드는 이걸 true 로 켜야 다시 그린다
    this.moved = false;          // 그림은 그대로고 보는 자리만 달라졌나 (다가가기, 흔들림)
    const watch = new ResizeObserver(([e]) => {
      const b = e.devicePixelContentBoxSize?.[0];
      pipe.resize(b?.inlineSize ?? Math.round(e.contentRect.width * devicePixelRatio), b?.blockSize ?? Math.round(e.contentRect.height * devicePixelRatio));
      this.dirty = true; if (this.world) this.draw();
    });
    try { watch.observe(canvas, { box: 'device-pixel-content-box' }); } catch { watch.observe(canvas); }
  }

  /** 이 장소가 3D 로 지어져 있나 */
  has(id) { return Object.hasOwn(ROOMS, id); }

  /** 방 하나를 짓는다 (한 번만). 1초쯤 걸리니 미리 불러 둘 수 있다. 다 지으면 끝나는 Promise */
  build(id) {
    if (!this.sets.has(id)) {
      const room = this.looks[id] ? { ...ROOMS[id], look: this.looks[id] } : ROOMS[id];
      const made = createDiorama(this.pipe, room, this.assets).then((set) => { set.sway = new Sway(set.rig, set.look.sway); return set; });
      made.catch(() => this.sets.delete(id)); this.sets.set(id, made);
    }
    return this.sets.get(id);
  }

  /** 이 장소를 보여 주기 시작한다. 화면이 가려진 동안 부른다. 처음 가는 방이면 짓느라 조금 걸린다 */
  async open(world) {
    dday.text = `D-${4 - (store.state?.case ? 1 : store.state?.day ?? 1)}`; const set = await this.build(world.id); await set.enter(world);
    if (this.set && this.set !== set) this.set.sleep();
    this.set = set; this.world = world; this.sway = set.sway; this.pipe.fine(set.rig.fine, set.look.toon); this.pipe.grade(set.look.grade); this.pipe.palette(set.look.palette ?? null);
    this.sway.jump(world.me.x); this.quake = null; this.pipe.push(0, 0); this.lens.reset(); this.pipe.look(...this.lens.now); this.frozen = false; this.thin.reset(); this.dark.reset(); this.dim(0);
    const me = set.actors[world.me.id];
    if (!set.warm) { set.warm = true; set.mark(set.spots[0]); me.fade(1); this.dirty = true; this.draw(); }   // 나중에 쓸 재질을 미리 한 번 써 둔다. 처음 다가갔을 때 덜컥하지 않게
    me.fade(0); this.shone = undefined; this.shine({ id: null, power: 0 }); this.dirty = true; this.draw();
  }

  /** 보이는 동안만 돌린다 */
  run(on) {
    cancelAnimationFrame(this.raf); this.raf = 0; if (!on) return;
    this.last = performance.now();
    const loop = (ms) => { this.raf = requestAnimationFrame(loop); const dt = Math.max(0, ms - this.last) / 1000; this.last = ms; this.step(dt); };
    this.raf = requestAnimationFrame(loop);
  }

  step(dt) {
    if (this.frozen) return;
    this.world.step(dt);
    if (this.sway.step(this.world.me.x, dt)) this.dirty = true;
    if (this.set.alive.step(dt, this.world.sweat ? this.world.who('sua') : null)) this.dirty = true;
    if (this.quake) {            // 다가가 있으면 그만큼 덜 밀어서, 화면에서 튀는 폭은 늘 같다
      const at = this.quake.step(dt); const z = this.lens.now[0]; this.set.pipe.push((at?.[0] ?? 0) / z, (at?.[1] ?? 0) / z); this.moved = true; if (!at) this.quake = null;
    }
    this.shine(this.world.glow);
    if (this.thin.step(dt)) { this.set.actors[this.world.me.id].fade(this.thin.v); this.dirty = true; }
    if (this.dark.step(dt)) this.dim(this.dark.v);
    if (this.lens.step(dt)) { this.set.pipe.look(...this.lens.now); this.moved = true; }
    this.draw();
  }

  /** 지금 값 그대로 그린다. 달라진 게 없으면 그리지 않는다 (서서 대화할 때 GPU 가 거의 쉰다) */
  draw() {
    const { actors, walls } = this.set;
    for (const p of this.world.people) if (actors[p.id].pose(p)) { this.dirty = true; if (p.lamp) this.set.parts[`lamp:${p.lamp}`]?.position.set(p.x, 0, p.y); }      // 손전등은 든 사람을 따라간다
    this.world.prompt(this);
    if (this.dirty) { walls(); this.set.render(); } else if (this.moved) this.set.pipe.show();
    this.dirty = this.moved = false;
  }

  /** 조사할 물건의 테두리를 빛낸다. 세기를 16단계로 끊어서 숨 쉬는 동안에도 가끔만 다시 그린다 */
  shine({ id, power }) {
    const v = Math.round(power * 16) / 16; const u = this.pipe.mCompose.uniforms.uGlow; if (id === this.shone && v === u.value) return;
    this.shone = id; this.set.mark(id); u.value = v; this.dirty = true;
  }

  /** 대상(star)만 남기고 방을 어둡게. k = 0 평소 ~ 1 모순 */
  dim(k) {
    const n = this.world.who(this.star); const { rig, pipe, actors } = this.set; pipe.dark(n ? k : 0, ...(n ? rig.project(n.x, 0, n.y) : [0, 0]));
    for (const id of Object.keys(actors)) actors[id].dim(id === this.star ? 0 : k); this.dirty = true;
  }

  /** 대상의 안내 글씨가 놓일 자리 (화면 비율 0~1). 시야가 돌면 같이 움직인다. 형사나 간판을 가리게 되면 그 위로 올라간다 */
  where(t) {
    const { rig, signs, anchor } = this.set; const me = this.world.me; const n = this.world.who(t.id);
    const [a, foot] = rig.project(...(n ? [n.x, 0, n.y] : anchor[t.id] || [t.x, 5, t.y])); let b = foot - (n ? HEAD : 4);
    for (const { at, half, h } of [{ at: [me.x, 0, me.y], half: WIDE / 2, h: HEAD }, ...signs]) {
      const [c, d] = rig.project(...at); if (Math.abs(a - c) < half + TAG[0] && b > d - h && b - TAG[1] < d) b = d - h;
    }
    return this.frac(Math.round(a * 2) / 2, Math.floor(b * 2 + 1e-4) / 2);   // 인물과 같은 도트 칸에 맞춘다. 안 그러면 걷는 사람 위에서 글씨가 떨린다
  }
  /** 640×360 그림의 한 점 → 지금 화면의 비율 0~1 */
  frac(a, b) { const [z, x, y] = this.lens.now; return [((a - x) * z) / W + 0.5, ((b - y) * z) / H + 0.5]; }
  floor = (x, y) => this.frac(...this.set.rig.project(x, 0, y));
  /** 대상이 화면에서 차지한 네모 [x0, y0, x1, y1] (0~1) */
  bounds(t) {
    const { rig, parts } = this.set; const n = this.world.who(t.id); const box = !n && this.boxOf(parts[`spot:${t.id}`]);
    if (box) { const { min, max } = box; const p = [rig.project(min.x, max.y, min.z), rig.project(max.x, max.y, min.z), rig.project(min.x, min.y, max.z), rig.project(max.x, min.y, max.z)]; const xs = p.map((q) => q[0]); const ys = p.map((q) => q[1]); return [...this.frac(Math.min(...xs), Math.min(...ys)), ...this.frac(Math.max(...xs), Math.max(...ys))]; }
    const [a, foot] = rig.project((n ?? t).x, 0, (n ?? t).y).map(Math.round); return n ? [...this.frac(a - 11, foot - TALL - 1), ...this.frac(a + 11, foot + 3)] : [...this.frac(a - 22, foot - 46), ...this.frac(a + 22, foot + 8)];
  }
  /** 화면의 한 점(0~1)이 물건의 네모가 아니라 그려진 모양 위인가. 삼각형을 하나씩 화면에 옮겨 본다 */
  covers(id, fx, fy) {
    const g = this.set.parts[`spot:${id}`]?.geometry; if (!g) return false; const { rig } = this.set; const { position: p, az } = g.attributes;
    const at = (i) => { const z = p.getZ(i); const [u, v] = rig.project(p.getX(i), p.getY(i), z); const [x, y] = this.frac(u - rig.shift(z) + rig.shift(az.getX(i)), v); return [x - fx, y - fy]; };   // 시야가 돌면 물건은 az 깊이로 통째로 밀린다 (diorama.js 의 skew)
    for (let i = 0; i < p.count; i += 3) { const [a, b, c] = [at(i), at(i + 1), at(i + 2)]; const s = [[a, b], [b, c], [c, a]].map(([u, v]) => u[0] * v[1] - u[1] * v[0]); if (s.every((k) => k > 0) || s.every((k) => k < 0)) return true; }
    return false;
  }
  boxOf(m) { const g = m?.geometry; if (!g) return null; if (!g.boundingBox) g.computeBoundingBox(); return g.boundingBox; }

  // ---------------------------------------------------------------- 밖에서 부르는 것
  get target() { return this.world.target; }
  face(id) { this.world.face(id); }
  nearbyOf(id) { return this.world.nearbyOf(id); }
  travel(to) { return this.world.travel(to); }
  focus(id, shot = 'look') {
    const { rig, pipe, parts } = this.set; const s = SHOT[shot]; const slack = this.set.look.sky ? [0, s.slack[1], 0] : this.tight ? [0, ...s.slack.slice(1)] : s.slack;      // tight: 벽 끝에 선 장면이라 옆의 까만 곳을 안 비춘다 (days.js)
    const p = id === 'me' ? this.world.me : this.world.who(id);
    let at = p && (() => { const [x, y] = rig.project(p.x, 0, p.y); return [x, y - s.up]; }); let zoom = s.zoom;
    if (!p) {
      const g = parts[`spot:${id}`]?.geometry; if (!g) return Promise.resolve();
      if (!g.boundingBox) g.computeBoundingBox(); const { min, max } = g.boundingBox; const m = [0, 1, 2].map((i) => (min.getComponent(i) + max.getComponent(i)) / 2);
      at = () => rig.project(...m); zoom = 2;
      const me = this.world.me; const [fx, fy] = rig.project(me.x, 0, me.y); const [x0, y0] = rig.project(min.x, max.y, min.z); const [x1, y1] = rig.project(max.x, min.y, max.z);
      this.thin.to(hidden([x0, y0, x1, y1], [fx - WIDE / 3, fy - TALL * 0.94, fx + WIDE / 3, fy]) > 0.2 ? 1 : 0, THIN);   // 형사가 물건을 가리고 섰으면 비쳐 보이게
    }
    return this.lens.to(() => frame(pipe.crisp(zoom), ...at(), ...s.at, [W, H], [W, H], slack), s.ms);
  }
  release(ms = 320) { this.thin.to(0, THIN); return this.lens.to(this.lens.home, ms, true); }
  freeze(on) { this.frozen = on; }
  light(name, id) {
    const on = name === 'shock'; const ms = on ? 180 : 320; if (on) this.star = id; this.dark.to(on ? 1 : 0, ms);
    return new Promise((r) => { setTimeout(r, ms); });
  }
  shake(power = 1, ms = 340) {
    const size = 8 * power * settings.get('shake'); this.quake = size > 0 ? new Quake(size, ms) : null; this.set.pipe.push(0, 0); this.moved = true;
    return new Promise((r) => { setTimeout(r, ms); });
  }
}
