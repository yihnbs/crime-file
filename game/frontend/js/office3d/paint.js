// 저해상도 도트 텍스처를 코드로 그려서 한 장(아틀라스)에 모은다.
// 모델의 면마다 그 면 크기에 딱 맞는 텍스처를 받아 간다 → 늘어나거나 뭉개진 텍스처가 없다.
import * as THREE from 'three';

const rgb = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
const css = (a) => `#${a.map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('')}`;
const NIGHT = [18, 21, 44];
const FROST = [232, 238, 255];
/** 밝게(+) / 어둡게(-). 도트 그림처럼 어두운 쪽은 남색으로, 밝은 쪽은 찬 흰색으로 기운다 */
export const shade = (c, t) => {
  const a = rgb(c); const to = t >= 0 ? FROST : NIGHT; const k = Math.abs(t);
  return css(a.map((v, i) => v + (to[i] - v) * k));
};

/** 도트식 밝기 단계: 어두운 쪽은 푸른 보라로, 밝은 쪽은 따뜻한 크림색으로 기운다 */
export const ramp = (c, t) => { const a = rgb(c); const to = t >= 0 ? [255, 246, 222] : [30, 32, 74]; const k = Math.abs(t); return css(a.map((v, i) => v + (to[i] - v) * k)); };

function hash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; }
/** 씨앗이 같으면 늘 같은 난수: 새로고침해도 방이 똑같다 */
export function rng(seed) {
  let a = typeof seed === 'string' ? hash(seed) : seed;
  return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

// ------------------------------------------------------------------ 재질 무늬
const speck = (g, w, h, c, r, p, amt) => { for (let i = 0; i < w * h * p; i++) g.r((r() * w) | 0, (r() * h) | 0, 1, 1, shade(c, r() < 0.5 ? amt : -amt)); };
const PATTERN = {
  plain(g, w, h, c, r) { speck(g, w, h, c, r, 0.05, 0.06); },
  flat() {},
  wood(g, w, h, c, r) {
    const n = Math.max(1, Math.round(h / 3));
    for (let i = 0; i < n * 2; i++) {
      const y = (r() * h) | 0; const x = (r() * w * 0.7) | 0; const l = 3 + ((r() * w * 0.6) | 0);
      g.r(x, y, l, 1, shade(c, r() < 0.65 ? -0.13 : 0.1));
    }
  },
  weave(g, w, h, c, r) {
    for (let y = 0; y < h; y++) for (let x = y & 1; x < w; x += 2) g.r(x, y, 1, 1, shade(c, -0.07));
    speck(g, w, h, c, r, 0.04, 0.1);
  },
  metal(g, w, h, c, r) {
    g.r(0, 0, w, Math.ceil(h * 0.3), shade(c, 0.07));
    for (let i = 0; i < h * 0.25; i++) g.r(0, (r() * h) | 0, w, 1, shade(c, r() < 0.5 ? 0.05 : -0.05));
  },
  leather(g, w, h, c, r) {
    for (let i = 0; i < w * h * 0.03; i++) g.r((r() * w) | 0, (r() * h) | 0, 1 + ((r() * 3) | 0), 1, shade(c, r() < 0.4 ? 0.1 : -0.1));
  },
  card(g, w, h, c, r) {
    for (let y = 1; y < h; y += 3) g.r(0, y, w, 1, shade(c, -0.05));
    speck(g, w, h, c, r, 0.04, 0.09);
  },
  wall(g, w, h, c, r) {
    for (let y = 0; y < h; y++) g.r(0, y, w, 1, shade(c, 0.05 - 0.16 * (y / h)));
    speck(g, w, h, c, r, 0.018, 0.05);
  },
  cloth(g, w, h, c, r) {
    for (let i = 0; i < w * 0.35; i++) { const x = (r() * w) | 0; const y = (r() * h * 0.6) | 0; g.r(x, y, 1, 2 + ((r() * h * 0.5) | 0), shade(c, r() < 0.6 ? -0.12 : 0.1)); }
  },
};

export class Atlas {
  /** rig: 카메라. 각도가 고정이라 면 방향마다 '화면에서 차지하는 픽셀 수'로 텍스처를 그린다 → 텍셀 1개 = 화면 1픽셀, 인물 도트와 크기가 같다 */
  constructor(rig, size = rig.toon ? 4096 : 2048) {
    this.size = size; this.rig = rig;
    const s = rig.ppu * rig.fine; const [ct, st, cp, sp] = [Math.cos(rig.yaw), Math.abs(Math.sin(rig.yaw)), Math.cos(rig.pitch), Math.sin(rig.pitch)];
    const front = [s * ct, s * cp]; const side = [Math.max(s * st, 0.6), s * cp];
    this.density = { f: front, b: front, l: side, r: side, t: [s * Math.hypot(ct, st * sp), s * Math.hypot(st, ct * sp)], u: [1, 1] };
    this.canvas = Object.assign(document.createElement('canvas'), { width: size, height: size });
    this.ctx = this.canvas.getContext('2d', { willReadFrequently: false });
    this.x = 0; this.y = 0; this.row = 0;
    this.cache = new Map();
    this.white = this.art('_white', 4, 4, (g) => g.r(0, 0, 4, 4, '#ffffff'));
  }

  /** 직접 그린 그림 한 칸. paint(g, w, h, rnd) — g.r(x,y,w,h,색), g.ctx, g.ox, g.oy */
  art(key, w, h, paint) {
    const hit = this.cache.get(key);
    if (hit) return hit;
    if (this.x + w + 1 > this.size) { this.x = 0; this.y += this.row + 1; this.row = 0; }
    if (this.y + h + 1 > this.size || w > this.size) throw new Error(`아틀라스가 꽉 찼다: ${key} ${w}×${h}`);
    const { ctx, x: ox, y: oy } = this;
    ctx.save();
    ctx.beginPath(); ctx.rect(ox, oy, w, h); ctx.clip();
    const g = { ctx, ox, oy, w, h, r: (x, y, ww, hh, c) => { ctx.fillStyle = c; ctx.fillRect(ox + Math.round(x), oy + Math.round(y), Math.round(ww), Math.round(hh)); } };
    paint(g, w, h, rng(key));
    ctx.restore();
    this.x += w + 1; this.row = Math.max(this.row, h);
    const e = 0.02; const s = this.size;
    const reg = { reg: true, ox, oy, paint, u0: (ox + e) / s, u1: (ox + w - e) / s, v0: 1 - (oy + h - e) / s, v1: 1 - (oy + e) / s, w, h };
    this.cache.set(key, reg);
    return reg;
  }

  /** 이름이 name 인 그림을 있던 자리에 다시 그린다. 하나라도 있었으면 true */
  redo(name) {
    let any = false;
    for (const [key, { ox, oy, w, h, paint }] of this.cache) {
      if (!key.startsWith(`${name}|`)) continue; const { ctx } = this; any = true;
      ctx.save(); ctx.beginPath(); ctx.rect(ox, oy, w, h); ctx.clip(); ctx.clearRect(ox, oy, w, h);
      paint({ ctx, ox, oy, w, h, r: (x, y, ww, hh, c) => { ctx.fillStyle = c; ctx.fillRect(ox + Math.round(x), oy + Math.round(y), Math.round(ww), Math.round(hh)); } }, w, h, rng(key)); ctx.restore();
    }
    return any;
  }

  /** 월드 크기 W×H 인 면이 화면에서 차지하는 픽셀 */
  size2(W, H, face) { const [a, b] = this.density[face] || this.density.f; return [Math.max(1, Math.round(W * a)), Math.max(1, Math.round(H * b))]; }

  /** 직접 그린 그림(paint.key 필요)을 이 면 크기에 맞춰 */
  face(paint, W, H, face = 'f') { const [w, h] = this.size2(W, H, face); return this.art(`${paint.key}|${w}|${h}`, w, h, paint); }

  /** '#색/무늬' 재질을 이 크기의 면에 맞게 그린다. 윗변은 밝고 아랫변은 어두운 도트식 모서리까지. */
  mat(spec, W, H, face = 'f') {
    if (typeof spec === 'function') return this.face(spec, W, H, face);
    const [w, h] = this.size2(W, H, face);
    const top = face === 't'; if (this.rig.toon) return this.plain(spec, w, h, top);
    return this.art(`${spec}|${w}|${h}|${top ? 't' : 'f'}`, w, h, (g, _w, _h, r) => {
      const [c, pat = 'plain'] = spec.split('/');
      g.r(0, 0, w, h, c);
      PATTERN[pat](g, w, h, c, r);
      if (pat === 'flat' || pat === 'wall' || w < 4 || h < 4) return;
      if (top) { g.r(0, h - 1, w, 1, shade(c, 0.2)); g.r(0, 0, w, 1, shade(c, -0.12)); return; }
      g.r(0, 0, w, 1, shade(c, 0.16));
      g.r(w - 1, 0, 1, h, shade(c, -0.14));
      g.r(0, h - 1, w, 1, shade(c, -0.28));
      if (h > 9) g.r(0, h - 3, w, 2, shade(c, -0.12));
    });
  }

  /** 도트식 면: 자잘한 점 없이 한 색으로 칠하고 모서리 한 줄만. 밝은 쪽은 따뜻하게, 어두운 쪽은 푸르게 */
  plain(spec, w, h, top) {
    return this.art(`toon_${spec}|${w}|${h}|${top ? 't' : 'f'}`, w, h, (g) => {
      const [c, pat = 'plain'] = spec.split('/'); g.r(0, 0, w, h, c); if (pat === 'flat' || w < 4 || h < 4) return;
      if (pat === 'wood') for (let y = 4; y < h - 2; y += 5) { g.r((y * 7) % 11, y, w * 0.4, 1, ramp(c, -0.14)); g.r(w * 0.55 + ((y * 5) % 9), y + 2, w * 0.3, 1, ramp(c, -0.14)); }
      if (pat === 'metal' && !top && h > 7) g.r(0, 2, w, Math.max(1, Math.round(h * 0.16)), ramp(c, 0.16));
      if (top) { g.r(0, h - 1, w, 1, ramp(c, 0.4)); return; }
      g.r(0, 0, w, 1, ramp(c, 0.36)); g.r(w - 1, 0, 1, h, ramp(c, -0.24)); g.r(0, h - 1, w, 1, ramp(c, -0.36));
    });
  }

  texture() {
    const t = new THREE.CanvasTexture(this.canvas);
    t.colorSpace = THREE.SRGBColorSpace;
    t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false;
    return t;
  }
}
