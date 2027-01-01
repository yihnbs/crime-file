// 효과음과 배경음을 Web Audio로 합성한다. 외부 음원 파일 없음.
// 소리 길: 말소리 → voice → 효과음 fx, 배경음 bg (저마다 설정의 음량) → master (전체 음량) → 스피커
import * as music from './music.js';
import { settings } from './settings.js';
let ctx = null;
let master = null;
let fx = null;
let hiss = null;          // 1초짜리 잡음. 효과음마다 아무 데나 잘라 쓴다
let mouth = null;         // 말소리가 지나가는 길. 날카로운 배음을 깎는다
let lineSrc = null;
let lineGain = null;
let rainGain = null;
let low = null;           // 배경음만 잠깐 낮추는 손잡이 (duck)
let rainTone = null;      // 빗소리가 지나가는 길. 방 안에서는 먹먹하게 깎는다
let rainK = 0;            // 지금 빗소리 크기
let pinned = 0;           // 마지막 압정 소리. 카드 여럿이 한꺼번에 꽂히면 한 번만 낸다 (겹치면 소리가 깨진다)
let shot = null;          // 지금 나는 긴 소리 하나 (cue)

const LOUD = 0.5;         // 전체 음량이 끝까지일 때 master 의 크기
/** 다른 창이나 탭을 보는 동안에는 소리를 멈춘다 (설정에서 끌 수 있다) */
const away = () => { if (!ctx) return; if (document.hidden && settings.get('quiet')) ctx.suspend(); else ctx.resume(); };
document.addEventListener('visibilitychange', away); settings.on('quiet', away);
/** 브라우저가 소리를 멈춰 놓는 때가 있다 (스피커가 바뀜, 컴퓨터가 잠듦). 누를 때마다 살펴서 도로 켠다. 켜졌다는데 시계가 안 가면 껐다 켠다 */
let beat = [0, -1];       // [살펴본 때, 그때 소리의 시계]
function wake() {
  if (!ctx || (document.hidden && settings.get('quiet'))) return; const now = performance.now();
  if (ctx.state !== 'running') ctx.resume(); else if (now - beat[0] < 1000) return; else if (ctx.currentTime === beat[1]) ctx.suspend().then(away);
  beat = [now, ctx.currentTime];
}
for (const t of ['keydown', 'pointerdown', 'focus']) window.addEventListener(t, wake, true);

export function unlock() {
  if (ctx) return;
  ctx = new AudioContext(); ctx.addEventListener('statechange', () => { if (ctx.state !== 'running') wake(); });
  master = new GainNode(ctx, { gain: LOUD * settings.get('volume') }); master.connect(ctx.destination);
  settings.on('volume', (v) => { master.gain.cancelScheduledValues(ctx.currentTime); master.gain.setTargetAtTime(LOUD * v, ctx.currentTime, 0.02); });
  const bus = (name, to = master) => {
    const g = new GainNode(ctx, { gain: settings.get(name) }); g.connect(to);
    settings.on(name, (v) => g.gain.setTargetAtTime(v, ctx.currentTime, 0.02)); return g;
  };
  fx = bus('sfx');
  low = new GainNode(ctx, { gain: 1 }); low.connect(master); music.attach(ctx, bus('bgm', low));
  mouth = new BiquadFilterNode(ctx, { type: 'lowpass', frequency: 1500 }); mouth.connect(bus('voice', fx));
  hiss = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
  const d = hiss.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
}

function tone(freq, start, dur, { type = 'sine', gain = 0.2, to = fx, attack = 0.005, slide = null } = {}) {
  if (!ctx) return;
  const t = ctx.currentTime + start;
  const o = ctx.createOscillator();
  const g = ctx.createGain();
  o.type = type;
  o.frequency.setValueAtTime(freq, t);
  if (slide) o.frequency.exponentialRampToValueAtTime(slide, t + dur);
  g.gain.setValueAtTime(0, t);
  g.gain.linearRampToValueAtTime(gain, t + attack);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g).connect(to);
  o.start(t);
  o.stop(t + dur + 0.05);
}

/** 짧은 잡음. f = 거르는 높이, type = 거르는 방식 (lowpass 둔탁 · highpass 날카롭게 · bandpass 그 언저리만) */
function noise(start, dur, gain = 0.2, f = 1200, { type = 'lowpass', q = 1, to = fx } = {}) {
  if (!ctx) return;
  const t = ctx.currentTime + start;
  const s = new AudioBufferSourceNode(ctx, { buffer: hiss, loop: true });
  const g = new GainNode(ctx); g.gain.setValueAtTime(gain, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  s.connect(new BiquadFilterNode(ctx, { type, frequency: f, Q: q })).connect(g).connect(to);
  s.start(t, Math.random()); s.stop(t + dur + 0.02);
}

/** 멀리서 나는 소리가 지나갈 길. near 0~1 (1 = 바로 옆), side -1 왼쪽 ~ 1 오른쪽. 멀수록 작고 먹먹하다 */
function afar(near, side) {
  const g = new GainNode(ctx, { gain: near });
  g.connect(new BiquadFilterNode(ctx, { type: 'lowpass', frequency: 1200 + 9000 * near })).connect(new StereoPannerNode(ctx, { pan: side * 0.7 })).connect(fx);
  return g;
}

/** 몇 초씩 가는 소리가 지나갈 길. 앞의 것은 여기서 끊는다. 빨리 넘기거나 장면이 바뀌어도 겹치지 않는다 */
function cue(gain = 1) { sfx.still(); shot = new GainNode(ctx, { gain }); shot.connect(fx); return shot; }
/** 두꺼운 것 너머로: 높은 소리를 깎는다 */
function behind(to, f) { const l = new BiquadFilterNode(ctx, { type: 'lowpass', frequency: f, Q: 0.5 }); l.connect(to); return l; }
/** 땅 밑에서 한 번. 흙이 먹어서 '툭' 은 없고 몸통만 남는다 */
function thud(t, to, k = 1) { noise(t, 0.13, 1.5 * k, 260, { to }); tone(176, t, 0.17, { gain: 0.55 * k, slide: 112, attack: 0.012, to }); tone(82, t, 0.24, { gain: 0.28 * k, slide: 54, attack: 0.012, to }); noise(t + 0.11, 0.16, 0.35 * k, 170, { to }); }

/** 다 들릴 때까지 글을 안 띄우는 소리 (ms). 대본의 줄에는 sfx 이름만 적으면 된다 (ui/dialog.js 의 tale) */
export const HOLD = { knock_under: 1900, knock_under_ear: 2700, knock_mine: 3800 };

/** 부풀었다 가라앉는 바람. 거르는 높이는 f0 → f1, 가장 큰 때는 peak (0~1) */
function air(start, dur, v, f0, f1, { q = 0.6, type = 'bandpass', peak = 0.45, to = fx } = {}) {
  const t = ctx.currentTime + start; const n = Math.max(12, Math.round(dur * 60));
  const g = new GainNode(ctx, { gain: 0 }); const f = new BiquadFilterNode(ctx, { type, Q: q }); const s = new AudioBufferSourceNode(ctx, { buffer: hiss, loop: true });
  g.gain.setValueCurveAtTime(Float32Array.from({ length: n }, (_, i) => { const k = i / (n - 1); return v * (k < peak ? (k / peak) ** 1.6 : ((1 - k) / (1 - peak)) ** 1.8); }), t, dur);
  f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + dur); s.connect(f).connect(g).connect(to); s.start(t, Math.random()); s.stop(t + dur + 0.03);
}
const boom = (t, k, to) => { tone(62, t, 2.6, { gain: 0.6 * k, slide: 29, to }); tone(93, t, 1.6, { type: 'triangle', gain: 0.2 * k, slide: 44, to }); noise(t, 0.6, 0.6 * k, 160, { to }); };
const lamp = (t, to) => { noise(t, 0.012, 0.5, 3200, { type: 'highpass', to }); tone(420, t, 0.03, { type: 'triangle', gain: 0.14, slide: 260, to }); noise(t + 0.035, 0.01, 0.25, 2200, { type: 'highpass', to }); };
const buzz = (t, dur, to) => { for (const f of [118, 236, 354]) tone(f, t, dur, { type: 'sawtooth', gain: 0.05, to }); };

export const sfx = {
  /** 첫 화면: 손전등으로 어두운 방을 훑는 7초 반 (js/ui/home.js 의 TORCH 와 때를 맞춘다). still() 로 끊는다 */
  torch() {
    if (!ctx) return; const to = cue(0.9);
    air(0, 7, 0.09, 240, 240, { type: 'lowpass', peak: 0.3, to }); tone(43, 0, 4.1, { type: 'triangle', gain: 0.12, attack: 3.2, to }); tone(43.4, 0, 4.1, { type: 'triangle', gain: 0.12, attack: 3.2, to });
    for (const t of [1.1, 1.42, 2.05, 2.38, 2.95, 3.2]) { noise(t, 0.07, 0.42, 300, { to }); noise(t + 0.012, 0.03, 0.1, 1700, { type: 'bandpass', to }); noise(t + 0.11, 0.06, 0.13, 420, { to }); }     // 발소리
    lamp(0.45, to); buzz(3.62, 0.06, to); buzz(3.74, 0.06, to); lamp(3.86, to); lamp(4.2, to); for (const f of [311, 330, 466]) tone(f, 4.2, 1.1, { type: 'sawtooth', gain: 0.09, slide: f * 0.97, to }); boom(4.2, 0.6, to);
    for (const t of [4.8, 5.6, 6.3]) { tone(66, t, 0.16, { gain: 0.6, slide: 38, to }); tone(58, t + 0.2, 0.2, { gain: 0.42, slide: 34, to }); }
    buzz(6.85, 0.1, to); buzz(7.05, 0.1, to); lamp(7.27, to); boom(7.27, 0.9, to);
  },
  /** 뉴스 속보: 쿵 하고 빠른 신호음이 올라간다 */
  alert() { if (!ctx) return; boom(0.05, 0.6, fx); [[392, 0.05], [392, 0.2], [392, 0.35], [523, 0.5], [659, 0.65], [784, 0.8]].forEach(([f, t], i) => { const d = i === 5 ? 0.9 : 0.12; tone(f, t, d, { type: 'square', gain: 0.05 }); tone(f / 2, t, d, { type: 'sawtooth', gain: 0.06 }); }); },
  /** 도장: 휙 날아와서 쾅 */
  stamp() { if (!ctx) return; air(0, 0.16, 0.5, 300, 1500, { peak: 0.85 }); noise(0.12, 0.03, 0.9, 1200); noise(0.12, 0.2, 0.9, 210); tone(88, 0.12, 0.45, { type: 'sine', gain: 0.75, slide: 34 }); boom(0.12, 0.45, fx); },
  /** 멀리서 치는 천둥. 번개보다 조금 늦게 온다 */
  thunder(k = 1) { if (!ctx) return; const to = cue(k); noise(0.35, 0.09, 0.35, 1800, { to }); air(0.38, 2.6, 0.9, 420, 60, { type: 'lowpass', q: 0.4, peak: 0.08, to }); tone(46, 0.4, 2.2, { gain: 0.4, slide: 26, to }); },
  type() { tone(880 + Math.random() * 120, 0, 0.03, { type: 'square', gain: 0.025 }); },
  /** 말소리 한 음절. 글자가 찍힐 때 부른다 (높이와 박자는 js/voice.js). fall: 끝날 때 높이가 몇 배가 되나 */
  talk(f, { type = 'triangle', gain = 1, dur = 0.06, fall = 1 } = {}) { tone(f, 0, dur, { type, gain: 0.07 * gain, to: mouth, attack: 0.006, slide: f * fall }); },
  /** 기계식 키보드 한 타: 딸깍(고음 잡음) + 바닥 치는 톡. big: 스페이스바처럼 넓은 키라 더 낮고 묵직하다 */
  key(big = false) {
    const v = 0.85 + Math.random() * 0.3;      // 칠 때마다 세기가 조금씩 다르다
    noise(0, big ? 0.026 : 0.018, 0.22 * v, (big ? 3200 : 5000) + Math.random() * 2000);
    tone((big ? 105 : 170) + Math.random() * 60, 0.004, big ? 0.055 : 0.035, { type: 'triangle', gain: (big ? 0.11 : 0.08) * v });
  },
  enter() { noise(0, 0.03, 0.3, 3500); tone(120, 0.01, 0.06, { type: 'triangle', gain: 0.12 }); },
  ring() {           // 전화벨: 440+480Hz 두 번
    for (const s of [0, 0.45]) {
      for (let k = 0; k < 8; k++) {
        tone(440, s + k * 0.045, 0.04, { type: 'square', gain: 0.05 });
        tone(480, s + k * 0.045, 0.04, { type: 'square', gain: 0.05 });
      }
    }
  },
  buzz() { for (const t of [0, 0.22]) tone(150, t, 0.14, { type: 'square', gain: 0.05 }); },      // 문자: 드르륵 두 번
  pickup() {         // 철컥: 수화기 드는 소리 (딸깍 두 번 + 낮은 쿵 + 회선 잡음)
    noise(0, 0.03, 0.5, 6000);
    tone(95, 0, 0.12, { gain: 0.35, slide: 60 });
    noise(0.07, 0.025, 0.35, 4000);
    tone(140, 0.07, 0.06, { type: 'square', gain: 0.06 });
    noise(0.15, 0.7, 0.025, 1800);
  },
  hangup() { this.lineOff(); tone(620, 0, 0.12, { type: 'square', gain: 0.05 }); noise(0.1, 0.25, 0.05, 800); },
  static() { noise(0, 0.6, 0.04, 2500); },
  busy() {           // 끊긴 뒤 통화중 신호: 뚜— 뚜— 뚜—
    for (let i = 0; i < 4; i++) { tone(480, i * 0.9, 0.45, { gain: 0.06 }); tone(620, i * 0.9, 0.45, { gain: 0.05 }); }
  },
  door() {           // 끼이익— 문 열림 + 손잡이 딸깍
    noise(0, 0.05, 0.12, 2500);
    tone(210, 0.06, 0.9, { type: 'sawtooth', gain: 0.025, slide: 330, attack: 0.15 });
    tone(320, 0.2, 0.6, { type: 'sawtooth', gain: 0.015, slide: 260, attack: 0.1 });
    noise(0.9, 0.12, 0.05, 400);
  },
  /** 창밖의 빗소리. k = 크기 0~1, 0 이면 그친다 */
  rain(k, indoors = false) {
    if (!ctx) return; rainK = k;
    if (!rainGain) {
      rainGain = new GainNode(ctx, { gain: 0 }); rainTone = new BiquadFilterNode(ctx, { type: 'lowpass', frequency: 20000, Q: 0 }); rainGain.connect(rainTone).connect(fx);
      for (const [f, q, g] of [[900, 0.4, 0.05], [4200, 0.6, 0.012]]) { const s = new AudioBufferSourceNode(ctx, { buffer: hiss, loop: true }); s.playbackRate.value = f > 1000 ? 1 : 0.7; s.connect(new BiquadFilterNode(ctx, { type: 'bandpass', frequency: f, Q: q })).connect(new GainNode(ctx, { gain: g })).connect(rainGain); s.start(0, Math.random()); }
    }
    rainTone.frequency.setTargetAtTime(indoors ? 850 : 20000, ctx.currentTime, 0.2);
    rainGain.gain.cancelScheduledValues(ctx.currentTime); rainGain.gain.setTargetAtTime(k, ctx.currentTime, 0.4);
  },
  // 수상한 마을 (backend/content/village/days.json 의 sfx, 비와 음악은 js/village/sound.js)
  /** 나던 긴 소리를 멈춘다. 고요하던 배경음과 비도 도로 온다 */
  still() {
    if (!shot) return; const g = shot; const t = ctx.currentTime; shot = null;
    g.gain.setTargetAtTime(0, t, 0.03); setTimeout(() => g.disconnect(), 300);
    low.gain.cancelScheduledValues(t); low.gain.setTargetAtTime(1, t, 0.3); if (rainGain) { rainGain.gain.cancelScheduledValues(t); rainGain.gain.setTargetAtTime(rainK, t, 0.3); }
  },
  /** 방바닥 밑에서 누가 두드린다: 멀고 둔하게 */
  knock_under() { if (!ctx) return; const to = behind(cue(0.8), 420); [0, 0.6, 1.2].forEach((t, i) => thud(0.1 + t, to, [1, 0.85, 0.92][i])); },
  /** 바닥에 귀를 댔을 때: 똑 똑, 쉬었다가 똑. 홈통에 떨어지는 빗물이 섞인다 */
  knock_under_ear() {
    if (!ctx) return; const g = cue(); const to = behind(g, 520); [0.1, 0.7, 2].forEach((t) => thud(t, to));
    for (const [t, f] of [[0.42, 1150], [1.25, 1320], [1.72, 1080]]) tone(f, t, 0.07, { gain: 0.035, slide: f * 1.5, attack: 0.002, to: g });
  },
  /** 나도 두드린다. 밑의 소리가 뚝 그치고, 비도 음악도 물러나 심장 소리만 남는다 */
  knock_mine() {
    if (!ctx) return; const g = cue(); const to = behind(g, 420); [0.1, 0.6].forEach((t) => thud(t, to, 0.8));
    for (const t of [1.1, 1.42, 1.74]) { noise(t, 0.03, 0.8, 1500, { type: 'bandpass', q: 0.8, to: g }); tone(330, t, 0.07, { type: 'triangle', gain: 0.32, attack: 0.001, slide: 205, to: g }); tone(140, t, 0.1, { gain: 0.24, attack: 0.002, slide: 96, to: g }); }
    const t = ctx.currentTime; for (const [p, v] of [[low.gain, 1], [rainGain?.gain, rainK]]) { if (!p) continue; p.cancelScheduledValues(t); p.setTargetAtTime(0, t + 1.78, 0.04); p.setTargetAtTime(v, t + 5.6, 0.8); }
    for (const s of [2.9, 4]) { tone(74, s, 0.18, { gain: 0.3, to: g }); tone(66, s + 0.22, 0.2, { gain: 0.2, to: g }); }
  },
  /** 창호지 바른 나무 문을 두드린다: 마르고 가볍고, 문살이 잘게 떤다 */
  knock_door() {
    if (!ctx) return; const g = cue();
    for (const t of [0.02, 0.3, 0.58]) { noise(t, 0.022, 0.9, 2300, { type: 'bandpass', q: 0.9, to: g }); tone(640, t, 0.05, { type: 'triangle', gain: 0.28, attack: 0.001, slide: 430, to: g }); for (const d of [0.028, 0.052, 0.079]) noise(t + d, 0.016, 0.22, 4200, { type: 'bandpass', q: 1.2, to: g }); }
  },
  /** 길 건너 집의 옛날 전화벨: 쇠 종 두 개를 추가 번갈아 때린다. 멀어서 작고 먹먹하다 */
  bell_far() {
    if (!ctx) return; const g = cue(0.8); const to = behind(g, 1700);
    for (const s of [0.05, 1.75]) for (let i = 0; i < 22; i++) { const f = i % 2 ? 1245 : 1108; const t = s + i * 0.045; tone(f, t, 0.3, { gain: 0.05, attack: 0.002, to }); tone(f * 2.71, t, 0.09, { gain: 0.04, attack: 0.001, to }); }
  },
  /** 넓적한 돌을 흙바닥에 끈다: 드르륵, 드르륵 */
  stone_drag() {
    if (!ctx) return; const to = cue(2);
    for (const s of [0.02, 1.15]) for (let t = 0; t < 0.8; t += 0.032 + Math.random() * 0.022) { const k = Math.sin(((t + 0.12) / 1) * Math.PI); noise(s + t, 0.07, 0.55 * k, 300 + Math.random() * 260, { to }); noise(s + t, 0.03, 0.2 * k, 1500 + Math.random() * 900, { type: 'bandpass', q: 1, to }); }
  },
  /** 숟가락을 상에 내려놓는다 */
  spoon() { if (!ctx) return; const to = cue(1.6); noise(0, 0.02, 0.2, 1400, { type: 'bandpass', to }); for (const [t, k] of [[0, 1], [0.07, 0.4]]) for (const [f, v] of [[2130, 0.05], [3390, 0.03], [5210, 0.014]]) tone(f, t, 0.22, { gain: v * k, attack: 0.001, to }); },
  /** 펜을 나무 상에 내려놓는다: 딱 */
  pen_down() { if (!ctx) return; const to = cue(); noise(0, 0.014, 0.5, 2700, { type: 'bandpass', q: 0.9, to }); tone(780, 0, 0.04, { type: 'triangle', gain: 0.2, attack: 0.001, slide: 520, to }); noise(0.09, 0.01, 0.16, 2900, { type: 'bandpass', to }); },
  /** 기억이 돌아온다: 거꾸로 빨려 들어오는 바람과 낮은 울림 */
  recall() { this.rush(); [220, 277, 330, 440].forEach((f, i) => tone(f, 0.25 + i * 0.09, 1.6, { type: 'sine', gain: 0.07, attack: 0.3 })); },
  /** 필름이 끊긴다 */
  cut() { noise(0, 0.03, 0.5, 3000, { type: 'highpass' }); tone(70, 0.01, 0.5, { gain: 0.3, slide: 38 }); },
  lean() { noise(0, 0.2, 0.05, 700, { type: 'bandpass', q: 0.6 }); noise(0.03, 0.14, 0.02, 2200, { type: 'bandpass', q: 0.8 }); },   // 몸을 숙여 들여다본다 (옷 스치는 소리)
  /** 젖은 바닥을 양말로 밟는다: 찰박 */
  splash() { if (!ctx) return; noise(0, 0.05, 0.4, 900, { type: 'bandpass', q: 0.7 }); air(0.02, 0.2, 0.3, 2600, 700, { peak: 0.15 }); tone(210, 0.01, 0.09, { gain: 0.12, slide: 95 }); noise(0.16, 0.06, 0.14, 1500, { type: 'bandpass', q: 0.9 }); },
  /** 배에서 나는 꼬르륵 */
  growl() { if (!ctx) return; [[92, 0, 0.26, 128], [120, 0.24, 0.2, 84], [88, 0.42, 0.34, 148], [150, 0.74, 0.18, 190]].forEach(([f, t, d, to]) => tone(f, t, d, { type: 'triangle', gain: 0.2, slide: to, attack: 0.03 })); },
  steps() {          // 다가오는 구두 소리 셋
    [0, 0.42, 0.8].forEach((t, i) => { noise(t, 0.06, 0.05 + i * 0.03, 700); tone(90, t, 0.07, { gain: 0.05 + i * 0.03 }); });
  },
  glitch() {         // 녹음이 튀는 듯한 짧은 디지털 잡음 (가짜 전화 단서)
    [0, 0.05, 0.11].forEach((t) => tone(1800 + Math.random() * 900, t, 0.03, { type: 'square', gain: 0.03 }));
    noise(0.02, 0.1, 0.06, 5000);
  },
  lineOn() {         // 통화 내내 깔리는 회선 잡음
    if (!ctx || lineSrc) return;
    const buf = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    lineSrc = ctx.createBufferSource(); lineSrc.buffer = buf; lineSrc.loop = true;
    const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 1800; f.Q.value = 0.7;
    lineGain = ctx.createGain(); lineGain.gain.value = 0;
    lineGain.gain.linearRampToValueAtTime(0.018, ctx.currentTime + 0.3);
    lineSrc.connect(f).connect(lineGain).connect(fx); lineSrc.start();
  },
  lineOff() {
    if (!lineSrc) return;
    lineGain.gain.setTargetAtTime(0, ctx.currentTime, 0.05);
    lineSrc.stop(ctx.currentTime + 0.4); lineSrc = null;
  },
  clue() { [660, 830, 990, 1320].forEach((f, i) => tone(f, i * 0.07, 0.25, { type: 'triangle', gain: 0.12 })); },
  press() { noise(0, 0.014, 0.2, 1500, { type: 'bandpass', q: 1 }); tone(150, 0, 0.03, { type: 'triangle', gain: 0.1, attack: 0.001 }); },   // 단추가 내려간다: 딸 (올라오면서 나는 '깍' 이 click)
  click() { tone(520, 0, 0.05, { type: 'square', gain: 0.04 }); },
  open() { tone(400, 0, 0.08, { type: 'triangle', gain: 0.08, slide: 700 }); },
  close() { tone(600, 0, 0.08, { type: 'triangle', gain: 0.08, slide: 350 }); },
  deny() { tone(180, 0, 0.18, { type: 'square', gain: 0.07 }); tone(150, 0.1, 0.2, { type: 'square', gain: 0.07 }); },
  bang() {           // 모순!
    noise(0, 0.5, 0.35, 900);
    tone(110, 0, 0.6, { type: 'sawtooth', gain: 0.25, slide: 40 });
    [523, 659, 784].forEach((f) => tone(f, 0.05, 0.5, { type: 'square', gain: 0.06 }));
  },
  rush() {           // 카메라가 달려든다: 낮게 깔렸다가 치솟는 바람
    if (!ctx) return; const t = ctx.currentTime; const s = new AudioBufferSourceNode(ctx, { buffer: hiss, loop: true }); const f = new BiquadFilterNode(ctx, { type: 'bandpass', frequency: 260, Q: 0.9 }); const g = new GainNode(ctx, { gain: 0.0001 });
    f.frequency.setValueAtTime(260, t); f.frequency.exponentialRampToValueAtTime(2600, t + 0.27); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.3, t + 0.24); g.gain.linearRampToValueAtTime(0.0001, t + 0.3);
    s.connect(f).connect(g).connect(fx); s.start(t, Math.random()); s.stop(t + 0.32); tone(70, 0, 0.28, { gain: 0.16, slide: 150, attack: 0.2 });
  },
  snap() {           // 조명 스위치가 떨어진다: 탁, 웅
    noise(0, 0.016, 0.5, 2600, { type: 'highpass' }); tone(190, 0, 0.07, { type: 'square', gain: 0.09, slide: 80 }); noise(0.03, 0.02, 0.2, 1800, { type: 'highpass' }); tone(98, 0.03, 0.16, { type: 'sawtooth', gain: 0.05 });
  },
  // 추리 보드 (js/ui/notebook.js)
  pin() { if (!ctx || ctx.currentTime - pinned < 0.045) return; pinned = ctx.currentTime; noise(0, 0.014, 0.4, 2400, { type: 'highpass' }); tone(210, 0, 0.06, { type: 'triangle', gain: 0.2, attack: 0.001, slide: 110 }); noise(0.004, 0.06, 0.22, 420); },          // 압정이 코르크에 박힌다: 탁
  lift() { noise(0, 0.07, 0.1, 3200, { type: 'bandpass', q: 0.7 }); noise(0.05, 0.05, 0.06, 4600, { type: 'bandpass', q: 0.9 }); },                                                    // 종이가 사각
  jot() { for (const [t, d] of [[0, 0.05], [0.08, 0.04], [0.15, 0.09]]) noise(t, d, 0.1, 3800, { type: 'bandpass', q: 1.1 }); },      // 연필로 적는다
  tick() { noise(0, 0.012, 0.09, 2600, { type: 'bandpass', q: 1.2 }); },
  taut() { tone(196, 0, 0.32, { type: 'triangle', gain: 0.15, attack: 0.002, slide: 247 }); tone(392, 0, 0.18, { type: 'triangle', gain: 0.05, attack: 0.002, slide: 494 }); noise(0, 0.03, 0.12, 1800, { type: 'bandpass', q: 1 }); },   // 실이 팽 당겨진다
  slack() { tone(150, 0, 0.09, { type: 'triangle', gain: 0.11, attack: 0.002, slide: 74 }); noise(0.16, 0.05, 0.12, 320); },                                                          // 실이 툭 떨어진다
  fizz() { noise(0, 0.03, 0.16, 5200, { type: 'highpass' }); noise(0.09, 0.02, 0.12, 4600, { type: 'highpass' }); tone(1250, 0.13, 0.1, { gain: 0.05, slide: 240 }); },   // 전구 하나가 나간다: 지직, 툭 (생명칸이 줄었다)
  heart(k = 1) { tone(60, 0, 0.18, { gain: 0.35 * k }); tone(55, 0.22, 0.2, { gain: 0.25 * k }); },
  /** 형사의 발소리. 발이 바닥에 닿는 그림에서 부른다. floor = 바닥, foot = 0 왼발 · 1 오른발, v = 걷는 빠르기 0~1 */
  step(floor = 'carpet', foot = 0, v = 1) {
    const p = (foot ? 1.06 : 0.95) * (0.96 + Math.random() * 0.08);   // 두 발이 똑같으면 기관총 소리가 난다
    const k = 0.5 + 0.5 * v;
    if (floor === 'marble') {                        // 또각. 빈 로비가 한 박자 늦게 되받는다
      noise(0, 0.03, 0.34 * k, 1900 * p, { type: 'bandpass', q: 1.1 });
      tone(250 * p, 0, 0.05, { type: 'triangle', gain: 0.026 * k, slide: 150 });
      noise(0.095, 0.07, 0.06 * k, 1500 * p, { type: 'bandpass', q: 1.4 });
      noise(0.19, 0.09, 0.022 * k, 1200 * p, { type: 'bandpass', q: 1.4 });
    } else if (floor === 'vinyl') {                  // 톡, 쩍. 기름 묻은 장판에 밑창이 살짝 붙었다 떨어진다
      noise(0, 0.045, 0.26 * k, 900 * p);
      tone(150 * p, 0, 0.06, { type: 'triangle', gain: 0.032 * k, slide: 92 });
      noise(0.05, 0.022, 0.12 * k, 1350 * p, { type: 'bandpass', q: 3 });
    } else {                                         // 툭. 카펫 타일이 소리를 먹는다
      noise(0, 0.075, 0.2 * k, 340 * p);
      tone(96 * p, 0, 0.06, { gain: 0.05 * k, slide: 70 });
      noise(0.012, 0.035, 0.018 * k, 2500 * p, { type: 'bandpass', q: 0.8 });
    }
  },
  /** 강태오의 구두. 밑창에 유리 조각이 박혀서 한쪽 발만 '딱' 한다 (이야기의 단서). 형사 발소리는 전부 낮고 둔하고, 이것만 높고 딱딱하다 */
  heel(near, side) {
    if (!ctx) return;
    const to = afar(near * 0.85, side);
    noise(0, 0.014, 0.35, 3400, { type: 'highpass', to });
    tone(2700, 0, 0.032, { type: 'triangle', gain: 0.24, attack: 0.001, to });
    tone(4350, 0, 0.018, { gain: 0.1, attack: 0.001, to });
    tone(760, 0, 0.05, { type: 'triangle', gain: 0.13, attack: 0.001, slide: 480, to });
    tone(2700, 0.12, 0.05, { type: 'triangle', gain: 0.02, to });      // 불 꺼진 사무실이 되받는 소리
  },
  /** 강태오의 멀쩡한 쪽 발 */
  sole(near, side) { if (ctx) noise(0, 0.06, 0.4, 300, { to: afar(near, side) }); },
  flatline(dur = 3.2) {   // 심전도 멎는 소리: 일정하게 삐이이이— 이어지다 끝에서만 잦아든다
    if (!ctx) return;
    const t = ctx.currentTime;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(0.1, t + 0.02);
    g.gain.setValueAtTime(0.1, t + dur - 0.8);
    g.gain.linearRampToValueAtTime(0.0001, t + dur);
    g.connect(fx);
    for (const [f, type, k] of [[980, 'sine', 1], [1960, 'triangle', 0.12]]) {
      const o = ctx.createOscillator(); const og = ctx.createGain();
      o.type = type; o.frequency.value = f; og.gain.value = k;
      o.connect(og).connect(g); o.start(t); o.stop(t + dur + 0.05);
    }
  },
  blip() { tone(980, 0, 0.11, { type: 'sine', gain: 0.08, attack: 0.003 }); },   // 심전도 모니터 '삑'
};

// 배경음악은 music.js (곡 목록 TRACKS: title(오르골), office, tension, interro, maze, lullaby)
export function bgm(name, fade) { music.play(name, fade); }
/** 모든 소리를 뚝 끊었다가 되돌린다 (모순의 0.1초 정지) */
export function hush(ms) {
  if (!ctx) return; const g = master.gain; const t = ctx.currentTime; const end = t + ms / 1000; const k = LOUD * settings.get('volume');
  g.cancelScheduledValues(t); g.setValueAtTime(k, t); g.linearRampToValueAtTime(0, t + 0.006); g.setValueAtTime(0, end - 0.004); g.linearRampToValueAtTime(k, end);
}
/** 증거를 들어 올리는 동안 배경음만 물러났다가 돌아온다 */
export function duck(ms) { if (!ctx) return; const g = low.gain; const t = ctx.currentTime; g.cancelScheduledValues(t); g.setTargetAtTime(0.3, t, 0.05); g.setTargetAtTime(1, t + ms / 1000, 0.35); }
export function stopBgm(fade) { music.stop(fade); }
export { TRACKS } from './music.js';
