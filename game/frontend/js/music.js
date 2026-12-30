// 배경음악: Web Audio 시퀀서로 실시간 합성한다 (음원 파일 없음).
// 곡마다 bpm, 16분음표 한 칸마다 부르는 play(step, at, k) 와 깔리는 소리 ambient(k) 가 있다.
// k = 악기 모음 (피아노, 로즈, 오르골, 패드, 베이스, 드럼, 빗소리 ...)

const mtof = (m) => 440 * 2 ** ((m - 69) / 12);

let ctx = null;
let master = null;
let noiseBuf = null;
let seq = null;

export function attach(audioCtx, out) {
  ctx = audioCtx;
  master = out;
}

function getNoise() {
  if (noiseBuf) return noiseBuf;
  noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
  const d = noiseBuf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  return noiseBuf;
}

function impulse(sec, decay) {
  const len = ctx.sampleRate * sec;
  const b = ctx.createBuffer(2, len, ctx.sampleRate);
  for (let c = 0; c < 2; c++) {
    const d = b.getChannelData(c);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len) ** decay;
  }
  return b;
}

/** 한 곡이 쓰는 악기들. dry = 곡 출력, wet = 리버브 */
function kit(dry, wet) {
  function osc({ f, at, dur, type = 'sine', gain = 0.1, a = 0.01, hold = 0, lp = null, q = 0.7,
    detune = 0, slide = null, send = 0.25 }) {
    const o = ctx.createOscillator();
    o.type = type;
    o.frequency.setValueAtTime(f, at);
    if (slide) o.frequency.exponentialRampToValueAtTime(slide, at + dur);
    o.detune.value = detune;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, at);
    g.gain.linearRampToValueAtTime(gain, at + a);
    if (hold) g.gain.setValueAtTime(gain, at + dur * hold);
    g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
    let node = o;
    if (lp) {
      const fl = ctx.createBiquadFilter();
      fl.type = 'lowpass'; fl.frequency.value = lp; fl.Q.value = q;
      o.connect(fl); node = fl;
    }
    node.connect(g);
    g.connect(dry);
    if (send) { const s = ctx.createGain(); s.gain.value = send; g.connect(s).connect(wet); }
    o.start(at);
    o.stop(at + dur + 0.05);
  }
  function noise({ at, dur, gain = 0.1, type = 'highpass', f = 6000, q = 0.7, send = 0 }) {
    const s = ctx.createBufferSource();
    s.buffer = getNoise();
    const fl = ctx.createBiquadFilter();
    fl.type = type; fl.frequency.value = f; fl.Q.value = q;
    const g = ctx.createGain();
    g.gain.setValueAtTime(gain, at);
    g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
    s.connect(fl).connect(g).connect(dry);
    if (send) { const w = ctx.createGain(); w.gain.value = send; g.connect(w).connect(wet); }
    s.start(at, Math.random() * 1.5);
    s.stop(at + dur + 0.05);
  }
  /** 계속 깔리는 잡음 (빗소리, 형광등) — 멈춤 함수를 돌려준다 */
  function bed({ gain, type = 'lowpass', f = 1000, q = 0.5 }) {
    const s = ctx.createBufferSource();
    s.buffer = getNoise(); s.loop = true;
    const fl = ctx.createBiquadFilter();
    fl.type = type; fl.frequency.value = f; fl.Q.value = q;
    const g = ctx.createGain(); g.gain.value = gain;
    s.connect(fl).connect(g).connect(dry);
    s.start();
    return () => { try { s.stop(); } catch { /* 이미 멈춤 */ } };
  }
  function hum({ f, gain }) {
    const o = ctx.createOscillator(); o.frequency.value = f;
    const g = ctx.createGain(); g.gain.value = gain;
    o.connect(g).connect(dry); o.start();
    return () => { try { o.stop(); } catch { /* 이미 멈춤 */ } };
  }
  return {
    osc, noise, bed, hum,
    piano(m, at, dur = 2.4, gain = 0.07, send = 0.35) {
      osc({ f: mtof(m), at, dur, type: 'triangle', gain, a: 0.004, lp: 2600, send });
      osc({ f: mtof(m + 12), at, dur: dur * 0.5, type: 'sine', gain: gain * 0.25, a: 0.004, send });
    },
    rhodes(m, at, dur = 1.6, gain = 0.05) {
      osc({ f: mtof(m), at, dur, type: 'sine', gain, a: 0.006, send: 0.2 });
      osc({ f: mtof(m) * 2.005, at, dur: dur * 0.35, type: 'sine', gain: gain * 0.35, a: 0.003, send: 0.2 });
    },
    bell(m, at, dur = 2.2, gain = 0.05, send = 0.5) {   // 오르골·종
      osc({ f: mtof(m), at, dur, type: 'sine', gain, a: 0.002, send });
      osc({ f: mtof(m) * 2.76, at, dur: dur * 0.3, type: 'sine', gain: gain * 0.3, a: 0.002, send });
    },
    pad(ms, at, dur, gain = 0.018, lp = 900) {
      for (const m of ms) {
        for (const dt of [-7, 7]) osc({ f: mtof(m), at, dur, type: 'sawtooth', gain, a: dur * 0.3, hold: 0.7, lp, detune: dt, send: 0.5 });
      }
    },
    bass(m, at, dur = 0.5, gain = 0.12) {
      osc({ f: mtof(m), at, dur, type: 'triangle', gain, a: 0.01, lp: 600, send: 0.05 });
    },
    kick(at, gain = 0.35) { osc({ f: 120, slide: 42, at, dur: 0.28, gain, a: 0.002, send: 0 }); },
    snare(at, gain = 0.06) { noise({ at, dur: 0.14, gain, type: 'bandpass', f: 1800, q: 0.8, send: 0.2 }); },
    hat(at, gain = 0.025) { noise({ at, dur: 0.045, gain, type: 'highpass', f: 7500 }); },
    tick(at, hi) {   // 시계 초침
      noise({ at, dur: 0.03, gain: 0.08, type: 'bandpass', f: hi ? 3200 : 2400, q: 6, send: 0.3 });
      osc({ f: hi ? 1900 : 1500, at, dur: 0.04, gain: 0.02, a: 0.001, send: 0.3 });
    },
    heart(at, gain = 0.3) {
      osc({ f: 62, at, dur: 0.2, gain, a: 0.005, send: 0 });
      osc({ f: 55, at: at + 0.2, dur: 0.22, gain: gain * 0.7, a: 0.005, send: 0 });
    },
    crackle(at) { noise({ at, dur: 0.01, gain: 0.04 + Math.random() * 0.05, type: 'highpass', f: 3000 }); },
  };
}

// ---------------------------------------------------------------- 곡
const AM = [57, 60, 64], FM7 = [53, 57, 60, 64], DM = [53, 57, 62], E = [56, 59, 64];

export const TRACKS = {
  title: {
    name: '상장 전야', where: '타이틀 화면', mood: '태엽 오르골 왈츠 (A단조) · 눈바람 · 가끔 음이 늘어지는 낡은 오르골',
    bpm: 84,                 // 3/4 왈츠: 한 마디 = 16분음표 12칸
    ambient: (k) => [k.bed({ gain: 0.014, type: 'bandpass', f: 500, q: 0.5 }), k.bed({ gain: 0.006, type: 'highpass', f: 6000 })],
    play(s, at, k, spb) {
      const bar = Math.floor(s / 12) % 8;
      const i = s % 12;
      const cycle = Math.floor(s / 96);
      const CH = [AM, [53, 57, 60], DM, E, AM, [53, 57, 60], DM, E][bar];
      // 멜로디: [칸, 음] — 오르골 높은 음역
      const MEL = [
        [[0, 76], [4, 81], [8, 84], [10, 83]],
        [[0, 81], [8, 77], [10, 79]],
        [[0, 81], [4, 77], [8, 74]],
        [[0, 76], [4, 80], [8, 83]],
        [[0, 84], [4, 83], [6, 81], [8, 76]],
        [[0, 77], [4, 81], [8, 84]],
        [[0, 86], [4, 84], [8, 81], [10, 77]],
        [[0, 80], [8, 76]],
      ][bar];
      // 낡은 오르골: 음이 아주 살짝 어긋나고, 두 바퀴째 마지막 마디는 태엽이 풀리듯 늘어진다
      const wob = () => (Math.random() - 0.5) * 0.12;
      const sag = cycle % 2 === 1 && bar === 7 ? -0.35 * (i / 12) : 0;
      for (const [st, m] of MEL) if (st === i) k.bell(m + wob() + sag, at, 2.6, 0.05, 0.55);
      // 반주: 1박 근음, 2·3박 화음 (오르골 낮은 빗살)
      if (i === 0) k.bell(CH[0] - 12 + wob(), at, 2.2, 0.035, 0.4);
      if (i === 4 || i === 8) for (const m of CH.slice(1)) k.bell(m + wob(), at, 1.4, 0.016, 0.4);
      if (i === 0 && bar % 4 === 0) k.pad(CH, at, spb * 48, 0.005, 600);
    },
  },
  office: {
    name: '야근하는 사무실', where: '사무실 조사', mood: '로파이 재즈 · 로즈 피아노 · 스윙 비트 · LP 잡음',
    bpm: 84, swing: 0.16,
    ambient: (k) => [k.bed({ gain: 0.006, type: 'highpass', f: 5000 })],
    play(s, at, k, spb) {
      const bar = Math.floor(s / 16) % 4;
      const i = s % 16;
      const chords = [[53, 57, 60, 64], [53, 57, 59, 64], [52, 55, 59, 62], [55, 58, 61, 64]];
      const roots = [38, 43, 36, 45];
      if (i === 0) chords[bar].forEach((m, j) => k.rhodes(m, at + j * 0.012, spb * 9, 0.04));
      if (i === 7) chords[bar].forEach((m) => k.rhodes(m, at, spb * 3, 0.025));
      if (i === 0) k.bass(roots[bar], at, spb * 6);
      if (i === 10) k.bass(roots[bar] + 7, at, spb * 3, 0.09);
      if (i === 14) k.bass(roots[(bar + 1) % 4] + 1, at, spb * 2, 0.07);
      if (i === 0 || i === 10) k.kick(at, 0.28);
      if (i === 4 || i === 12) k.snare(at, 0.05);
      if (i % 2 === 0) k.hat(at, i % 4 === 0 ? 0.02 : 0.012);
      if (Math.random() < 0.3) k.crackle(at + Math.random() * spb);
      // 귀엽고 수상한 비브라폰 동기 (짝수 마디)
      const mot = bar % 2 === 0 ? { 2: 74, 4: 77, 6: 81, 9: 79, 12: 76 } : { 14: 72 };
      if (mot[i]) k.bell(mot[i], at, 1.2, 0.03, 0.3);
    },
  },
  tension: {
    name: '모순', where: '증거로 찔렀을 때', mood: '심장 박동 · 빠른 베이스 · 불협 스탭',
    bpm: 104,
    play(s, at, k, spb) {
      const i = s % 16;
      const bar = Math.floor(s / 16) % 4;
      if (i === 0 || i === 3) k.heart(at, i === 0 ? 0.3 : 0.2);
      if (i % 2 === 0) k.bass([38, 38, 50, 38, 39, 38, 50, 39][(i / 2) % 8], at, spb * 1.6, 0.1);
      if (i === 0 || i === 6 || i === 11) {
        for (const m of [62, 63, 69]) k.osc({ f: mtof(m), at, dur: 0.25, type: 'sawtooth', gain: 0.012, a: 0.005, lp: 1600, send: 0.3 });
      }
      k.hat(at, i % 4 === 2 ? 0.018 : 0.008);
      if (bar === 3 && i === 8) k.osc({ f: mtof(74), slide: mtof(86), at, dur: spb * 8, type: 'sine', gain: 0.02, a: 0.5, send: 0.6 });
    },
  },
  interro: {
    name: '심문실', where: '심문', mood: '낮은 드론 · 시계 초침 · 형광등 웅웅 · 띄엄띄엄 불협 피아노',
    bpm: 56,
    ambient: (k) => [k.hum({ f: 60, gain: 0.012 }), k.hum({ f: 120, gain: 0.005 }), k.bed({ gain: 0.01, f: 300 })],
    play(s, at, k, spb) {
      const i = s % 16;
      const bar = Math.floor(s / 16);
      if (s % 64 === 0) k.pad([38, 45], at, spb * 64, 0.02, 380);
      if (bar % 4 === 2 && i === 0) k.pad([51], at, spb * 32, 0.012, 500);
      if (i % 4 === 0) k.tick(at, i % 8 === 0);
      if (bar % 2 === 1 && i === 6) k.piano([74, 75, 69, 62][Math.floor(bar / 2) % 4], at, 5, 0.04, 0.8);
    },
  },
  maze: {
    name: '미궁', where: '수사가 막혔을 때', mood: '마이너 메이저7 · 피치카토 베이스 · 온음계 첼레스타 · 거꾸로 부푸는 휘파람',
    bpm: 70,
    ambient: (k) => [k.bed({ gain: 0.012, type: 'bandpass', f: 420, q: 0.6 })],   // 먼 바람
    play(s, at, k, spb) {
      const bar = Math.floor(s / 16) % 4;
      const i = s % 16;
      const cycle = Math.floor(s / 64);
      // Cm(maj7) → A♭aug → Fm(add9) → G7(♭9): 해결될 듯 말 듯
      const chords = [[60, 63, 67, 71], [56, 60, 64], [53, 56, 60, 62], [55, 59, 62, 65, 68]];
      const roots = [36, 32, 29, 31];
      if (i === 0) k.pad(chords[bar], at, spb * 16 * 1.1, 0.011, 750);
      // 발끝으로 걷는 피치카토 베이스
      const walk = [0, 7, 12, 7, 0, 6, 11, 6][(i / 2) % 8];
      if (i % 2 === 0 && i !== 14) k.osc({ f: mtof(roots[bar] + walk), at, dur: 0.22, type: 'triangle', gain: 0.1, a: 0.003, lp: 700, send: 0.15 });
      // 온음계 첼레스타: 어디로 가는지 모르는 음
      const wt = [72, 74, 76, 78, 80, 82, 84, 86];
      const cel = { 3: 0, 6: 3, 10: 5, 13: 2 };
      if (cel[i] !== undefined) k.bell(wt[(cel[i] + bar * 3 + cycle) % 8] + 12, at, 2.8, 0.022, 0.75);
      // 반음씩 내려가는 낮은 클라리넷 (두 바퀴에 한 번)
      if (cycle % 2 === 1) {
        const mel = [[75, 0, 74, 8], [72, 0, 71, 8], [68, 0, 67, 8], [71, 0, 71, 0]][bar];
        for (let j = 0; j < mel.length; j += 2) {
          if (mel[j + 1] === i && !(bar === 3 && j === 2)) {
            k.osc({ f: mtof(mel[j] - 12), at, dur: spb * (bar === 3 ? 15 : 7.5), type: 'square', gain: 0.016, a: 0.25, hold: 0.6, lp: 1100, send: 0.45 });
          }
        }
      }
      // 거꾸로 부푸는 휘파람 (두 마디마다)
      if (s % 32 === 20) k.osc({ f: mtof(83), slide: mtof(88), at, dur: spb * 12, type: 'sine', gain: 0.012, a: spb * 11, send: 0.9 });
      // 째깍… 가끔 멈추는 시계
      if (i === 8 && bar !== 2) k.tick(at, bar % 2 === 0);
    },
  },
  ward: {
    name: '302호', where: '기억을 잃은 목격자', mood: '긴 패드 · 드문 피아노 · 멀리서 도는 환풍기',
    bpm: 60,
    ambient: (k) => [k.bed({ gain: 0.008, f: 240 }), k.hum({ f: 100, gain: 0.004 })],
    play(s, at, k, spb) {
      const bar = Math.floor(s / 16) % 8; const i = s % 16;
      if (i === 0 && bar % 2 === 0) k.pad([[57, 64, 71], [53, 60, 67], [50, 57, 65], [52, 59, 62]][bar / 2], at, spb * 34, 0.012, 620);
      const note = { 0: [[4, 76], [10, 71]], 1: [[6, 72]], 2: [[4, 74], [12, 67]], 4: [[4, 77], [10, 76]], 5: [[8, 69]], 6: [[4, 71], [11, 68]] }[bar];
      note?.forEach(([t, n]) => { if (t === i) k.piano(n, at, 4.5, 0.035, 0.75); });
    },
  },
  lullaby: {
    name: '밤', where: '하루 끝', mood: '오르골 자장가 · 부드러운 패드',
    bpm: 58,
    play(s, at, k, spb) {
      const bar = Math.floor(s / 16) % 4;
      const i = s % 16;
      if (i === 0) k.pad([AM, [53, 57, 60], DM, E][bar], at, spb * 16, 0.009, 650);
      const mel = [[81, 76, 81, 83, 84, 83, 81, 76], [77, 72, 77, 79, 81, 79, 77, 72],
        [74, 69, 74, 76, 77, 76, 74, 69], [76, 71, 76, 80, 83, 81, 80, 76]][bar];
      if (i % 2 === 0) k.bell(mel[i / 2], at, 2.4, 0.04, 0.55);
    },
  },
  // 수상한 마을. 곡은 때(낮, 밥상, 밤, 지목, 결말)로만 바뀐다. 사람이나 장소로 바뀌면 음악이 답을 알려 준다 (js/village/sound.js)
  village_first: {
    name: '어서 와요', where: '첫날의 마을', mood: '밝은 시골 행진 · 쿵짝 베이스 · 까불대는 휘파람과 뒤뚱거리는 낮은 피리',
    bpm: 104, swing: 0.14,
    play(s, at, k, spb) {
      const i = s % 16; const bar = Math.floor(s / 16) % 8; const cycle = Math.floor(s / 128) % 2;
      const chord = [[43, 59, 62, 67], [48, 60, 64, 67], [43, 59, 62, 67], [50, 60, 66, 69], [43, 59, 62, 67], [48, 60, 64, 67], [50, 60, 66, 69], [43, 59, 62, 67]][bar];
      if (i % 8 === 0) k.bass(chord[0] + (i ? (chord[0] === 43 ? 7 : -5) : 0), at, spb * 3, 0.1);
      if (i % 8 === 4) for (const m of chord.slice(1)) k.osc({ f: mtof(m), at, dur: 0.26, type: 'triangle', gain: 0.022, a: 0.003, lp: 2200, send: 0.2 });
      const mel = [[[0, 74], [2, 76], [4, 79], [8, 83], [12, 79]], [[0, 76], [4, 79], [8, 76]], [[0, 74], [2, 76], [4, 79], [8, 83], [12, 86]], [[0, 81]], [[0, 74], [2, 76], [4, 79], [8, 83], [12, 79]], [[0, 84], [4, 83], [8, 79], [12, 76]], [[0, 78], [4, 81], [8, 74], [12, 78]], [[0, 79]]][bar];
      for (const [t, n] of mel) if (t === i) {
        if (cycle) k.piano(n, at, 1.2, 0.045, 0.3);
        else { k.osc({ f: mtof(n - 1), slide: mtof(n), at, dur: 0.07, gain: 0.018, a: 0.01, send: 0.3 }); k.osc({ f: mtof(n), at: at + 0.05, dur: spb * 3.6, gain: 0.034, a: 0.02, hold: 0.5, send: 0.4 }); }
      }
      // 가락이 쉬는 마디에 낮은 피리가 뒤뚱뒤뚱 대답한다
      const oaf = { 3: { 6: 57, 8: 60, 10: 62, 12: 66 }, 7: { 6: 55, 8: 54, 10: 55, 12: 43 } }[bar]?.[i];
      if (oaf) k.osc({ f: mtof(oaf), at, dur: spb * 1.8, type: 'square', gain: 0.022, a: 0.012, hold: 0.5, lp: 900, send: 0.15 });
    },
  },
  village_feast: {
    name: '밥은 먹었어요?', where: '첫날 저녁 밥상', mood: '포근한 풍금 왈츠 · 통통 튀는 피아노 · 끝에 딸꾹',
    bpm: 132,
    play(s, at, k, spb) {
      if (s % 2) return; const beat = Math.floor(s / 4) % 3; const bar = Math.floor(s / 12) % 8; const half = s % 4 === 2;
      const chord = [[41, 57, 60, 65], [41, 57, 60, 65], [46, 58, 62, 65], [41, 57, 60, 65], [38, 57, 62, 65], [43, 58, 62, 67], [48, 58, 60, 64], [41, 57, 60, 65]][bar];
      const reed = (m, d, g) => { for (const dt of [-5, 5]) k.osc({ f: mtof(m), at, dur: d, type: 'sawtooth', gain: g, a: 0.04, hold: 0.75, lp: 1500, detune: dt, send: 0.3 }); };
      if (!half) { if (!beat) k.bass(chord[0], at, spb * 6, 0.11); else for (const m of chord.slice(1)) k.osc({ f: mtof(m), at, dur: 0.3, type: 'triangle', gain: 0.02, a: 0.004, lp: 2000, send: 0.2 }); }
      const mel = [{ 0: 72, 2: 69 }, { 0: 72, 1: 74, 2: 72 }, { 0: 74, 2: 70 }, { 0: 72 }, { 0: 74, 1: 72, 2: 69 }, { 0: 70, 1: 72, 2: 74 }, { 0: 76, 1: 74, 2: 70 }, { 0: 69 }][bar]; const n = half ? null : mel[beat];
      if (n) { reed(n, spb * (mel[beat + 1] ? 4 : beat || mel[2] ? 7 : 11), 0.017); k.piano(n + 12, at, 1, 0.022, 0.3); }
      if (bar === 7 && beat === 2) k.piano(half ? 89 : 84, at, 0.35, 0.03, 0.2);      // 딸꾹
    },
  },
  village_day: {
    name: '두동마을', where: '둘째 날의 마을', mood: '다정한 장조 피아노 · 가락이 한 마디씩 쉬어 간다',
    bpm: 80,
    play(s, at, k, spb) {
      const i = s % 16; const bar = Math.floor(s / 16) % 8;
      const chord = [[48, 55, 64], [45, 52, 60], [41, 53, 57], [43, 50, 59], [48, 55, 64], [45, 52, 60], [41, 53, 57], [48, 55, 64]][bar];
      if (i === 0) k.pad(chord, at, spb * 17, 0.006, 700);
      if (i % 4 === 0) k.rhodes(chord[[0, 1, 2, 1][i / 4]], at, spb * 7, 0.036);
      const mel = [[[0, 76], [6, 79], [8, 81], [12, 79]], [[0, 76], [8, 72]], [[0, 74], [6, 76], [8, 77], [12, 81]], [[0, 79]], [[0, 76], [6, 79], [8, 81], [12, 79]], [[0, 76], [8, 72]], [[0, 74], [6, 76], [8, 74], [12, 71]], []][bar];
      for (const [t, n] of mel) if (t === i) k.piano(n, at, 3, 0.044, 0.45);
    },
  },
  village_late: {
    name: '비 오는 두동마을', where: '셋째 날', mood: '둘째 날 가락 그대로 · 끝 음만 늘 조금 낮다 · 누가 한 박자 늦게 따라 한다',
    bpm: 72,
    play(s, at, k, spb) {
      const i = s % 16; const bar = Math.floor(s / 16) % 8; const cycle = Math.floor(s / 128);
      const chord = [[48, 55, 64], [45, 52, 60], [41, 53, 57], [43, 50, 59], [48, 55, 64], [45, 52, 60], [38, 53, 57], [41, 53, 56]][bar];
      if (i === 0) k.pad(chord, at, spb * 17, 0.006, 620);
      if (i % 4 === 0) k.rhodes(chord[[0, 1, 2, 1][i / 4]], at, spb * 7, 0.034);
      const mel = [[[0, 76], [6, 79], [8, 81], [12, 79]], [[0, 76], [8, 72]], [[0, 74], [6, 76], [8, 77], [12, 81]], [[0, 79]], [[0, 76], [6, 79], [8, 81], [12, 79]], [[0, 76], [8, 72]], [[0, 74], [6, 76], [8, 74], [12, 71]], [[0, 71.62]]][bar];
      for (const [t, n] of mel) if (t === i) k.piano(n, at, 3.2, 0.042, 0.5);
      if (cycle % 2 && bar % 4 === 1 && i === 8) k.bell(84 - 0.3, at, 3, 0.014, 0.7);      // 한 박자 늦게 누가 따라 한다
    },
  },
  village_table: {
    name: '열한 그릇', where: '마지막 밥상', mood: '풍금 왈츠 · 셋씩 세다가 끝에서 하나가 모자라는 열한 박',
    bpm: 96,
    play(s, at, k, spb) {
      const beat = Math.floor(s / 4) % 11; const turn = Math.floor(s / 44) % 4; if (s % 4) return;
      const chord = [[53, 57, 60], [50, 57, 60], [46, 58, 62], [48, 58, 64]][turn];
      const reed = (m, d, g) => { for (const dt of [-6, 6]) k.osc({ f: mtof(m), at, dur: d, type: 'sawtooth', gain: g, a: 0.05, hold: 0.7, lp: 1100, detune: dt, send: 0.3 }); };
      if (beat % 3 === 0) k.bass(chord[0] - 12, at, spb * 5, 0.1); else for (const m of chord.slice(1)) reed(m, spb * 3, 0.011);
      const n = [[72, , 69, 72, , 74, 72, , , 69, ], [69, , 65, 69, , 72, 69, , , 65, ], [70, , 74, 77, , 74, 70, , , 69, ], [67, , 70, 72, , 70, 67, , , 64, ]][turn][beat];
      if (n) { reed(n, spb * 6, 0.018); k.piano(n + 12, at, 1.8, 0.014, 0.4); }
    },
  },
  village_night: {
    name: '문을 잠근 방', where: '마을의 밤', mood: '거의 안 들리는 낮은 울림 · 아주 드문 긴 음',      // 두드리는 소리와 헷갈릴 짧은 소리는 넣지 않는다
    bpm: 60,
    ambient: (k) => [k.hum({ f: 110, gain: 0.011 }), k.hum({ f: 110.7, gain: 0.011 }), k.hum({ f: 55, gain: 0.012 }), k.hum({ f: 220.4, gain: 0.0035 })],
    play(s, at, k, spb) {
      if (s % 64 === 16) k.pad([[45, 52], [44, 51], [45, 52], [41, 53]][Math.floor(s / 64) % 4], at, spb * 44, 0.007, 420);
      if (s % 128 === 72) k.osc({ f: mtof(76), at, dur: spb * 30, type: 'sine', gain: 0.007, a: spb * 12, slide: mtof(75), send: 0.9 });
    },
  },
  village_pick: {
    name: '숟가락이 멈춘 상', where: '지목', mood: '낮게 걷는 베이스 · 안 풀리는 화음 · 밥상 가락의 토막',
    bpm: 80,
    ambient: (k) => [k.hum({ f: 73.4, gain: 0.014 })],
    play(s, at, k, spb) {
      const i = s % 16; const bar = Math.floor(s / 16) % 4;
      if (i % 4 === 0) k.bass([38, 38, 41, 38][i / 4] + [0, 0, -2, 1][bar], at, spb * 3.4, i ? 0.075 : 0.11);
      if (i === 0) k.pad([[50, 57, 64], [50, 58, 63], [48, 55, 62], [51, 57, 62]][bar], at, spb * 17, 0.0085, 700);
      const n = [{ 4: 72, 10: 69 }, { 4: 72 }, { 4: 70, 10: 69 }, { 8: 68 }][bar][i]; if (n) k.piano(n, at, 3.4, 0.03, 0.7);
    },
  },
  village_end: {
    name: '첫차', where: '결말', mood: '마을 가락을 느린 피아노로 · 마지막 음에서 안 끝난다',      // 어느 결말이든 같은 곡이다
    bpm: 54,
    play(s, at, k, spb) {
      const i = s % 16; const bar = Math.floor(s / 16) % 8;
      const chord = [[45, 52, 60], [41, 53, 57], [48, 55, 64], [43, 50, 59], [45, 52, 60], [41, 53, 57], [38, 53, 57], [43, 50, 60]][bar];
      if (i === 0) k.pad(chord, at, spb * 18, 0.007, 560);
      if (i === 0 || i === 6) k.piano(chord[i ? 1 : 0], at, 4.5, 0.034, 0.6); if (i === 10) k.piano(chord[2], at, 4, 0.024, 0.6);
      const mel = [[[0, 76], [8, 79]], [[0, 81], [10, 79]], [[0, 76]], [[4, 74]], [[0, 76], [8, 79]], [[0, 81], [10, 77]], [[0, 76], [8, 74]], [[4, 74]]][bar];
      for (const [t, n] of mel) if (t === i) k.piano(n, at, 5, 0.044, 0.75);
    },
  },
};

// ---------------------------------------------------------------- 재생
/** fade: 커지는 데 걸리는 시간 (초) */
export function play(name, fade = 2.5) {
  if (!ctx || !TRACKS[name]) return;
  if (seq?.name === name) return;          // 같은 곡이면 이어서
  stop();
  const t = TRACKS[name];
  const out = ctx.createGain();
  out.gain.setValueAtTime(0.0001, ctx.currentTime);
  out.gain.linearRampToValueAtTime(1, ctx.currentTime + fade);
  out.connect(master);
  const rev = ctx.createConvolver();
  rev.buffer = impulse(2.8, 2.6);
  const wet = ctx.createGain(); wet.gain.value = 0.6;
  rev.connect(wet).connect(out);
  const k = kit(out, rev);
  const stops = t.ambient ? t.ambient(k) : [];
  const spb = 60 / t.bpm / 4;               // 16분음표 길이
  let step = 0;
  let next = ctx.currentTime + 0.12;
  const timer = setInterval(() => {
    while (next < ctx.currentTime + 0.3) {
      t.play(step, next, k, spb);
      const sw = t.swing ? (step % 2 === 0 ? 1 + t.swing : 1 - t.swing) : 1;
      next += spb * sw;
      step++;
    }
  }, 60);
  seq = { name, timer, out, stops };
}

export function stop(fade = 1.2) {
  if (!seq) return;
  const { timer, out, stops } = seq;
  seq = null;
  clearInterval(timer);
  out.gain.cancelScheduledValues(ctx.currentTime);
  out.gain.setValueAtTime(out.gain.value, ctx.currentTime);
  out.gain.linearRampToValueAtTime(0.0001, ctx.currentTime + fade);
  setTimeout(() => { stops.forEach((f) => f()); out.disconnect(); }, fade * 1000 + 200);
}

export const nowPlaying = () => seq?.name ?? null;
