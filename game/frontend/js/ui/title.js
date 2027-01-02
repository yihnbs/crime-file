// 「상장 전야」 첫 화면: 사건 고르기에서 이 사건을 맡으면 나온다. (게임 전체의 메인 화면은 home.js)
// 눈 내리는 밤 도시에 로고와 메뉴가 바로 뜨고, 그 뒤로 주가가 오르다 심전도처럼 튀고 멎는다. 도시의 불이 꺼지고 사옥 12층만 남는다.
// 그림은 640×360 도트 (design/art_v2/title.py 가 만든다). 여기서는 눈·구름·불빛·주가 선만 움직인다.
import { sfx, bgm } from '../audio.js';
import { LANG, tr } from '../i18n.js';
import { choose } from './home.js';
import { letters } from './kit.js';

const W = 640;
const H = 360;
const root = document.getElementById('title');
const cv = root.querySelector('canvas');
const g = cv.getContext('2d');
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const clamp = (v) => Math.max(0, Math.min(1, v));

const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const bayer = (x, y) => (B4[(y & 3) * 4 + (x & 3)] + 0.5) / 16;     // 색을 섞는 대신 점 무늬로 섞는다

// 고정 시드 난수 (매번 같은 주가)
let seed = 31;
const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

function layer(paint) {
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  paint(c.getContext('2d')); return c;
}

// ---------------------------------------------------------------- 그림 불러오기 
const NAMES = ['sky', 'clouds', 'far', 'mid0', 'mid1', 'tower', 'near', 'logo'];
const LOGO = { x: 21, y: 29, dot: 3 };                             // dot: 로고의 도트 한 칸
const A = {};
let map = { room: [0, 0, 0, 0], beacons: [], lights: [] };
let logoStep = [];
let glow = null;
const ready = (async () => {
  await Promise.all([
    ...NAMES.map(async (n) => { const im = new Image(); im.src = `assets/title/${n}.png`; await im.decode(); A[n] = im; }),
    fetch('assets/title/title.json').then((r) => r.json()).then((j) => { map = j; }),
  ]);
  // 로고는 도트가 한 칸씩 찍히며 16번에 걸쳐 나타난다. 한국어가 아니면 다른 사건 첫 화면처럼 도트 글씨(letters)로 그린다
  const logo = LANG.id === 'ko'
    ? A.logo
    : await letters(tr('case.ipo'), { k: 4, lean: 0, fill: '#fbf6e8', edge: '#8b2439', shade: '#04060f' });
  const lx = LOGO.x;
  const ly = LANG.id === 'ko' ? LOGO.y : LOGO.y + Math.round((A.logo.height - logo.height) / 2);
  root.querySelector('.en')?.classList.toggle('hidden', LANG.id !== 'ko');
  logoStep = Array.from({ length: 17 }, (_, k) => layer((c) => {
    c.drawImage(logo, lx, ly);
    const d = LOGO.dot;
    for (let y = 0; y < logo.height / d; y++) for (let x = 0; x < logo.width / d; x++) if (bayer(x, y) > k / 16) c.clearRect(lx + x * d, ly + y * d, d, d);
  }));
  // 12층 창에서 새어 나오는 빛
  const [rx, ry, rw, rh] = map.room;
  glow = layer((c) => {
    c.fillStyle = 'rgba(255, 176, 92, .34)';
    for (let y = ry - 30; y < ry + rh + 30; y++) {
      for (let x = rx - 34; x < rx + rw + 34; x++) {
        const d = Math.hypot(Math.max(rx - x, 0, x - rx - rw + 1), Math.max(ry - y, 0, y - ry - rh + 1));
        if (d > 0 && 0.62 * (1 - d / 28) > bayer(x, y)) c.fillRect(x, y, 1, 1);
      }
    }
  });
})().catch((e) => console.warn('타이틀 그림을 못 불러왔다', e));

// ---------------------------------------------------------------- 불빛, 눈
const GLOW = ['#5d78bd', '#8ea8e2', '#c9d8f7'];
const DEPTH = [[90, 9, 1, '#4f679f'], [70, 17, 1, '#9fb4e2'], [34, 30, 2, '#eaf0fd']];     // [개수, 빠르기, 크기, 색] 먼 눈일수록 느리고 어둡다
const snow = DEPTH.map(([n, v]) => Array.from({ length: n }, () => ({ x: Math.random() * W, y: Math.random() * H, v: v * (0.8 + Math.random() * 0.5), p: Math.random() * 6 })));

function drawSnow(k, dt, t) {
  const [, v, size, col] = DEPTH[k];
  g.fillStyle = col;
  for (const f of snow[k]) {
    f.y += f.v * dt; f.x += (v * 0.22 + Math.sin(t * 0.7 + f.p) * v * 0.16) * dt;
    if (f.y > H) { f.y = -2; f.x = Math.random() * W; }
    if (f.x > W) f.x -= W;
    g.fillRect(Math.round(f.x), Math.round(f.y), size, size);
  }
}

function drawLights(n, s) {
  map.lights.forEach(([l, x, y, w, h, c], i) => {
    if (l !== n) return;
    const order = ((i * 73) % 101) / 101;                           // 꺼지는 순서. 몇 집은 끝까지 켜져 있다
    if (order < 0.8 && s.dark > order / 0.8) return;
    if (Math.sin(s.t * 0.21 + i * 7.3) > 0.985) return;             // 가끔 누가 불을 껐다 켠다
    g.fillStyle = GLOW[c]; g.fillRect(x, y, w, h);
  });
}

function drawRoom(s) {
  const [x, y, w, h] = map.room;
  g.drawImage(glow, 0, 0);
  g.fillStyle = '#ffc879'; g.fillRect(x, y, w, h);
  g.fillStyle = '#ffe6b0'; g.fillRect(x + 1, y + 1, w - 2, 3);
  g.fillStyle = '#d98f4a'; g.fillRect(x, y + h - 1, w, 1); g.fillRect(x + 9, y, 1, h);
  if (s.flat) return;
  g.fillStyle = '#2a1626';                                          // 창가에 선 사람. 심전도가 멎으면 없다
  g.fillRect(x + 12, y + 2, 2, 2); g.fillRect(x + 11, y + 4, 4, 5);
}

function drawBeacons(t) {
  map.beacons.forEach(([x, y], i) => {
    const on = (t * 0.55 + i * 0.37) % 1 < 0.5;
    g.fillStyle = on ? '#ff4d55' : '#571a26'; g.fillRect(x, y, 1, 1);
    if (on) { g.fillStyle = 'rgba(255, 77, 85, .4)'; g.fillRect(x - 1, y, 3, 1); g.fillRect(x, y - 1, 1, 3); }
  });
}

// 굴뚝 김
function drawSteam(t) {
  for (let i = 0; i < 7; i++) {
    const k = (t * 0.16 + i / 7) % 1; const x = 347 + Math.sin(k * 5 + i) * 2 + k * 13; const y = 309 - k * 30; const r = 2 + k * 4;
    g.fillStyle = k < 0.4 ? '#6d82b8' : '#465c94';
    for (let yy = -r; yy <= r; yy++) for (let xx = -r; xx <= r; xx++) if (xx * xx + yy * yy <= r * r && (1 - k) * 0.7 > bayer(Math.round(x + xx), Math.round(y + yy))) g.fillRect(Math.round(x + xx), Math.round(y + yy), 1, 1);
  }
}

// ---------------------------------------------------------------- 주가 → 심전도
// 오르는 주가 끝에서 심전도처럼 크게 튀고, 붉은 일직선으로 멎는다. 그려 온 주가도 그 선으로 내려앉는다
const FLAT = 158;
const SPIKE = 372;                                                  // 여기부터 심전도
const END = SPIKE + 44;
const CHART = (() => {
  const key = []; let y = 236;
  for (let x = 0; x <= SPIKE; x += 6) { y += (FLAT + 6 - 236) / (SPIKE / 6) + (rnd() - 0.5) * 9; key.push([x, y]); }
  key[key.length - 1][1] = FLAT;
  key.push([SPIKE + 8, FLAT], [SPIKE + 14, FLAT - 10], [SPIKE + 18, FLAT + 14], [SPIKE + 25, FLAT - 66], [SPIKE + 32, FLAT + 42], [SPIKE + 38, FLAT - 5], [END, FLAT]);
  const ys = new Float32Array(END + 1);
  for (let i = 0; i + 1 < key.length; i++) { const [x0, y0] = key[i]; const [x1, y1] = key[i + 1]; for (let x = x0; x <= x1; x++) ys[x] = y0 + ((y1 - y0) * (x - x0)) / (x1 - x0); }
  return ys;
})();

function drawChart(s) {        // chart: 0..1 그린 정도, 1..2 일직선이 오른쪽 끝까지. fall: 0..1 내려앉은 정도
  const head = Math.floor(s.chart <= 1 ? s.chart * END : END + (s.chart - 1) * (W - END));
  let prev = null;
  for (let x = 0; x <= head && x < W; x++) {
    const raw = x <= END ? CHART[x] : FLAT;
    const y = Math.round(FLAT + (raw - FLAT) * (1 - s.fall));
    const red = x >= SPIKE || s.fall > 0;
    const top = prev === null ? y : Math.min(prev, y); const h = Math.abs((prev ?? y) - y) + 1;
    if (!red) {                                                     // 주가 아래로 옅게 깔리는 점 무늬
      g.fillStyle = '#5d78bd';
      for (let k = 2; k < 34; k++) if (0.42 * (1 - k / 34) > bayer(x, y + k)) g.fillRect(x, y + k, 1, 1);
    }
    g.fillStyle = red ? 'rgba(255, 60, 74, .28)' : 'rgba(201, 216, 247, .2)'; g.fillRect(x, top - 1, 1, h + 3);
    g.fillStyle = red ? '#ff4d55' : '#e6ecfb'; g.fillRect(x, top, 1, h + (red ? 0 : 1));
    prev = y;
  }
  if (head > 0 && head < W) {
    const y = Math.round(head <= END ? CHART[head] : FLAT);
    g.fillStyle = 'rgba(255, 255, 255, .3)'; g.fillRect(head - 3, y - 3, 7, 7);
    g.fillStyle = '#fff'; g.fillRect(head - 1, y - 1, 3, 3);
  }
}

// ---------------------------------------------------------------- 연출
let raf = 0;
let state = {};

function frame(now, last) {
  const dt = Math.min(0.05, (now - last) / 1000);
  const s = state;
  s.t += dt;
  if (s.flat) { s.dark = clamp(s.dark + dt / 3.2); s.fall = clamp(s.fall + dt / 0.7); }
  if (s.logoOn) s.logo = clamp(s.logo + dt / 1.8);
  if (glow) {
    g.drawImage(A.sky, 0, 0);
    const cx = -Math.round((s.t * 2.2) % (W * 2)); g.drawImage(A.clouds, cx, 18); g.drawImage(A.clouds, cx + W * 2, 18);
    g.drawImage(A.far, 0, 0);
    drawSnow(0, dt, s.t);
    g.drawImage(A.mid0, 0, 0); drawLights(0, s);
    g.drawImage(A.mid1, 0, 0); drawLights(1, s);
    drawSnow(1, dt, s.t);
    if (s.chart > 0) drawChart(s);
    g.drawImage(A.tower, 0, 0); drawLights(2, s); drawRoom(s); drawBeacons(s.t);
    drawSteam(s.t);
    g.drawImage(A.near, 0, 0);
    if (s.logo > 0) g.drawImage(logoStep[Math.round(s.logo * 16)], 0, 0);
    drawSnow(2, dt, s.t);
  }
  raf = requestAnimationFrame((n) => frame(n, now));
}

function tween(ms, fn) {
  return new Promise((r) => {
    const t0 = performance.now();
    const step = (n) => {
      const k = clamp((n - t0) / ms);
      fn(k);
      if (k < 1 && !skipped) requestAnimationFrame(step); else r();
    };
    requestAnimationFrame(step);
  });
}

let skipped = false;                              // 메뉴에서 골랐다. 뒤에서 흐르던 연출을 그만둔다
async function sleep(ms) { const t0 = performance.now(); while (!skipped && performance.now() - t0 < ms) await wait(30); }

/** 로고 뒤에서 한 번 흐르는 연출: 주가가 오르다가 심전도처럼 튀고 멎는다. 도시 불이 꺼지고 오르골이 나온다 */
async function story() {
  await sleep(1400);
  // 그래프가 그려지는 동안 심전도 모니터처럼 '삑… 삑…' (주가가 오를수록 빨라진다)
  let lastBeep = -1;
  const BEEPS = [0.06, 0.24, 0.4, 0.53, 0.64, 0.73, 0.8, 0.86, 0.91, 0.955];
  await tween(3200, (k) => {
    state.chart = k;
    const n = BEEPS.filter((b) => k >= b).length - 1;
    if (n > lastBeep) { lastBeep = n; sfx.blip(); }
  });
  if (!skipped) sfx.blip();
  await tween(700, (k) => { state.chart = 1 + k; });     // 크게 튀고 멎는다
  if (skipped) return;
  sfx.flatline(3.4); state.flat = true;
  await sleep(3400);                                     // 삐이이— 가 잦아들 때까지
  if (!skipped) bgm('title');
}

/** 로고와 메뉴가 바로 뜨고, 고른 것의 id를 돌려준다. items 는 home.js 의 choose 와 같다 */
export async function titleScreen(items) {
  skipped = false;
  state = { t: 0, chart: 0, fall: 0, dark: 0, logo: 0, logoOn: true, flat: false };
  root.classList.remove('hidden');
  await ready;
  cancelAnimationFrame(raf);
  raf = requestAnimationFrame((n) => frame(n, n));
  const chosen = choose(root, items);
  await wait(50);
  root.classList.add('on');
  story();
  const id = await chosen;
  skipped = true;
  return id;
}

export function stopTitle() {
  cancelAnimationFrame(raf);
  root.classList.remove('on');
}
