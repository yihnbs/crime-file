// 사건 고르기: 메인 화면에서 '새로 시작'을 누르면 나온다. 도트 그림 카드가 나란히 서고, 고른 사건이 조금 넓어지고 환해지며 움직인다. 나머지도 무슨 사건인지는 읽힌다.
// 그림은 240×160 도트 (design/art_v2/cases.py 가 만든다). 화면 전체는 640×360 칸이고 여기서는 눈, 눈꺼풀, 깜빡임만 그린다.
// 사건을 더하려면 CASES 에 한 칸을 넣고 assets/cases/<id>.png 를 두면 된다. open: true 인 것만 시작할 수 있다.
import { tr } from '../i18n.js';
import { sfx } from '../audio.js';
import { about, clock } from '../save.js';
import { ico } from './kit.js';

const CASES = [
  {
    id: 'ipo', name: tr('case.ipo'), kind: tr('ipo.kind'), open: true, art: ['ipo', 'ipo_b'],
    plot: tr('ipo.plot'),
    role: tr('ipo.role'),
    play: tr('ipo.play'),
  },
  {
    id: 'witness', name: tr('case.witness'), kind: tr('witness.kind'), open: true, art: ['witness'],
    plot: tr('witness.plot'),
    role: tr('witness.role'),
    play: tr('witness.play'),
  },
  {
    id: 'village', name: tr('case.village'), kind: tr('village.kind'), open: true, art: ['village', 'village_b'],
    plot: tr('village.plot'),
    role: tr('village.role'),
    play: tr('village.play'),
  },
];

const W = 640; const H = 360;
const TOP = 36; const TALL = 160; const WIDE = 240; const OPEN = 220; const GAP = 12;                      // 카드 자리 (칸). WIDE = 그림의 폭, OPEN = 고른 카드의 폭
const SLIM = (W - 40 - OPEN - GAP * (CASES.length - 1)) / (CASES.length - 1);            // 고르지 않은 카드의 폭
const root = document.getElementById('cases');
const g = root.querySelector('canvas').getContext('2d');
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const pct = (v, all) => `${(v / all) * 100}%`;

const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const bayer = (x, y) => (B4[(y & 3) * 4 + (x & 3)] + 0.5) / 16;
const A = {};
const ready = Promise.all(CASES.flatMap((c) => c.art).map(async (n) => { const im = new Image(); im.src = `assets/cases/${n}.png`; await im.decode(); A[n] = im; })).catch((e) => console.warn('사건 그림을 못 불러왔다', e));

// ---------------------------------------------------------------- 카드 안의 그림. t = 이 사건을 고른 뒤 흐른 시간(초). 고르지 않은 카드는 t = null
const flakes = Array.from({ length: 46 }, (_, i) => ({ x: Math.random() * WIDE, y: Math.random() * 100, v: 9 + (i % 3) * 8 }));
const LIFE = {
  ipo(t) {
    if (!A.ipo_b) return;
    g.drawImage(A.ipo_b, 0, 0);
    flakes.forEach((f, i) => { const s = t ?? 0; g.fillStyle = i % 3 ? '#8ea8e2' : '#eaf0fd'; g.fillRect(Math.round((f.x + s * f.v * 0.25) % WIDE), Math.round((f.y + s * f.v) % 98), 1, 1); });
    g.drawImage(A.ipo, 0, 0);
    if (t === null) return;
    const beat = (t * 26) % 60; if (beat < 28) { g.fillStyle = '#ffd9d4'; g.fillRect(40 + Math.floor(beat), 80, 2, 1); }      // 멎은 선 위로 점만 지나간다
    const turn = (t * 0.9) % 1; const side = turn < 0.5;                                                                       // 창밖 경찰차의 빛이 천장과 벽을 번갈아 훑는다
    const k = Math.sin((turn % 0.5) * 2 * Math.PI) * 0.2; g.fillStyle = side ? '#c22a3c' : '#2f56c8';
    for (let y = 0; y < 111; y++) for (let x = 0; x < 78; x++) { const d = 1 - x / 78; if (k * d > bayer(x, y)) g.fillRect(side ? x : WIDE - 1 - x, y, 1, 1); }
  },
  witness(t) {
    if (!A.witness) return;
    g.drawImage(A.witness, 0, 0);
    if (t === null) return;
    const drop = (t * 0.8) % 1; if (drop < 0.3) { g.fillStyle = '#fffdf6'; g.fillRect(222, 27 + Math.round(drop * 24), 1, 2); }   // 링거가 떨어진다
    const f = t % 5.3; if ((f > 3.1 && f < 3.16) || (f > 3.24 && f < 3.36)) { g.fillStyle = 'rgba(4, 9, 13, .5)'; g.fillRect(0, 0, WIDE, TALL); }   // 형광등이 깜빡
    // 눈꺼풀: 처음에는 힘겹게 뜨고, 그 뒤로는 가끔 깜빡인다
    const open = t < 0.5 ? t * 0.7 : t < 0.8 ? 0.35 - (t - 0.5) : t < 1.7 ? 0.05 + (t - 0.8) * 1.06 : Math.min(1, Math.abs(((t - 1.7) % 4.6) - 4.4) / 0.16);
    if (open >= 1) return;
    g.fillStyle = '#04060f';
    for (let x = 0; x < WIDE; x++) {
      const bow = 1 - ((x - WIDE / 2) / (WIDE / 2)) ** 2; const half = open * (26 + 66 * bow);
      for (const [y0, dir] of [[Math.round(TALL / 2 - half), -1], [Math.round(TALL / 2 + half), 1]]) {
        if (dir < 0) g.fillRect(x, 0, 1, Math.max(0, y0)); else g.fillRect(x, y0, 1, Math.max(0, TALL - y0));
        for (let k = 1; k < 9; k++) if (1 - k / 9 > bayer(x, y0 - dir * k)) g.fillRect(x, y0 - dir * k, 1, 1);
      }
    }
  },
  village(t) {
    if (!A.village) return;
    const f = t === null ? 0 : t % 5.6;                                                      // 가끔 불이 나가고 눈만 빛난다
    g.drawImage((f > 2.3 && f < 2.4) || (f > 2.52 && f < 2.8) ? A.village_b ?? A.village : A.village, 0, 0);
    if (t === null) return;
    for (let i = 0; i < 9; i++) { const k = (t * (0.07 + (i % 3) * 0.02) + i / 9) % 1; g.fillStyle = i % 2 ? '#dd6b45' : '#7a2f4f'; g.fillRect(Math.round((i * 67 + k * 90 + Math.sin(k * 9 + i) * 8) % WIDE), Math.round(k * TALL), 2, 1); }   // 낙엽
  },
};

// ---------------------------------------------------------------- 화면
const GLOW = { ipo: '#1b2850', witness: '#123f45', village: '#4a2236' };
let at = 0; let since = 0; let raf = 0; let width = [];
let inked = 0;                                                     // 도장을 찍기 시작한 때. 0 이면 안 찍는다
/** 고른 사건 위에 빨간 도장. 크게 날아와 제 크기로 찍힌다 */
function ink(s, mid) {
  const k = s < 0.04 ? 4 : s < 0.08 ? 3 : s < 0.12 ? 2 : 1; const jolt = s > 0.12 && s < 0.4 ? Math.round(Math.sin(s * 95) * 4 * (1 - (s - 0.12) / 0.28)) : 0;
  const c = seal(); g.imageSmoothingEnabled = false; g.drawImage(c, Math.round(mid - c.width * k / 2), Math.round(TOP + TALL / 2 - c.height * k / 2) + jolt, c.width * k, c.height * k);
}
// 도장이 마른 뒤: 글자가 걷히고, 고른 그림 속으로 천천히 들어가다가 가장자리부터 까맣게 닫힌다. 다 닫히면 그 사건의 첫 화면이 밝아진다
const DIVE = [0.62, 2.05]; let shot = null;
function dive(s, mid) {
  if (!shot) { shot = document.createElement('canvas'); shot.width = W; shot.height = H; shot.getContext('2d').drawImage(g.canvas, 0, 0); }
  const k = Math.min(1, (s - DIVE[0]) / (DIVE[1] - DIVE[0])); const e = k * k * (3 - 2 * k); const z = 1 + e * 1.5; const cy = TOP + TALL / 2; root.style.setProperty('--slide', ((mid + (W / 2 - mid) * e) / W).toFixed(4));
  g.fillStyle = '#04050d'; g.fillRect(0, 0, W, H); g.imageSmoothingEnabled = false;
  g.drawImage(shot, Math.round(mid + (W / 2 - mid) * e - mid * z), Math.round(cy + (H / 2 - cy) * e - cy * z), Math.round(W * z), Math.round(H * z));
  const near = 1.35 - k * 1.75; for (let y = 0; y < H; y += 4) for (let x = 0; x < W; x += 4) if (Math.hypot((x - W / 2) / 320, (y - H / 2) / 250) > near + bayer(x >> 2, y >> 2) * 0.4) g.fillRect(x, y, 4, 4);
}
let sealed = null;
function seal() {
  if (sealed) return sealed; const font = `22px ${getComputedStyle(root).getPropertyValue('--font-title') || 'Galmuri11'}`; const c = document.createElement('canvas'); const p = c.getContext('2d', { willReadFrequently: true }); const text = tr('cases.stamp');
  p.font = font; c.width = Math.ceil(p.measureText(text).width) + 28; c.height = 44; p.font = font; p.textBaseline = 'middle'; p.textAlign = 'center';
  p.fillStyle = '#efe6d6'; p.fillRect(0, 0, c.width, c.height); p.fillStyle = '#d8303f'; p.fillRect(2, 2, c.width - 4, c.height - 4); p.fillStyle = '#efe6d6'; p.fillRect(5, 5, c.width - 10, c.height - 10); p.fillStyle = '#d8303f'; p.fillText(text, c.width / 2, c.height / 2 + 1);
  const d = p.getImageData(0, 0, c.width, c.height);                                        // 흐린 가장자리는 없애고, 잉크가 덜 묻은 곳을 남긴다
  for (let i = 0; i < d.data.length; i += 4) { const red = d.data[i + 1] < 140; const [r, gg, b] = red && (i * 7919 >> 4) % 23 ? [216, 48, 63] : [239, 230, 214]; d.data[i] = r; d.data[i + 1] = gg; d.data[i + 2] = b; }
  p.putImageData(d, 0, 0); sealed = c; return c;
}
const cards = CASES.map((c) => {
  const b = document.createElement('button'); b.type = 'button'; b.className = `case${c.open ? '' : ' soon'}`;
  b.append(Object.assign(document.createElement('b'), { textContent: c.name }), Object.assign(document.createElement('small'), { innerHTML: c.open ? c.kind : `${ico('lock')}${tr('cases.making')}` })); return b;
});
root.querySelector('.cards').append(...cards);

function frame(now, last) {
  const s = inked ? (now - inked) / 1000 : 0; if (s > DIVE[0] && shot) { dive(s, 20 + at * (SLIM + GAP) + OPEN / 2); raf = requestAnimationFrame((n) => frame(n, now)); return; }
  const ease = 1 - Math.exp(-Math.min(0.05, (now - last) / 1000) * 16);
  width = width.map((w, i) => { const to = i === at ? OPEN : SLIM; return Math.abs(to - w) < 0.6 ? to : w + (to - w) * ease; });
  g.fillStyle = '#060814'; g.fillRect(0, 0, W, H);
  let x = 20; const xs = width.map((w) => { const v = x; x += w + GAP; return v; });
  // 고른 카드 뒤로 번지는 사건의 색
  const mid = xs[at] + width[at] / 2; root.style.setProperty('--slide', (mid / W).toFixed(4)); g.fillStyle = GLOW[CASES[at].id];
  for (let yy = 0; yy < 226; yy += 2) for (let xx = 0; xx < W; xx += 2) { const v = 0.75 - Math.hypot((xx - mid) / 1.5, yy - 112) / 170; if (v > 0 && v > bayer(xx >> 1, yy >> 1)) g.fillRect(xx, yy, 2, 2); }
  CASES.forEach((c, i) => {
    const l = Math.round(xs[i]); const w = Math.round(xs[i] + width[i]) - l; const on = i === at;
    g.save(); g.beginPath(); g.rect(l, TOP, w, TALL); g.clip(); g.translate(l + Math.round((w - WIDE) / 2), TOP); LIFE[c.id](on ? (now - since) / 1000 : null); g.restore();
    if (!on) { g.fillStyle = 'rgba(6, 8, 20, .38)'; g.fillRect(l, TOP, w, TALL); }
    Object.assign(cards[i].style, { left: pct(l, W), width: pct(w, W) });
  });
  if (inked) ink(s, mid);
  if (s > DIVE[0]) dive(s, mid);
  raf = requestAnimationFrame((n) => frame(n, now));
}

/** 사건을 고른다. {id: 고른 사건, old: 이어서 할 판 (처음부터면 null)}, 뒤로 가면 null. saves: 사건마다의 자동 저장 {id: 판}.
 *  화살표는 두 층이다. 위층(사건 그림)에서는 ← → 로 사건을 고르고, ↓ 나 Space 로 내려가면 ← → 로 「이어서 하기 / 처음부터 다시」를 고른다. ↑ 나 Esc 로 올라온다.
 *  하던 판이 없는 사건은 위층에서 바로 시작한다. 「처음부터 다시」는 한 번 더 물어본다. free: 하던 판을 옮겨 둘 빈 저장 칸 (다 찼으면 null). 다른 사건의 기록은 건드리지 않는다 */
export async function chooseCase({ saves = {}, free = null } = {}) {
  await ready;
  const go = root.querySelector('.go'); const again = root.querySelector('.again'); const keys = root.querySelector('.keys');
  let sure = false; let down = false; let low = 0;      // down: 아래층(단추)에 있는가 · low: 두 단추 가운데 어느 쪽 (0 이어서 · 1 처음부터)
  const old = () => (CASES[at].open ? saves[CASES[at].id] : null);
  const draw = () => {
    const c = CASES[at]; go.textContent = !c.open ? tr('cases.soon') : old() ? tr('cases.resume') : tr('cases.take'); go.className = `go${c.open ? '' : ' soon'}${down && !low ? ' on' : ''}`;
    again.classList.toggle('hidden', !old()); again.classList.toggle('on', down && !!low); root.classList.toggle('up', !down); again.classList.toggle('sure', sure && !free); again.textContent = sure ? (free ? tr('cases.spare', free) : tr('cases.sure')) : tr('cases.again');
    keys.textContent = down ? tr(old() ? 'cases.keys_down_old' : 'cases.keys_down') : tr(!c.open ? 'cases.keys_soon' : old() ? 'cases.keys_old' : 'cases.keys');
  };
  const mark = (i) => {
    at = i; since = performance.now(); sure = down = false; low = 0; const c = CASES[i]; const d = old();
    cards.forEach((b, k) => { b.classList.toggle('on', k === i); b.setAttribute('aria-pressed', k === i); });
    root.querySelector('.plot').textContent = c.plot; root.querySelector('.role').textContent = c.role; root.querySelector('.play').textContent = c.play;
    root.querySelector('.mine').textContent = !c.open ? tr('cases.cannot') : d ? `${about(d)} · ${clock(d.time)}` : tr('cases.none'); draw();
  };
  mark(Math.max(0, CASES.findIndex((c) => c.id === Object.values(saves)[0]?.case))); width = CASES.map((_, i) => (i === at ? OPEN : SLIM));
  root.classList.remove('hidden'); cancelAnimationFrame(raf); raf = requestAnimationFrame((n) => frame(n, n));
  await wait(30); root.classList.add('on');
  return new Promise((done) => {
    const end = (got) => { document.removeEventListener('keydown', key, true); root.onclick = root.onpointermove = null; sfx[got ? 'click' : 'close'](); done(got); };
    const start = () => {
      const c = CASES[at]; const d = old(); if (!c.open) { sfx.deny(); go.classList.remove('no'); void go.offsetWidth; go.classList.add('no'); return; }
      if (d && !down) { put(true, 0); return; }
      if (d && !low) { end({ id: c.id, old: d }); return; }
      if (d && !d.kept && !sure) { sure = true; draw(); sfx[free ? 'click' : 'deny'](); return; }
      if (inked) return; inked = performance.now(); shot = null; sfx.stamp(); root.classList.add('going'); document.removeEventListener('keydown', key, true); root.onclick = root.onpointermove = null; const hush = (e) => { e.preventDefault(); e.stopPropagation(); }; document.addEventListener('keydown', hush, true);
      setTimeout(() => { document.removeEventListener('keydown', hush, true); done({ id: c.id, old: null }); }, DIVE[1] * 1000 + 120);
    };
    const move = (i) => { if (i === at) return; mark(i); sfx.type(); }; 
    const put = (d, n) => { if ((d === down && n === low) || !CASES[at].open || (n && !old())) return; down = d; low = n; sure = false; draw(); sfx.type(); };
    const key = (e) => {
      const step = { ArrowLeft: -1, KeyA: -1, ArrowRight: 1, KeyD: 1 }[e.code]; const floor = { ArrowUp: false, KeyW: false, ArrowDown: true, KeyS: true }[e.code];
      if (step) { e.preventDefault(); if (down && old()) put(true, step > 0 ? 1 : 0); else move((at + step + CASES.length) % CASES.length); }
      if (floor !== undefined && !e.metaKey && !e.ctrlKey) { e.preventDefault(); if (floor !== down) put(floor, 0); } if (e.key === 'Tab') { e.preventDefault(); if (!down) put(true, 0); else if (!low && old()) put(true, 1); else put(false, 0); }
      if ((e.code === 'Space' || e.key === 'Enter') && !e.repeat) { e.preventDefault(); start(); }
      if (e.key === 'Escape') { e.preventDefault(); if (down) put(false, 0); else end(null); }
    };
    root.onclick = (e) => {
      const i = cards.indexOf(e.target.closest('.case'));
      if (i >= 0) { if (i === at) start(); else move(i); } else if (e.target.closest('.go')) { put(true, 0); start(); } else if (e.target.closest('.again')) { put(true, 1); start(); } else if (e.target.closest('.back')) end(null);
    };
    root.onpointermove = (e) => { if (!(e.movementX || e.movementY)) return; if (e.target.closest('.go')) put(true, 0); else if (e.target.closest('.again')) put(true, 1); };
    document.addEventListener('keydown', key, true);
  });
}

export function closeCases() { inked = 0; cancelAnimationFrame(raf); root.classList.add('hidden'); root.classList.remove('on', 'going'); }
