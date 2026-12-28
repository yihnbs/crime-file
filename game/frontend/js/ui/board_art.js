// 추리 보드의 도트 그림: 나무 틀, 코르크판, 종류마다 다른 종이, 얼굴·현장 사진, 압정, 실. 전부 코드로 찍는다.
// 종이는 도트 한 칸을 2점으로 그린다 → 글과 종이는 굵은 도트, 사진만 두 배 곱다 (흉상 그림이 1:1 로 들어간다).
// 빨강은 압정과 실에만 쓴다.
import { BUST } from '../busts.js';
import { boundsOf } from '../glow2d.js';
import { PLACES } from '../places.js';
import { WORLD } from './board_plan.js';
import { thing } from './things.js';

const IVORY = '#f1ede2'; const LIGHT = '#fffdf6'; const SHADE = '#cfc7b4'; const EDGE = '#a89f8d'; const INK = '#141a33'; const FADED = '#9a9486';
const BLUE = ['#dbe3f3', '#f2f6ff', '#aebcdc', '#8494bd'];      // 증언 쪽지
const RED = { hi: '#ff9d97', on: '#ff4d55', low: '#a8263f', dim: '#7d2f49' };
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]; const bayer = (x, y) => (BAYER[(y & 3) * 4 + (x & 3)] + 0.5) / 16;

function seeded(text) { let h = 2166136261; for (const c of text) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return () => { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); return ((h ^= h >>> 16) >>> 0) / 4294967296; }; }
const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
const image = (src) => { const im = new Image(); im.src = src; return im.decode().then(() => im); };
const cache = {}; const load = (src) => (cache[src] ||= image(src));

// ------------------------------------------------------------------ 판
/** 밤의 코르크판. 가운데만 스탠드 불빛이 도트로 번진다 */
export function cork(cv) {
  const [w, h] = WORLD; cv.width = w; cv.height = h; const g = cv.getContext('2d'); const d = g.createImageData(w, h); const px = new Uint32Array(d.data.buffer); const rnd = seeded('cork');
  const rgb = (s) => 0xff000000 | (parseInt(s.slice(5, 7), 16) << 16) | (parseInt(s.slice(3, 5), 16) << 8) | parseInt(s.slice(1, 3), 16);
  const TONE = ['#0a1028', '#0f1736', '#141e44', '#1b2752', '#243262'].map(rgb); const SPECK = ['#060a1c', '#31427a', '#4a3b4d', '#6d5350'].map(rgb);
  const grid = (n) => { const c = Math.ceil(w / n) + 2; const v = Float32Array.from({ length: c * (Math.ceil(h / n) + 2) }, rnd); return (x, y) => { const a = x / n; const b = y / n; const i = a | 0; const j = b | 0; const u = a - i; const k = b - j; const at = (p, q) => v[q * c + p]; return (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - k) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * k; }; };
  const big = grid(9); const small = grid(3);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const lamp = Math.max(0, 1 - Math.hypot((x - w / 2) / 560, (y - h / 2) / 320)); const v = lamp * 2.1 + (big(x, y) - 0.5) * 1.3 + (small(x, y) - 0.5) * 1.5 + 0.7;
    px[y * w + x] = TONE[Math.max(0, Math.min(4, Math.floor(v + bayer(x, y) * 0.9)))];
  }
  for (let i = 0; i < 9000; i++) { const x = (rnd() * (w - 3)) | 0; const y = (rnd() * (h - 2)) | 0; const c = SPECK[rnd() < 0.45 ? 0 : rnd() < 0.3 ? 1 : rnd() < 0.7 ? 2 : 3];   // 코르크 알갱이
    px[y * w + x] = c; if (rnd() < 0.5) px[y * w + x + 1] = c; if (rnd() < 0.2) px[(y + 1) * w + x] = c; }
  g.putImageData(d, 0, 0);
  for (let i = 0; i < 70; i++) { const x = (rnd() * w) | 0; const y = (rnd() * h) | 0; g.fillStyle = '#060a1c'; g.fillRect(x, y, 2, 2); g.fillStyle = '#31427a'; g.fillRect(x, y + 2, 2, 1); }   // 예전 압정 자국
}

/** 나무 틀 (640×360). 안쪽 판 위로 그림자가 진다 */
export function frame(cv, [l, t, r, b]) {
  const w = 640; const h = 360; cv.width = w; cv.height = h; const g = cv.getContext('2d'); const rnd = seeded('wood'); const box = (c, x, y, a, d) => { g.fillStyle = c; g.fillRect(x, y, a, d); };
  box('#0b1026', 0, 0, w, t); box('#0b1026', 0, h - b, w, b); box('#0b1026', 0, 0, l, h); box('#0b1026', w - r, 0, r, h);
  for (let i = 0; i < 150; i++) { const top = rnd() < 0.5; box(rnd() < 0.6 ? '#121a3a' : '#070b1c', (rnd() * w) | 0, top ? 2 + ((rnd() * (t - 5)) | 0) : h - b + 3 + ((rnd() * (b - 5)) | 0), 8 + ((rnd() * 50) | 0), 1); }
  box('#2a3a70', 0, 0, w, 1); box('#050817', 0, h - 1, w, 1); box('#04060f', l - 1, t - 1, w - l - r + 2, 1); box('#04060f', l - 1, t - 1, 1, h - t - b + 2); box('#2a3a70', l - 1, h - b, w - l - r + 2, 1); box('#22315f', w - r, t - 1, 1, h - t - b + 2);
  for (let y = 0; y < 7; y++) for (let x = l; x < w - r; x++) if (bayer(x, y) > y / 7) box('rgba(4,6,15,.6)', x, t + y, 1, 1);
  for (let x = 0; x < 5; x++) for (let y = t; y < h - b; y++) if (bayer(x, y) > x / 5) box('rgba(4,6,15,.6)', l + x, y, 1, 1);
}

// ------------------------------------------------------------------ 종이
/** 종이 한 장. kind: slip 영수증 · memo 뜯은 쪽지 · print 기록지 · photo 폴라로이드 · file 서류 · say 증언 · face 인물 사진.
 *  돌려주는 캔버스는 그림자 몫(오른쪽 3칸, 아래 4칸)만큼 크다. torn: 들통난 증언 (찢어져 어긋난다) */
export function paper(kind, w, h, seed, { torn = false } = {}) {
  const cv = canvas((w + 3) * 2, (h + 4) * 2); const g = cv.getContext('2d'); g.imageSmoothingEnabled = false; g.scale(2, 2); const rnd = seeded(seed + kind);
  const lean = kind === 'say' || kind === 'print' ? 0 : Math.round(rnd() * 2 - 1); const [base, light, shade, edge] = kind === 'say' ? BLUE : [IVORY, LIGHT, SHADE, EDGE];
  const bite = Array.from({ length: w + 2 }, () => rnd()); const rip = Array.from({ length: h + 2 }, (_, y) => w * 0.5 + Math.sin(y * 0.55) * 3 + (rnd() - 0.5) * 3 - (y - h / 2) * 0.35);
  const body = (x, y) => {
    if (x < 0 || y < 0 || x >= w || y >= h) return false;
    const skew = Math.round((lean * (y - h / 2)) / h); if (x - skew < (lean ? 1 : 0) || x - skew >= w - (lean ? 1 : 0)) return false;
    if (kind === 'slip') { const t = x % 6; if (y >= h - 4 + Math.abs(t - 3) || y < 1 + (x % 2 ? 0 : 1)) return false; }
    if (kind === 'memo' && y < 2 + bite[x] * 2.4 + (x % 9 === 4 ? 1 : 0)) return false;
    if (kind === 'file' && x + (h - y) > w + h - 9 && y < 9) return false;
    if (kind === 'say' && x + y > w + h - 9) return false;
    return true;
  };
  const on = torn ? (x, y) => { const cut = rip[Math.max(0, Math.min(h, y))]; return x < cut - 1 ? body(x, y) : x > cut + 1 ? body(x, y - 2) : false; } : body;
  const dot = (c, x, y, a = 1, b = 1) => { g.fillStyle = c; g.fillRect(x, y, a, b); }; const ink = (c, x, y, a = 1) => { for (let i = 0; i < a; i++) if (on(x + i, y)) dot(c, x + i, y); };
  for (let y = 0; y < h + 4; y++) for (let x = 0; x < w + 3; x++) {
    if (!on(x, y)) { if (on(x - 2, y - 3) || on(x - 1, y - 2)) dot('rgba(4,6,15,.62)', x, y); continue; }
    const lo = !on(x, y + 1) || !on(x + 1, y); const hi = !on(x, y - 1) || !on(x - 1, y);
    dot(lo ? edge : hi ? light : y > h - 6 && bayer(x, y) < 0.3 ? shade : base, x, y);
  }
  for (let i = 0; i < (w * h) / 170; i++) ink(shade, 3 + ((rnd() * (w - 6)) | 0), 3 + ((rnd() * (h - 6)) | 0), rnd() < 0.3 ? 2 : 1);
  if (kind === 'memo') { for (let y = 17; y < h - 5; y += 11) ink('#b9c4de', 4, y, w - 8); for (let y = 6; y < h - 3; y++) ink('#c9d2e8', 11, y); }
  if (kind === 'print') {
    for (let y = 5; y < h - 4; y++) if (((y / 11) | 0) % 2) ink('#dde4f1', 7, y, w - 14);
    for (let y = 5; y < h - 4; y += 7) for (const x of [2, w - 5]) { dot('#141d42', x, y, 3, 3); dot('#0a1028', x, y, 3, 1); }
    for (let y = 1; y < h - 1; y += 2) { ink(SHADE, 6, y); ink(SHADE, w - 7, y); }
  }
  if (kind === 'slip') { for (let x = 5; x < w - 5; x += 3) ink(FADED, x, h - 27, 2); for (let i = 0; i < 2; i++) { ink(FADED, 6, h - 23 + i * 4, 10 + ((rnd() * 14) | 0)); ink(INK, w - 18, h - 23 + i * 4, 12); } for (let x = 7; x < w - 8; x++) if (rnd() < 0.56) for (let y = 0; y < 6; y++) ink(INK, x, h - 14 + y); }
  if (kind === 'file') {
    for (let k = 0; k < 9; k++) dot(k ? SHADE : EDGE, w - 9, k, 1 + k, 1);
    for (const [c, o] of [['rgba(4,6,15,.3)', 1], ['#56639a', 0]]) for (const [x, y, a, b] of [[7, 1, 5, 1], [6, 2, 1, 11], [12, 2, 1, 9], [7, 13, 3, 1], [10, 5, 1, 8], [9, 4, 1, 1], [8, 5, 1, 6]]) dot(c, x + o, y + o, a, b);   // 클립
    for (let i = 0; i < 3; i++) ink(FADED, 7, h - 17 + i * 4, i === 2 ? ((w * 0.32) | 0) : w - 38 + ((rnd() * 8) | 0)); for (const [x, y, a, b] of [[0, 0, 18, 1], [0, 11, 18, 1], [0, 0, 1, 12], [17, 0, 1, 12]]) dot('#6f7fb0', w - 25 + x, h - 18 + y, a, b); dot('#6f7fb0', w - 21, h - 14, 10, 1); dot('#6f7fb0', w - 20, h - 11, 8, 1);
  }
  if (kind === 'say') { for (let k = 0; k < 9; k++) if (!torn) { dot(shade, w - 9 + (8 - k), h - 9 + k - 0, 1, 1); for (let x = w - 9; x < w - 9 + (8 - k); x++) dot(k ? '#c6d1ea' : edge, x, h - 9 + k); } }
  return cv;
}

/** 사진 자리에 그림을 얹는다. r = 종이 위 자리 [x, y, w, h] (도트 칸) */
export async function photo(cv, card, r) {
  const [x, y, w, h] = r.map((v) => v * 2); const g = cv.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.imageSmoothingEnabled = false;
  g.fillStyle = '#04060f'; g.fillRect(x - 2, y - 2, w + 4, h + 4); g.fillStyle = '#1b2752'; g.fillRect(x, y, w, h);
  if (card.type === 'person') {
    for (let j = 0; j < h; j += 2) for (let i = 0; i < w; i += 2) if (bayer(i / 2, j / 2) > 0.35 + (j / h) * 0.7) { g.fillStyle = '#31427a'; g.fillRect(x + i, y + j, 2, 2); }
    // 머리부터 어깨까지 담기게 줄여서 다시 도트로 다듬는다. 흉상 도트가 없는 사람(피해자)은 초상화에서
    const b = BUST[card.id]; const im = await load(b ? `assets/bust_${card.id}.png` : 'assets/portraits/jaegyeong_normal.png'); const [mid, top, tall] = b ? [b[0] / 2, 0, 158] : [256, 20, 318];
    const s = tall / h; const t = canvas(w, h); const c = t.getContext('2d'); c.imageSmoothingQuality = 'high'; const sw = Math.min(w * s, mid * 2); c.drawImage(im, mid - sw / 2, top, sw, tall, (w - sw / s) / 2, 2, sw / s, h);
    const d = c.getImageData(0, 0, w, h); for (let i = 0; i < d.data.length; i += 4) { d.data[i + 3] = d.data[i + 3] > 120 ? 255 : 0; for (let k = 0; k < 3; k++) d.data[i + k] = Math.min(255, Math.round((d.data[i + k] * 1.02) / 17) * 17); } c.putImageData(d, 0, 0); g.drawImage(t, x, y);
    if (card.big) for (let i = 0; i < 24; i++) for (let k = 0; k < 7; k++) { g.fillStyle = k === 0 || k === 6 ? '#3a4470' : '#0a0e20'; g.fillRect(x + w + 8 - 48 + (i + k) * 2, y - 10 + i * 2, 2, 2); }   // 영정의 검은 띠
    return;
  }
  const corners = () => { g.fillStyle = 'rgba(255,253,246,.9)'; for (const [a, c, e, f] of [[4, 4, 10, 2], [4, 4, 2, 10], [w - 14, h - 6, 10, 2], [w - 6, h - 14, 2, 10]]) g.fillRect(x + a, y + c, e, f); };   // 증거 사진의 귀퉁이 표시
  // 아는 물건이면 가까이서 찍은 도트 그림으로, 아니면 그 물건이 있는 배경에서 그 언저리를 오려 낸다
  const near = thing(card.name, w / 2, h / 2); if (near) { g.drawImage(near, x, y, w, h); corners(); return; }
  const place = Object.keys(PLACES).find((id) => PLACES[id].spots.some((s) => s.id === card.spot)); const b = boundsOf(card.spot); if (!place || !b) return;
  const [bg, fg] = await Promise.all([load(`assets/${place}_bg.png`), load(`assets/${place}_fg.png`)]); const k = [4, 3, 2].find((n) => (b.w + 6) * n <= w && (b.h + 4) * n <= h) ?? 2; const sw = w / k; const sh = h / k;
  const sx = Math.round(Math.max(0, Math.min(320 - sw, b.x + b.w / 2 - sw / 2))); const sy = Math.round(Math.max(0, Math.min(180 - sh, b.y + b.h / 2 - sh / 2)));
  g.filter = 'brightness(1.9) saturate(.9)'; for (const im of [bg, fg]) g.drawImage(im, sx, sy, sw, sh, x, y, w, h); g.filter = 'none';
  corners();
}

// ------------------------------------------------------------------ 압정과 실
export function pin(g, x, y) {
  const d = (c, a, b, w = 1, h = 1) => { g.fillStyle = c; g.fillRect(x + a, y + b, w, h); };
  d('rgba(4,6,15,.5)', 0, 4, 5, 1); d('rgba(4,6,15,.5)', 1, 5, 5, 1); d('#5c1530', -2, -3, 5, 7); d('#5c1530', -3, -2, 7, 5); d(RED.on, -2, -2, 5, 5); d(RED.low, -2, 2, 5, 1); d(RED.low, 2, -1, 1, 4); d('#ffd9d4', -1, -2, 2, 1); d('#ffd9d4', -1, -1);
}

/** a에서 b로 늘어진 실. sag: 처진 깊이. look: 'dim' 저절로 이어진 실 · 'lit' 고른 카드의 실 · 'mine' 내가 이은 실 */
export function thread(g, a, b, sag, look) {
  const n = Math.max(2, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) + sag)); const at = [];
  for (let i = 0; i <= n; i++) { const t = i / n; const x = Math.round(a[0] + (b[0] - a[0]) * t); const y = Math.round(a[1] + (b[1] - a[1]) * t + sag * 4 * t * (1 - t)); const p = at.at(-1); if (!p || p[0] !== x || p[1] !== y) at.push([x, y]); }
  const fat = look === 'mine'; g.fillStyle = 'rgba(4,6,15,.45)'; for (const [x, y] of at) g.fillRect(x + 1, y + (fat ? 4 : 3), 1, 1);
  if (fat) { g.fillStyle = RED.low; for (const [x, y] of at) g.fillRect(x, y, 2, 2); }
  g.fillStyle = look === 'dim' ? RED.dim : RED.on; for (const [x, y] of at) g.fillRect(x, y, fat ? 2 : 1, 1);
  if (fat) { g.fillStyle = RED.hi; for (let i = 0; i < at.length; i += 5) g.fillRect(at[i][0], at[i][1], 1, 1); }
}
