// 살아 있는 배경: 창밖 불빛·LED 깜빡임, 불빛 속 먼지, 솥의 김, 창의 빗줄기, 백수아의 식은땀.
// 1초에 8번만 움직인다 → 도트 애니메이션처럼 보이고, 가만히 서 있을 때는 화면을 거의 다시 그리지 않아도 된다.
// 방마다 다른 것(어디에 먼지가 뜨는지, 무엇이 어떤 박자로 깜빡이는지)은 rooms.js 의 그 방 칸에서 받는다.
import * as THREE from 'three';
import { slide, TALL, WIDE } from './actors.js';
import { CAST_LAYER, FINE } from './pixel.js';
import { slab } from './kit.js';

const RATE = 8;
/** 번호와 몇 번째 박자인지로 정해지는 난수 0~1 */
export const dice = (a, b) => { const v = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return v - Math.floor(v); };
/** 몇 장짜리 그림을 차례로 넘긴다: 부품 'blink:<이름><번호>' 중에서 지금 차례인 장만 보인다. fps: 1초에 몇 장 */
export const flip = (frames, fps = RATE) => (t, i) => Math.floor(t * fps + 1e-6) % frames === i % frames;
const RHYTHM = {
  window: (t, i) => dice(i, Math.floor(t / (3 + dice(i, 1) * 7) + dice(i, 2))) < 0.6,   // 몇 초에 한 번 켜졌다 꺼졌다
  tower: (t, i) => (t + i * 0.37) % 2 < 1.1,                                            // 옥상 항공등
  ready: (t, i) => (t + i * 1.3) % 3.2 > 0.25,                                          // 대기 중인 기계: 켜져 있다가 잠깐 꺼진다
  disk: (t, i) => dice(i, Math.floor(t * RATE)) < 0.72,                                 // 컴퓨터: 불규칙하게 파르르
};

const DROP = ['...k...', '..kbk..', '..kbk..', '.kbbbk.', 'kbwbbbk', 'kbwbbbk', 'kbbbbbk', '.kbbbk.', '..kkk..'];
const INK = { k: '#0d0f1e', b: '#7cc4f5', w: '#e9f8ff' };

export class Alive {
  /**
   * skew: 재질이 시야를 따라 밀리게 한다, keepMask: 알파를 지우지 않는 섞기 (둘 다 diorama.js)
   * dust: 떠다니는 점 [개수, 색, 처음 자리를 주는 함수(r) → [x, 높이, z], {size 점 크기, life [가장 짧게, 더해지는 폭] 초, drift 옆으로 흐르는 폭, rise [가장 적게, 더해지는 폭] 떠오르는 높이, power 밝기}]
   * rhythm: 이 방에만 있는 깜빡임 박자 {이름: (t, 번호) => 켜졌나}
   * tick: 박자마다 부르는 함수 (t, 조명들) → 그림이 달라졌으면 true (TV 불빛처럼 세기가 바뀌는 등)
   */
  constructor({ scene, rig, parts, lights, skew, keepMask, dust = [], rhythm = {}, tick = null }) {
    this.rig = rig; this.beat = -1; this.time = 0; this.lights = lights; this.tick = tick;
    this.blinks = Object.entries(parts).filter(([n]) => n.startsWith('blink:')).map(([n, mesh]) => { const [, kind, i] = /^blink:([a-z]+)(\d+)$/.exec(n); return { mesh, on: rhythm[kind] || RHYTHM[kind], i: +i }; });
    let seed = 1; const r = () => dice(seed++, 7);
    this.motes = dust.flatMap(([n, color, at, o = {}]) => Array.from({ length: n }, () => ({ at: at(r), c: new THREE.Color(color), life: (o.life?.[0] ?? 3) + r() * (o.life?.[1] ?? 4), phase: r() * 7, drift: (r() - 0.5) * (o.drift ?? 9), rise: (o.rise?.[0] ?? 4) + r() * (o.rise?.[1] ?? 6), size: o.size ?? 1, power: o.power ?? 0.5 })));
    // 점 크기가 같은 것끼리 한 덩어리로 그린다
    this.clouds = [...new Set(this.motes.map((m) => m.size))].map((size) => {
      const list = this.motes.filter((m) => m.size === size); const g = new THREE.BufferGeometry(); const N = list.length;
      for (const [k, n] of [['position', 3], ['color', 3], ['az', 1]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(N * n), n));
      list.forEach((m, i) => { g.attributes.az.array[i] = slab(m.at[2]); });
      const pts = new THREE.Points(g, skew(new THREE.PointsMaterial({ size, sizeAttenuation: false, vertexColors: true, ...keepMask(true) }))); pts.frustumCulled = false; pts.renderOrder = 6; scene.add(pts);
      return { list, g };
    });
    // 식은땀 한 방울. 인물 층에 그린다
    const cv = Object.assign(document.createElement('canvas'), { width: 7, height: 9 }); const c = cv.getContext('2d');
    DROP.forEach((row, y) => [...row].forEach((ch, x) => { if (INK[ch]) { c.fillStyle = INK[ch]; c.fillRect(x, y, 1, 1); } }));
    const map = new THREE.CanvasTexture(cv); map.colorSpace = THREE.SRGBColorSpace; map.magFilter = map.minFilter = THREE.NearestFilter; map.generateMipmaps = false;
    this.shift = { value: 0 }; const ink = new THREE.MeshBasicMaterial({ map, alphaTest: 0.5 }); ink.onBeforeCompile = (s) => slide(s, this.shift);   // 빛을 받지 않는다: 달빛 아래서 하얗게 날아가지 않게
    const drop = this.drop = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0), ink);
    drop.scale.set(7 / rig.ppu, 9 / rig.ppu / Math.cos(rig.pitch), 1); drop.rotation.y = rig.yaw; drop.frustumCulled = false; drop.visible = false; drop.name = 'sweat'; drop.layers.set(CAST_LAYER); scene.add(drop);
  }

  /** sweat: 식은땀을 흘리는 사람(js/world.js 의 사람) 또는 null. 그림이 달라졌으면 true */
  step(dt, sweat) {
    this.time += dt; const beat = Math.floor(this.time * RATE); if (beat === this.beat) return false;
    this.beat = beat; const t = beat / RATE; let changed = !!sweat || this.drop.visible;
    for (const b of this.blinks) { const on = b.on(t, b.i); if (on !== b.mesh.visible) { b.mesh.visible = on; changed = true; } }
    if (beat % 2 === 0 && this.motes.length) { this.float(t); changed = true; }
    if (this.tick?.(t, this.lights)) changed = true;
    this.drip(t, sweat);
    return changed;
  }

  float(t) {
    for (const { list, g } of this.clouds) {
      const { position: p, color: c } = g.attributes;
      list.forEach((m, i) => {
        const k = ((t + m.phase) / m.life) % 1; const a = Math.sin(k * Math.PI) ** 2 * m.power;
        p.setXYZ(i, m.at[0] + m.drift * (k - 0.5), m.at[1] + m.rise * k, m.at[2]); c.setXYZ(i, m.c.r * a, m.c.g * a, m.c.b * a);
      });
      p.needsUpdate = c.needsUpdate = true;
    }
  }

  /** 관자놀이에서 맺혀 두 칸 흘러내리고 사라진다 */
  drip(t, who) {
    const f = Math.floor(t / 0.25) % 5; this.drop.visible = !!who && f < 4; if (!who) return;
    const { rig, drop } = this; rig.snap(who.x + (WIDE * 0.36) / rig.ppu, 0, who.y + 0.2, drop.position, FINE);
    drop.position.y += (Math.round(TALL * 0.74) - Math.min(f, 2)) / rig.ppu / Math.cos(rig.pitch); this.shift.value = rig.shift(who.y);
  }
}
