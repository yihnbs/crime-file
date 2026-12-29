// 장소 그리기 (Phaser 2D): 로비, 국밥집, 그리고 2D 로 고른 12층 사무실. 월드 320×180.
// 걷기·부딪힘·순찰·대상 고르기는 js/world.js 가 하고, 여기서는 그 값을 읽어 그리기만 한다.
import { settings } from '../settings.js';
import { PLACES } from '../places.js';
import { Cam2D, hold } from '../cam2d.js';
import { boundsOf, glowImage } from '../glow2d.js';
import { Fade, hidden } from '../lens.js';

const SPRITES = ['det', 'sua', 'boss', 'sunja', 'guard', 'owner', 'kim', 'yeoreum', 'doyun', 'sera', 'mansu'];

const ROW = { down: 0, side: 3, up: 6 };
const sprOf = (k) => ({ file: `spr_${k}_fine.png`, w: 60, h: 85 });   // 캐릭터 시트 한 칸 (design/art_v2/sprites_fine.py)
// 3배: 방 전체(960×540)가 1280×720 화면 가운데 액자처럼 들어온다. 배경 도트는 3픽셀, 인물 도트는 1픽셀이라 안 깨진다
const ZOOM = 3;
const SPR_SCALE = 1 / ZOOM;
const HEAD = 30;                 // 인물 발밑에서 머리 위 안내 글씨까지 (칸)
const px = (v) => Math.round(v * ZOOM) / ZOOM;   // 캔버스 픽셀에 맞춘다
const THIN = 180;                // 물건을 가린 형사가 비쳐 보이기까지 (ms)
const DARK = 0.76;               // 모순 조명: 대상 말고는 전부 이만큼 어두워진다
// 다가가는 구도. at: 대상이 놓일 화면 자리 (아래쪽은 대화창이 덮는다), up: 발밑에서 볼 곳까지 (칸), slack: 방 바깥의 까만 곳을 [옆, 위, 아래] 로 얼마나 봐줄지 (칸), ms: 걸리는 시간
const SHOT = {
  look: { at: [0.5, 0.42], slack: [12, 6, 40], ms: 340 },
  talk: { zoom: 6, up: 14, at: [0.56, 0.38], slack: [36, 6, 40], ms: 320 },
  close: { zoom: 9, up: 20, at: [0.5, 0.4], slack: [36, 6, 40], ms: 260 },
};

// 장소마다 이 씬을 다시 시작한다 (키는 계속 'office'). 지도 데이터는 places.js
/** 바닥에 떨어진 불빛. 가장자리는 도트를 성기게 흩어서 번지게 한다 */
function poolTexture(scene, w = 72, h = 26) {
  if (scene.textures.exists('pool')) return 'pool';
  const t = scene.textures.createCanvas('pool', w, h); const c = t.getContext(); const B = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]; c.fillStyle = '#ffe9c4';
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const d = Math.hypot((x + 0.5) / w * 2 - 1, (y + 0.5) / h * 2 - 1); if ((1 - d) * 2 > (B[(y % 4) * 4 + (x % 4)] + 0.5) / 16) c.fillRect(x, y, 1, 1); }
  t.refresh(); return 'pool';
}

export default class OfficeScene extends Phaser.Scene {
  constructor() { super('office'); }

  init({ world }) { this.world = world; this.placeId = world.id; this.P = world.place; }

  preload() {
    for (const p of Object.values(PLACES)) {
      this.load.image(p.bg, `assets/${p.bg}.png`);
      this.load.image(p.fgKey, `assets/${p.fgKey}.png`);
      for (const [key] of p.decals ?? []) this.load.image(key, `assets/${key}.png`);
    }
    for (const k of SPRITES) {
      const c = sprOf(k);
      this.load.spritesheet(k, `assets/${c.file}`, { frameWidth: c.w, frameHeight: c.h });
    }
  }

  create() {
    this.cam = new Cam2D(this.cameras.main, ZOOM, [320, 180]); this.cam.jump(this.world.me); hold(this, false); this.corpse = null;
    this.add.rectangle(160, 90, 322, 182).setStrokeStyle(1, 0x2e2840).setDepth(3000);   // 액자 테두리
    const P = this.P;
    const K = P.fine ?? 1;           // 배경 그림이 맵 한 칸을 도트 몇 개로 그렸나. 3 이면 인물 도트와 크기가 같다
    this.add.image(0, 0, P.bg).setOrigin(0).setScale(1 / K).setDepth(-1000);
    // 앞 레이어(책상, 계산대 …)는 조각마다 자기 바닥 y 를 깊이로 쓴다.
    // 맨 앞에 두면 키 큰 인물이 책상 앞에 섰을 때 모서리가 몸을 가로질러 '책상을 뚫은' 것처럼 보인다.
    for (const [x, y, w, h, d] of P.fg) this.add.image(0, 0, P.fgKey).setOrigin(0).setScale(1 / K).setCrop(x * K, y * K, w * K, h * K).setDepth(d);
    for (const [key, depth, on] of P.decals ?? []) if (on()) this.add.image(0, 0, key).setOrigin(0).setScale(1 / K).setDepth(depth);      // 이야기가 나아가면 생기는 것 (발자국, 보온병)
    if (this.placeId === 'office') { this.drawBody(); this.ambient(); } else this.ambientPlace();

    this.sprites = this.world.people.map((p) => {
      const s = this.add.sprite(p.x, p.y, p.id).setScale(SPR_SCALE).setOrigin(0.5, 1).setTint(P.tint);
      s.shadow = this.add.ellipse(p.x, p.y - 1, 13, 4.4, 0x000000, 0.32);
      return s;
    });
    // 백수아 머리 위 식은땀 (대표가 가까이 있을 때만)
    this.glow = null; this.thin = new Fade(); this.dark = new Fade(); this.star = null;
    this.pool = this.add.image(0, 0, poolTexture(this)).setDepth(-940).setBlendMode(Phaser.BlendModes.ADD).setAlpha(0);   // 모순 조명이 바닥에 떨어진 자리
    this.sweat = this.add.graphics().setDepth(2000).setVisible(false);
    this.sweat.fillStyle(0x0d0f1e).fillRect(0, 0, 4, 5);
    this.sweat.fillStyle(0x9fd8ff).fillRect(1, 1, 2, 3).fillRect(1, 0, 1, 1);
    this.sweat.fillStyle(0xffffff).fillRect(1, 1, 1, 1);
    this.tweens.add({ targets: this.sweat, alpha: { from: 1, to: 0.35 }, duration: 600, yoyo: true, repeat: -1 });
  }

  /** 살아 있는 배경: 창밖 불빛 깜빡임, LED 점멸, 스탠드 불빛 속 먼지 */
  ambient() {
    // 창밖 건물의 켜진 창 몇 개를 찾아 가끔 끄고 켠다
    const lit = [];
    for (let y = 4; y < 46; y++) {
      for (let x = 4; x < 316; x++) {
        const c = this.textures.getPixel(x, y, 'bg');
        if (c && c.r > 190 && c.g > 140 && c.b < 150) lit.push([x, y]);
      }
    }
    Phaser.Utils.Array.Shuffle(lit);
    for (const [x, y] of lit.slice(0, 14)) {
      const r = this.add.rectangle(x, y, 1, 1, 0x1a1b33).setOrigin(0).setDepth(-900).setAlpha(0);
      this.time.addEvent({
        delay: 1500 + Math.random() * 5000, loop: true,
        callback: () => r.setAlpha(r.alpha ? 0 : 1),
      });
    }
    // 서버실 문 LED, 복사기 LED
    const leds = [[290, 108, 0x5cff9e], [292, 111, 0xff5a5a], [294, 114, 0x5cff9e], [296, 117, 0xffd76e], [27, 66, 0x5cff9e]];
    leds.forEach(([x, y, col], i) => {
      const d = this.add.rectangle(x, y, 1, 1, col).setOrigin(0).setDepth(-900);
      this.tweens.add({ targets: d, alpha: 0.15, duration: 300 + i * 170, yoyo: true, repeat: -1,
        hold: 400 + i * 230, repeatDelay: 700 + i * 310 });
    });
    // 재무팀 스탠드 불빛 속 먼지
    for (let i = 0; i < 7; i++) {
      const m = this.add.rectangle(70 + Math.random() * 20, 96 + Math.random() * 14, 1, 1, 0xffe6a8)
        .setOrigin(0).setDepth(1001).setAlpha(0);
      this.tweens.add({
        targets: m, y: m.y - 6 - Math.random() * 6, x: m.x + (Math.random() * 6 - 3),
        alpha: { from: 0, to: 0.7 }, duration: 2600 + Math.random() * 2000, yoyo: true, repeat: -1,
        delay: Math.random() * 2000, ease: 'Sine.inOut',
      });
    }
  }

  /** 로비·국밥집의 움직이는 것들: 솥 김, TV 깜빡임, 비상구·CCTV 불빛 */
  ambientPlace() {
    const { P } = this;
    if (this.placeId === 'gukbap') {
      for (let i = 0; i < 8; i++) {
        const m = this.add.rectangle(30 + Math.random() * 20, 30, 2, 2, 0xffffff).setOrigin(0).setDepth(-900).setAlpha(0);
        this.tweens.add({ targets: m, y: 12, x: m.x + (Math.random() * 8 - 4), alpha: { from: 0.5, to: 0 },
          duration: 2200 + Math.random() * 1200, repeat: -1, delay: Math.random() * 2400 });
      }
      const tv = this.add.rectangle(178, 10, 29, 17, 0xffffff).setOrigin(0).setDepth(-900).setAlpha(0);
      this.time.addEvent({ delay: 700, loop: true, callback: () => tv.setAlpha(Math.random() < 0.35 ? 0.08 : 0) });
    } else if (P.rain) {
      const K = P.fine ?? 1;
      for (const [x, y, w, h] of P.rain) {                      // 창밖의 비
        for (let i = 0; i < w / 3; i++) {
          const d = this.add.rectangle(x + Math.random() * w, y, 1 / K, K > 1 ? 2.4 : 3, K > 1 ? 0xfffbea : 0x9fc4ec).setOrigin(0).setDepth(-900).setAlpha(K > 1 ? 1 : 0.5);
          this.tweens.add({ targets: d, y: y + h - 3, duration: 380 + Math.random() * 260, repeat: -1, delay: Math.random() * 600, onRepeat: () => { d.x = x + Math.random() * w; } });
        }
      }
      for (const [x, y, w] of P.pulse ?? []) {                  // 심박 모니터를 지나는 점
        const d = this.add.rectangle(x, y, 2 / Math.min(K, 2), 2 / Math.min(K, 2), 0xd9fff0).setOrigin(0).setDepth(99.5); this.tweens.add({ targets: d, x: x + w, duration: 1500, repeat: -1 });
      }
    } else if (this.placeId === 'lobby') {
      const exitL = this.add.rectangle(272, 12, 17, 7, 0x5cff9e).setOrigin(0).setDepth(-900).setAlpha(0);
      this.tweens.add({ targets: exitL, alpha: 0.18, duration: 1400, yoyo: true, repeat: -1 });
      for (const mx of [43, 59]) {
        const scr = this.add.rectangle(mx, 87, 12, 9, 0x8fe0ff).setOrigin(0).setDepth(122).setAlpha(0);
        this.time.addEvent({ delay: 900 + mx * 7, loop: true, callback: () => scr.setAlpha(Math.random() < 0.3 ? 0.25 : 0) });
      }
    }
  }

  drawBody() {
    // 이사실 바닥의 시신 (흰 덮개 + 구두)
    const g = this.corpse = this.add.graphics().setDepth(70);
    g.fillStyle(0x14111c).fillRoundedRect(214, 66, 22, 9, 3);
    g.fillStyle(0xdfe3ee).fillRoundedRect(215, 67, 20, 7, 3);
    g.fillStyle(0xb7bdd0).fillRect(216, 72, 18, 1);
    g.fillStyle(0x2a2630).fillRect(235, 68, 2, 2).fillRect(235, 71, 2, 2);
    g.fillStyle(0xf2d64b).fillRect(213, 76, 26, 1);   // 바닥 표시선
  }

  update(_t, delta) {
    if (this.frozen) return;
    const w = this.world; const dt = Math.min(delta / 1000, 0.1); w.step(dt); this.cam.step(dt, w.me);
    w.people.forEach((p, i) => {
      const s = this.sprites[i]; const x = px(p.x); const y = px(p.y);
      s.setFrame(ROW[p.row] + p.col).setFlipX(p.row === 'side' && p.flip).setPosition(x, y - (p.up ? 1 : 0)).setDepth(p.y);
      s.shadow.setPosition(x, y - 1).setDepth(p.y - 0.5);
    });
    this.sweat.setVisible(w.sweat);
    if (w.sweat) { const s = this.sprites[w.people.indexOf(w.who('sua'))]; this.sweat.setPosition(s.x + s.displayWidth / 2 - 5, s.y - s.displayHeight - 3); }
    if (this.thin.step(dt)) this.sprites.at(-1).setAlpha(1 - 0.72 * this.thin.v);   // 형사는 늘 맨 끝 (world.people)
    if (this.dark.step(dt)) this.dim(this.dark.v);
    this.shine(w.glow);
    w.prompt(this);
  }

  /** 조사할 물건의 테두리를 빛낸다 */
  shine({ id, power }) {
    if (this.glow?.id !== id) { this.glow?.img.destroy(); this.glow?.dots.destroy(); const pair = id && glowImage(this, id, this.P.fine ?? 1); this.glow = pair ? { id, img: pair[0], dots: pair[1] } : null; }
    this.glow?.img.setAlpha(power * 0.8); this.glow?.dots.setAlpha(power * 0.6).setDepth(this.world.me.y + 0.1);   // 형사 몸에 가려진 테두리는 점선으로 비친다
  }

  /** 대상(star)만 남기고 어둡게. k = 0 평소 ~ 1 모순. 대상은 제 색 그대로까지만 밝아진다 */
  dim(k) {
    const f = 1 - DARK * k; const night = [f * (1 - 0.14 * k), f * (1 - 0.1 * k), f]; const at = (c, i) => (c >> (16 - i * 8)) & 255;
    const mix = (c, by) => by.reduce((a, v, i) => (a << 8) | Math.min(255, Math.round(at(c, i) * v)), 0);
    const { tint } = this.P; const full = [0, 1, 2].map((i) => 1 + (255 / at(tint, i) - 1) * k); const star = this.sprites[this.world.people.findIndex((p) => p.id === this.star)];
    for (const o of this.children.list) if (o === this.pool) continue; else if (o.type === 'Image') o.setTint(mix(0xffffff, night)); else if (o.type === 'Sprite') o.setTint(mix(tint, o === star ? full : [f, f, f].map((v) => 1 - (1 - v) * 0.68)));   // 곁에 선 사람은 약하게만
    this.corpse?.setAlpha(f); if (star) this.pool.setPosition(star.x, star.y - 1); this.pool.setAlpha(star ? 0.14 * k : 0);
  }

  /** 대상의 안내 글씨가 놓일 자리 (화면 비율 0~1). 물건은 바로 위에(벽 꼭대기에 붙은 물건은 바로 밑에), 형사 얼굴을 가리게 되면 머리 위로 올라간다 */
  where(t) {
    const me = this.world.me; const b = t.kind === 'spot' ? boundsOf(t.id) : null;
    const x = b ? b.x + b.w / 2 : px(t.x); let y = b ? (b.y > 18 ? b.y - 3 : b.y + b.h + 11) : px(t.y) - (this.world.who(t.id) ? HEAD : 6);
    if (Math.abs(x - me.x) < 32 && y > me.y - HEAD && y - 8 < me.y) y = px(me.y) - HEAD;
    return this.cam.at(x, y);
  }

  floor = (x, y) => this.cam.at(x, y);
  /** 대상이 화면에서 차지한 네모 [x0, y0, x1, y1] (0~1) */
  bounds(t) {
    const n = this.world.who(t.id); const b = t.kind === 'spot' && boundsOf(t.id); if (b) return [...this.cam.at(b.x, b.y), ...this.cam.at(b.x + b.w, b.y + b.h)];
    const { x, y } = n ?? t; return n ? [...this.cam.at(x - 7, y - 28), ...this.cam.at(x + 7, y + 2)] : [...this.cam.at(x - 15, y - 30), ...this.cam.at(x + 15, y + 5)];
  }

  // ---------------------------------------------------------------- main.js · dialog.js · fx.js 가 부르는 것 (js/stage.js 머리말)
  get target() { return this.world.target; }
  face(id) { this.world.face(id); }
  nearbyOf(id) { return this.world.nearbyOf(id); }
  travel(to) { return this.world.travel(to); }
  focus(id, shot = 'look') {
    const s = SHOT[shot]; const p = id === 'me' ? this.world.me : this.world.who(id);
    if (p) return this.cam.focus(() => [p.x, p.y - s.up], s.zoom, s.at, s.slack, s.ms);
    const b = boundsOf(id); if (!b) return Promise.resolve(); const me = this.world.me;
    this.thin.to(hidden([b.x, b.y, b.x + b.w, b.y + b.h], [me.x - 7, me.y - 27, me.x + 7, me.y]) > 0.2 ? 1 : 0, THIN);   // 형사가 물건을 가리고 섰으면 비쳐 보이게
    return this.cam.focus(() => [b.x + b.w / 2, b.y + b.h / 2], 6, s.at, s.slack, s.ms);   // ZOOM 의 정수배라야 인물 도트가 고르다
  }
  release(ms = 320) { this.thin.to(0, THIN); return this.cam.release(ms); }
  freeze(on) { hold(this, on); }
  light(name, id) {
    const on = name === 'shock'; const ms = on ? 180 : 320; if (on) this.star = id; this.dark.to(on ? 1 : 0, ms);
    return new Promise((r) => { setTimeout(r, ms); });
  }
  shake(power = 1, ms = 340) {
    this.cam.shake(16 * power * settings.get('shake'), ms);
    return new Promise((r) => { setTimeout(r, ms); });
  }
}
