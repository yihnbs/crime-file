// 로우폴리 조립기: 상자·원통·공·천을 쌓으면 부품(part)마다 메시 하나로 합쳐 준다.
// 좌표는 게임 월드와 같다. x = places.js 의 x, z = places.js 의 y, y = 바닥에서 잰 높이.
import * as THREE from 'three';

const TAU = Math.PI * 2;
/** 거의 붙어 있는 면끼리는 같은 깊이로 묶는다. 안 그러면 시야가 돌 때 둘 사이가 1픽셀씩 벌어졌다 붙었다 한다 */
export const slab = (z) => (z < 60 ? 57 : z > 90.3 && z < 94 ? 92 : Math.round(z / 2) * 2);
const colors = new Map();
const linear = (c) => { if (!colors.has(c)) { const k = new THREE.Color(c); colors.set(c, [k.r, k.g, k.b]); } return colors.get(c); };

export class Kit {
  constructor(atlas) {
    this.atlas = atlas;
    this.m = new THREE.Matrix4();
    this.parts = new Map();
    this.cur = null;
    this.signs = [];      // 글씨 간판 {at: 아래쪽 가운데, half: 절반 너비, h: 높이 (픽셀)}. 안내 글씨가 비켜 간다
    this.anchor = null;   // 시야 기준 깊이. null 이면 꼭짓점마다 자기 깊이를 쓴다 (→ 옆면이 드러난다)
  }

  /** 이 안에서 만든 것은 통째로 깊이 z 를 따른다. 작은 물건은 이래야 시야가 돌아도 모양이 안 일그러진다 */
  hold(z, fn) { const keep = this.anchor; if (keep === null) this.anchor = z; fn(); this.anchor = keep; }

  /** 지금 좌표계에서 앞뒤로 얇은 덩어리면 한 깊이로 묶는다 */
  thin(cz, ez, fn) { if (this.anchor === null && ez < 6.5) this.hold(slab(cz), fn); else fn(); }

  /** 이 안에서 만든 것은 name 부품으로 모인다 */
  part(name, fn) {
    const prev = this.cur;
    if (!this.parts.has(name)) this.parts.set(name, { p: [], n: [], u: [], c: [], g: [], a: [] });
    this.cur = this.parts.get(name);
    fn();
    this.cur = prev;
    return this;
  }

  /** (x,y,z)로 옮기고 돌린 좌표계 안에서 만든다. o: {rx, ry, rz, s} */
  at(x, y, z, o, fn) {
    if (typeof o === 'function') { fn = o; o = {}; }
    const keep = this.m.clone();
    const s = o.s ?? 1;
    this.m.multiply(new THREE.Matrix4().compose(new THREE.Vector3(x, y, z),
      new THREE.Quaternion().setFromEuler(new THREE.Euler(o.rx || 0, o.ry || 0, o.rz || 0, 'YXZ')), new THREE.Vector3(s, s, s)));
    fn();
    this.m.copy(keep);
  }

  /** 삼각형 하나. uv 는 [u,v] 셋, nor 를 주면 부드러운 음영 */
  tri(a, b, c, ua, ub, uc, tint, glow = 0, nor = null) {
    const v = [a, b, c].map((q) => new THREE.Vector3(...q).applyMatrix4(this.m));
    let ns;
    if (nor) ns = nor.map((q) => new THREE.Vector3(...q).transformDirection(this.m));
    else { const n = v[1].clone().sub(v[0]).cross(v[2].clone().sub(v[0])).normalize(); ns = [n, n, n]; }
    const k = linear(tint || '#ffffff');
    const o = this.cur;
    for (let i = 0; i < 3; i++) { o.p.push(v[i].x, v[i].y, v[i].z); o.n.push(ns[i].x, ns[i].y, ns[i].z); o.c.push(...k); o.g.push(glow); o.a.push(this.anchor ?? slab(v[i].z)); }
    o.u.push(...ua, ...ub, ...uc);
  }

  /** 네모 한 면: 왼아래 → 오른아래 → 오른위 → 왼위 (바깥에서 본 순서) */
  quad(a, b, c, d, reg, tint, glow = 0, both = false) {
    const R = reg || this.atlas.white;
    const A = [R.u0, R.v0]; const B = [R.u1, R.v0]; const C = [R.u1, R.v1]; const E = [R.u0, R.v1];
    this.tri(a, b, c, A, B, C, tint, glow); this.tri(a, c, d, A, C, E, tint, glow);
    if (both) { this.tri(c, b, a, C, B, A, tint, glow); this.tri(d, c, a, E, C, A, tint, glow); }
  }

  /**
   * 상자. (x,y,z)는 왼쪽-아래-뒤 모서리, w·h·d 는 폭·높이·깊이.
   * m: '#색/무늬' 하나로 전부, 또는 면마다 {f 앞, b 뒤, l 왼, r 오른, t 위, all 나머지}. null 인 면은 안 만든다.
   * o: {tint, glow(스스로 빛나는 정도, 숫자 또는 면마다), under(밑면도), snap(글씨가 있는 판: 앞면을 화면 픽셀에 맞춘다)}
   */
  box(x, y, z, w, h, d, m, o = {}) {
    const e = this.m.elements;
    this.thin(e[2] * (x + w / 2) + e[6] * (y + h / 2) + e[10] * (z + d / 2) + e[14], Math.abs(e[2] * w) + Math.abs(e[6] * h) + Math.abs(e[10] * d), () => this.block(x, y, z, w, h, d, m, o));
  }

  /** 글씨가 있는 판: 앞면을 화면 픽셀에 딱 맞춘다. 반 칸 어긋나면 글자의 한 줄이 빠지거나 두 번 찍힌다. (돌아간 판은 그대로 둔다) */
  snap(x, y, z, w, h, d) {
    const e = this.m.elements; const [a, b] = this.atlas.density.f; const { pitch, fine } = this.atlas.rig; const ppu = this.atlas.rig.ppu * fine; if (Math.abs(e[0] - 1) + Math.abs(e[5] - 1) + Math.abs(e[10] - 1) > 1e-6) return [x, y, w, h];
    const down = (z + d + e[14]) * ppu * Math.sin(pitch);
    return [Math.round((x + e[12]) * a) / a - e[12], (Math.round((y + e[13]) * b - down) + down) / b - e[13], Math.round(w * a) / a, Math.round(h * b) / b];
  }

  block(x, y, z, w, h, d, m, o) {
    if (o.snap) [x, y, w, h] = this.snap(x, y, z, w, h, d);
    const X = x + w; const Y = y + h; const Z = z + d;
    const per = typeof m === 'object' && !m.reg;   // 면마다 다른 재질
    const face = (f, W, H, a, b, c, e) => {
      const k = per ? (m[f] !== undefined ? m[f] : m.all) : m;
      if (!k) return;
      const g = typeof o.glow === 'object' ? o.glow[f] || 0 : o.glow || 0;
      this.quad(a, b, c, e, k.reg ? k : this.atlas.mat(k, W, H, f), o.tint, g);
    };
    face('f', w, h, [x, y, Z], [X, y, Z], [X, Y, Z], [x, Y, Z]);
    face('t', w, d, [x, Y, Z], [X, Y, Z], [X, Y, z], [x, Y, z]);
    face('l', d, h, [x, y, z], [x, y, Z], [x, Y, Z], [x, Y, z]);
    face('r', d, h, [X, y, Z], [X, y, z], [X, Y, z], [X, Y, Z]);
    face('b', w, h, [X, y, z], [x, y, z], [x, Y, z], [X, Y, z]);
    if (o.under) face('u', w, d, [x, y, z], [X, y, z], [X, y, Z], [x, y, Z]);
  }

  /**
   * 바닥. 화면 픽셀 한 줄마다 띠 하나로 나눈다. 시야가 돌면 줄마다 정수 픽셀씩만 밀리니까,
   * 그 줄에 서 있는 가구·인물과 늘 같이 움직이고 타일 무늬도 안 뭉개진다 (옛날 격투 게임 바닥과 같은 방식)
   */
  floor(x0, z0, x1, z1, y, R) {
    const { rig } = this.atlas; const c = Math.cos(rig.pitch); const s = Math.sin(rig.pitch); const row = (z) => (y * c - z * s) * rig.ppu; const at = (r) => (y * c - r / rig.ppu) / s;
    const v = (z) => R.v1 + ((R.v0 - R.v1) * (z - z0)) / (z1 - z0); let a = z0;
    for (let r = Math.ceil(row(z0)) - 1; a < z1 - 1e-6; r--) {
      const b = Math.min(z1, at(r)); if (b - a < 1e-6) continue; const F = { u0: R.u0, u1: R.u1, v0: v(b), v1: v(a) }; const from = a;
      this.hold((from + b) / 2, () => this.quad([x0, y, b], [x1, y, b], [x1, y, from], [x0, y, from], F)); a = b;
    }
  }

  /** 다각형 한 면 (잘라낸 벽처럼 네모가 아닌 면). uv 는 그림 한 칸 안에서 0~1 */
  poly(pts, uvs, reg, tint, glow = 0) {
    const R = reg || this.atlas.white; const m = uvs.map(([u, v]) => [R.u0 + (R.u1 - R.u0) * u, R.v0 + (R.v1 - R.v0) * v]);
    for (let i = 1; i < pts.length - 1; i++) this.tri(pts[0], pts[i], pts[i + 1], m[0], m[i], m[i + 1], tint, glow);
  }

  /** 가운데 기준 상자 (돌릴 때 편하다). y 는 밑면 */
  cbox(w, h, d, m, o = {}) { this.box(-w / 2, o.y || 0, -d / 2, w, h, d, m, o); }

  /** 원통·원뿔대. (x,z)가 축, y 가 밑면. m: 옆면, o.top: 윗면 재질 */
  cyl(x, y, z, r0, r1, h, seg, m, o = {}) {
    const e = this.m.elements; this.hold(slab(e[2] * x + e[6] * (y + h / 2) + e[10] * z + e[14]), () => this.tube(x, y, z, r0, r1, h, seg, m, o));
  }

  tube(x, y, z, r0, r1, h, seg, m, o) {
    const R = m.reg ? m : this.atlas.mat(m, TAU * Math.max(r0, r1) * 0.64, h);   // 0.64 ≈ 앞에서 보이는 반 바퀴를 화면 폭에 맞춤
    const P = (t, r, yy) => [x + Math.cos(t) * r, yy, z + Math.sin(t) * r];
    for (let i = 0; i < seg; i++) {
      const t0 = (i / seg) * TAU + (o.turn || 0); const t1 = ((i + 1) / seg) * TAU + (o.turn || 0);
      const u0 = R.u0 + ((R.u1 - R.u0) * i) / seg; const u1 = R.u0 + ((R.u1 - R.u0) * (i + 1)) / seg;
      this.quad(P(t1, r0, y), P(t0, r0, y), P(t0, r1, y + h), P(t1, r1, y + h), { u0, u1, v0: R.v0, v1: R.v1 }, o.tint, o.glow || 0);
      const T = o.top === undefined ? m : o.top;
      if (T && r1 > 0.01) {
        const K = T.reg ? T : this.atlas.mat(T, r1 * 2, r1 * 2, 't');
        const uv = (t) => [K.u0 + (K.u1 - K.u0) * (0.5 + 0.48 * Math.cos(t)), K.v0 + (K.v1 - K.v0) * (0.5 - 0.48 * Math.sin(t))];
        this.tri([x, y + h, z], P(t1, r1, y + h), P(t0, r1, y + h), [(K.u0 + K.u1) / 2, (K.v0 + K.v1) / 2], uv(t1), uv(t0), o.topTint || o.tint, o.topGlow ?? (o.glow || 0));
      }
    }
  }

  /** 타원 공 (풍선, 선인장, 물통) */
  ball(x, y, z, rx, ry, rz, tint, o = {}) {
    const e = this.m.elements; this.hold(slab(e[2] * x + e[6] * y + e[10] * z + e[14]), () => this.globe(x, y, z, rx, ry, rz, tint, o));
  }

  globe(x, y, z, rx, ry, rz, tint, o) {
    const nu = o.seg || 12; const nv = o.rows || 8; const W = this.atlas.white; const uv = [(W.u0 + W.u1) / 2, (W.v0 + W.v1) / 2];
    const at = (i, j) => { const t = (i / nu) * TAU; const f = (j / nv) * Math.PI; return [Math.cos(t) * Math.sin(f), Math.cos(f), Math.sin(t) * Math.sin(f)]; };
    const pos = (n) => [x + n[0] * rx, y + n[1] * ry, z + n[2] * rz];
    const nor = (n) => { const v = [n[0] / rx, n[1] / ry, n[2] / rz]; const l = Math.hypot(...v); return v.map((q) => q / l); };
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) {
      const [a, b, c, d] = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)];
      if (j < nv - 1) this.tri(pos(a), pos(c), pos(d), uv, uv, uv, tint, o.glow || 0, o.flat ? null : [nor(a), nor(c), nor(d)]);
      if (j > 0) this.tri(pos(a), pos(b), pos(c), uv, uv, uv, tint, o.glow || 0, o.flat ? null : [nor(a), nor(b), nor(c)]);
    }
  }

  /** 두 점을 잇는 가는 막대 (끈, 스탠드 팔, 전선) */
  rod(a, b, r, m, o = {}) {
    const A = new THREE.Vector3(...a); const B = new THREE.Vector3(...b); const dir = B.clone().sub(A); const len = dir.length();
    const keep = this.m.clone();
    this.m.multiply(new THREE.Matrix4().compose(A, new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize()), new THREE.Vector3(1, 1, 1)));
    this.box(-r, 0, -r, r * 2, len, r * 2, m, o);
    this.m.copy(keep);
  }

  /** 높이 함수로 만든 천 (시신 덮개, 담요). f(u,v) → [x,y,z], tint(u,v) → 색 */
  cloth(nu, nv, f, tint, o = {}) {
    const W = this.atlas.white; const uv = [(W.u0 + W.u1) / 2, (W.v0 + W.v1) / 2];
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) {
      const p = (a, b) => f((i + a) / nu, (j + b) / nv);
      const a = p(0, 1); const b = p(1, 1); const c = p(1, 0); const d = p(0, 0);
      const t = typeof tint === 'function' ? tint((i + 0.5) / nu, (j + 0.5) / nv) : tint;
      if (!t) continue;
      this.tri(a, b, c, uv, uv, uv, t, o.glow || 0); this.tri(a, c, d, uv, uv, uv, t, o.glow || 0);
    }
  }

  /** 부품 하나를 지오메트리로 */
  geometry(name) {
    const o = this.parts.get(name);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(o.p, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(o.n, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(o.u, 2));
    g.setAttribute('color', new THREE.Float32BufferAttribute(o.c, 3));
    g.setAttribute('glow', new THREE.Float32BufferAttribute(o.g, 1));
    g.setAttribute('az', new THREE.Float32BufferAttribute(o.a, 1));
    return g;
  }
}
