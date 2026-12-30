import { BUST, FACE } from '../busts.js';
import { Cam2D, hold } from '../cam2d.js';
import { Fade } from '../lens.js';
import { settings } from '../settings.js';

export { BUST };
// 심문실 (형사 1인칭). 640×360 좌표로 그리고 1280×720 화면에 2배로 보여 준다.
// 천장 등 하나, 핀 조명 아래 용의자, 앞쪽에 형사의 책상. 표정은 bust_<id>.png 4프레임.

// design/art_v2/sprites_ai.py convert_bust 결과 크기 (assets/bust_meta.json 과 같다)
// 감정 → 표정 프레임 (0 보통, 1 불안, 2 식은땀, 3 화남·당황)

const W = 640;
const H = 360;
const TABLE_Y = 236;                     // 테이블 윗면 (용의자 가슴이 여기서 잘린다)
const PROP_DY = -64;                     // 소품을 대화창 위로 올린다 (화면 아래 1/4은 대화창이 덮는다)
const LAMP = { x: 320, y: 22 };
// 다가가는 구도. 형사 1인칭이라 용의자가 말할 때는 얼굴로 몸을 기울이고, 형사가 말할 때는 물러나 앉는다. up: 책상에서 볼 곳까지
const SHOT = {
  talk: { zoom: 3, up: 104, at: [0.5, 0.38], ms: 320 },
  close: { zoom: 4, up: 112, at: [0.5, 0.45], ms: 260 },
};

export default class InterroScene extends Phaser.Scene {
  constructor() { super('interro'); }

  init(data) { this.npc = data.npc; this.desk = data.desk ?? {}; }

  preload() {
    const [fw, fh] = BUST[this.npc];
    this.load.spritesheet(`bust_${this.npc}`, `assets/bust_${this.npc}.png`, { frameWidth: fw, frameHeight: fh });
  }

  create() {
    this.cam = new Cam2D(this.cameras.main, 2, [W, H]); this.dark = new Fade(); hold(this, false);
    this.cameras.main.setBackgroundColor('#07070d');
    this.room();
    this.chair();
    this.suspect = this.add.sprite(W / 2, TABLE_Y + 4, `bust_${this.npc}`, 0).setOrigin(0.5, 1).setDepth(10);
    this.lamp();
    this.table();
    this.vignette();
    // 모순 조명: 벽과 의자, 책상이 꺼지고 얼굴만 남는다
    this.shades = [this.add.rectangle(W / 2, H / 2, W, H, 0x020207).setDepth(6), this.add.rectangle(W / 2, (TABLE_Y + H) / 2, W, H - TABLE_Y, 0x020207).setDepth(40)].map((r) => r.setAlpha(0));
    // 숨쉬기: 2초마다 1px
    this.time.addEvent({ delay: 1100, loop: true, callback: () => { this.suspect.y = TABLE_Y + 4 + (this.suspect.y === TABLE_Y + 4 ? 1 : 0); } });
  }

  // ---------------------------------------------------------------- 방
  room() {
    const g = this.add.graphics().setDepth(0);
    g.fillStyle(0x12121d).fillRect(0, 0, W, TABLE_Y);
    // 흡음 패널 이음새
    for (let x = 40; x < W; x += 80) g.fillStyle(0x0d0d16).fillRect(x, 0, 2, TABLE_Y);
    for (let y = 60; y < TABLE_Y; y += 70) g.fillStyle(0x0f0f19).fillRect(0, y, W, 1);
    // 걸레받이
    g.fillStyle(0x0a0a12).fillRect(0, TABLE_Y - 14, W, 14);
    // 왼쪽 매직미러: 어두운 유리 + 희미한 반사
    g.fillStyle(0x05070d).fillRect(28, 70, 150, 110);
    g.fillStyle(0x1b2233).fillRect(32, 74, 142, 102);
    g.fillStyle(0x0b0f19).fillRect(34, 76, 138, 98);
    g.lineStyle(1, 0x2a3550, 0.5);
    for (let i = 0; i < 3; i++) g.lineBetween(46 + i * 18, 170, 86 + i * 18, 80);
    // 거울 뒤에서 누가 보고 있을지도: 아주 가끔 깜빡이는 빨간 점
    const eye = this.add.rectangle(160, 84, 2, 2, 0xff4444).setDepth(1).setAlpha(0);
    this.time.addEvent({ delay: 7000, loop: true, callback: () => this.tweens.add({ targets: eye, alpha: 0.5, yoyo: true, duration: 300 }) });
    // 오른쪽 벽 시계
    g.fillStyle(0x0a0a12).fillCircle(560, 90, 17);
    g.fillStyle(0x2a2a38).fillCircle(560, 90, 15);
    g.fillStyle(0xcfd2dc).fillCircle(560, 90, 13);
    const [hh, mm] = this.desk.clock ?? [3, 0]; const hand = (turn, len) => { const a = turn * Math.PI * 2; g.lineBetween(560, 90, Math.round(560 + Math.sin(a) * len), Math.round(90 - Math.cos(a) * len)); };
    g.lineStyle(2, 0x1a1622); if (this.desk.clock) { hand(((hh % 12) + mm / 60) / 12, 7); hand(mm / 60, 11); } else g.lineBetween(560, 90, 560, 80).lineBetween(560, 90, 567, 93);
    // 천장 등 줄 + 갓
    g.fillStyle(0x1e1e28).fillRect(LAMP.x - 1, 0, 2, LAMP.y - 10);
    g.fillStyle(0x2b2b36).fillTriangle(LAMP.x - 26, LAMP.y + 4, LAMP.x + 26, LAMP.y + 4, LAMP.x, LAMP.y - 12);
    g.fillStyle(0x3a3a46).fillRect(LAMP.x - 26, LAMP.y + 2, 52, 3);
    this.bulb = this.add.ellipse(LAMP.x, LAMP.y + 6, 18, 6, 0xfff3c8).setDepth(2);
  }

  chair() {
    // 용의자 의자 등받이 (어깨 뒤로 살짝 보인다)
    const g = this.add.graphics().setDepth(5);
    g.fillStyle(0x0b0b12).fillRoundedRect(W / 2 - 92, TABLE_Y - 150, 184, 160, 10);
    g.fillStyle(0x1a1a24).fillRoundedRect(W / 2 - 88, TABLE_Y - 146, 176, 152, 8);
  }

  lamp() {
    // 핀 조명: 바깥 원뿔 → 안쪽 원뿔, 더하기 혼합
    const cone = this.add.graphics().setDepth(20).setBlendMode(Phaser.BlendModes.ADD);
    const layers = [[0.05, 210], [0.05, 150], [0.06, 100]];
    for (const [a, half] of layers) {
      cone.fillStyle(0xfff0c0, a);
      cone.fillTriangle(LAMP.x - 20, LAMP.y + 5, LAMP.x + 20, LAMP.y + 5, LAMP.x - half, TABLE_Y + 20);
      cone.fillTriangle(LAMP.x + 20, LAMP.y + 5, LAMP.x - half, TABLE_Y + 20, LAMP.x + half, TABLE_Y + 20);
    }
    this.cone = cone;
    // 조명 밖은 더 어둡게 (양옆)
    const dark = this.add.graphics().setDepth(19);
    dark.fillStyle(0x000000, 0.45);
    dark.fillTriangle(0, 0, LAMP.x - 40, 0, 0, TABLE_Y + 40);
    dark.fillTriangle(W, 0, LAMP.x + 40, 0, W, TABLE_Y + 40);
    // 깜빡임
    this.time.addEvent({
      delay: 4200, loop: true,
      callback: () => {
        if (Math.random() < 0.5 || this.dark.goal) return;                 // 모순 조명과 겹치지 않게
        this.tweens.add({ targets: [cone, this.bulb], alpha: 0.35, duration: 60, yoyo: true, repeat: Phaser.Math.Between(1, 3) });
      },
    });
    // 빛 속 먼지
    for (let i = 0; i < 18; i++) {
      const y = Phaser.Math.Between(60, TABLE_Y);
      const spread = ((y - LAMP.y) / (TABLE_Y - LAMP.y)) * 120;
      const m = this.add.rectangle(LAMP.x + Phaser.Math.Between(-spread, spread), y, 1, 1, 0xfff6d8).setDepth(21).setAlpha(0);
      this.tweens.add({
        targets: m, y: y - Phaser.Math.Between(10, 30), x: m.x + Phaser.Math.Between(-8, 8),
        alpha: { from: 0, to: 0.6 }, duration: Phaser.Math.Between(2600, 5200), yoyo: true, repeat: -1,
        delay: Phaser.Math.Between(0, 3000), ease: 'Sine.inOut',
      });
    }
  }

  table() {
    const g = this.add.graphics().setDepth(30);
    // 윗면 (원근: 앞으로 넓어진다)
    g.fillStyle(0x24211e).fillPoints([{ x: 50, y: TABLE_Y }, { x: W - 50, y: TABLE_Y }, { x: W, y: H }, { x: 0, y: H }], true);
    g.fillStyle(0x3a342d).fillRect(50, TABLE_Y, W - 100, 3);
    // 조명이 떨어진 자리
    const pool = this.add.ellipse(W / 2, TABLE_Y + 34, 300, 46, 0xfff0c0, 0.1).setDepth(31).setBlendMode(Phaser.BlendModes.ADD);
    this.pool = pool;
    // 서류철 (형사 쪽)
    const pg = this.add.graphics().setDepth(30).setY(PROP_DY);
    pg.fillStyle(0x0e0c0a, 0.6).fillRect(128, 312, 130, 50);
    pg.fillStyle(0xc9a76b).fillRect(124, 306, 130, 50);
    pg.fillStyle(0xe9dcc0).fillRect(132, 300, 118, 8);
    pg.fillStyle(0xb38f55).fillRect(124, 306, 130, 3);
    pg.fillStyle(0xd9553f).fillRect(230, 312, 16, 6);                  // 빨간 '기밀' 딱지
    // 사진 한 장
    pg.fillStyle(0xf2f2f2).fillRect(282, 318, 44, 34);
    pg.fillStyle(0x3c4458).fillRect(286, 322, 36, 24);
    pg.fillStyle(0x8a93a8).fillRect(290, 334, 14, 8);
    // 녹음기
    pg.fillStyle(0x0e0e12).fillRect(430, 300, 70, 30);
    pg.fillStyle(0x23232b).fillRect(434, 304, 62, 14);
    pg.fillStyle(0x3b3b45).fillRect(440, 322, 10, 4).fillRect(454, 322, 10, 4).fillRect(468, 322, 10, 4);
    this.rec = this.add.rectangle(488, 311 + PROP_DY, 4, 4, 0xff3b3b).setDepth(32);
    this.tweens.add({ targets: this.rec, alpha: 0.2, duration: 700, yoyo: true, repeat: -1 });
    // 종이컵 커피
    pg.fillStyle(0x0e0c0a, 0.5).fillEllipse(560, 312, 34, 10);
    pg.fillStyle(0xeee6d6).fillRect(546, 280, 28, 30);
    pg.fillStyle(0xd8cdb8).fillRect(546, 280, 28, 4);
    pg.fillStyle(0x4a2e1c).fillEllipse(560, 281, 24, 5);
    // 형사가 꺼내 놓은 캔커피
    for (let i = 0; i < (this.desk.cans ?? 0); i++) {
      const x = 338 + i * 19; const y = 286 + i * 3;
      pg.fillStyle(0x0e0c0a, 0.5).fillEllipse(x + 7, y + 25, 20, 6);
      pg.fillStyle(0x7a4a2a).fillRect(x, y, 14, 24); pg.fillStyle(0x9c6a42).fillRect(x + 2, y, 3, 24); pg.fillStyle(0x5a3420).fillRect(x + 11, y, 3, 24);
      pg.fillStyle(0xe9dcc0).fillRect(x, y + 8, 14, 8); pg.fillStyle(0xc9b994).fillRect(x + 11, y + 8, 3, 8); pg.fillStyle(0x7a4a2a).fillRect(x + 4, y + 10, 5, 4);
      pg.fillStyle(0xcfd2dc).fillRect(x + 1, y - 2, 12, 3); pg.fillStyle(0x8a90a4).fillRect(x + 5, y - 2, 4, 1); pg.fillStyle(0x9aa0b4).fillRect(x + 1, y + 23, 12, 2);
    }
    // 김
    for (let i = 0; i < 3; i++) {
      const s = this.add.rectangle(556 + i * 4, 272 + PROP_DY, 1, 3, 0xffffff, 0.35).setDepth(33);
      this.tweens.add({ targets: s, y: 252 + PROP_DY, alpha: 0, duration: 1800, repeat: -1, delay: i * 600 });
    }
  }

  vignette() {
    const key = 'vignette';
    if (!this.textures.exists(key)) {
      const t = this.textures.createCanvas(key, W, H);
      const ctx = t.getContext();
      const grd = ctx.createRadialGradient(W / 2, H * 0.45, 90, W / 2, H * 0.5, 420);
      grd.addColorStop(0, 'rgba(0,0,0,0)');
      grd.addColorStop(1, 'rgba(0,0,0,0.85)');
      ctx.fillStyle = grd;
      ctx.fillRect(0, 0, W, H);
      t.refresh();
    }
    this.add.image(0, 0, key).setOrigin(0).setDepth(50);
  }

  update(_t, delta) {
    if (this.frozen) return; const dt = Math.min(delta / 1000, 0.1); this.cam.step(dt); if (!this.dark.step(dt)) return;
    const k = this.dark.v; this.shades[0].setAlpha(0.74 * k); this.shades[1].setAlpha(0.55 * k);
    const out = this.dark.goal === 1 && k < 0.5;                                 // 켜질 때는 등이 한 번 꺼졌다가 들어온다
    this.suspect.setTint(out ? 0x3a3a48 : 0xffffff); this.cone.setVisible(!out).setAlpha(1 - 0.6 * k); this.bulb.setVisible(!out).setAlpha(1);   // 켜져도 얼굴이 하얗게 뜨지 않게 약하게
  }

  // ---------------------------------------------------------------- 대화가 부르는 것 (js/stage.js 머리말)
  focus(id, shot = 'talk') {
    const s = SHOT[shot]; if (id !== this.npc) return id === 'me' ? this.release() : Promise.resolve();
    return this.cam.focus(() => [W / 2, TABLE_Y + 4 - s.up], s.zoom, s.at, [0, 0, 60], s.ms);
  }
  release(ms = 320) { return this.cam.release(ms); }
  freeze(on) { hold(this, on); }
  light(name) {
    const on = name === 'shock'; const ms = on ? 180 : 320; if (on) this.setEmotion('shocked'); this.tweens.killTweensOf([this.cone, this.bulb]); this.dark.to(on ? 1 : 0, ms);
    return new Promise((r) => { setTimeout(r, ms); });
  }
  shake(power = 1, ms = 340) {
    this.cam.shake(16 * power * settings.get('shake'), ms);
    return new Promise((r) => { setTimeout(r, ms); });
  }

  setEmotion(emotion) {
    const f = FACE[emotion] ?? 0;
    if (this.suspect.frame.name !== f) {
      this.suspect.setFrame(f);
      // 표정이 바뀔 때 몸이 움찔
      this.tweens.add({ targets: this.suspect, x: W / 2 + (f ? 2 : 0), duration: 60, yoyo: true });
    }
  }
}
