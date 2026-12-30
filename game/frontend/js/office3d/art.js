// 직접 그리는 도트 그림들: 모니터 화면, 화이트보드, 시계, 서류, 외투, 표지판, 창밖 건물 …
// 모두 paint(g, w, h, rnd) 이고 w×h 는 그 면이 화면에서 차지하는 픽셀 수다. 각도가 바뀌어도 그 크기에 맞춰 다시 그린다.
import { shade } from './paint.js';

export const P = (key, fn) => Object.assign((g, w, h, r) => fn(g, w, h, r), { key });

// ------------------------------------------------------------------ 도트 글씨
const buf = document.createElement('canvas'); buf.width = 320; buf.height = 40;
const bx = buf.getContext('2d', { willReadFrequently: true });
const FONT = { big: ['bold 12px Galmuri11', 12], mid: ['12px Galmuri11', 12], small: ['10px Galmuri9', 10] };
/** 글씨를 번짐 없는 점 목록으로. {w, h, dots:[[x,y]…]} */
export function glyphs(str, font = 'mid') {
  const [f, size] = FONT[font];
  bx.clearRect(0, 0, 320, 40); bx.font = f; bx.textBaseline = 'top'; bx.fillStyle = '#fff'; bx.fillText(str, 2, 4);
  const { data } = bx.getImageData(0, 0, 320, 40); const dots = []; let [x0, y0, x1, y1] = [999, 999, 0, 0];
  for (let y = 0; y < 40; y++) for (let x = 0; x < 320; x++) if (data[(y * 320 + x) * 4 + 3] > 120) { dots.push([x, y]); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  return { w: Math.max(1, x1 - x0 + 1), h: Math.max(1, y1 - y0 + 1), dots: dots.map(([x, y]) => [x - x0, y - y0]), size };
}
export function write(g, str, x, y, c, font, k = 1) {
  const t = glyphs(str, font);
  for (const [a, b] of t.dots) g.r(x + a * k, y + b * k, k, k, c);
  return t.w * k;
}
export const mid = (g, w, h, str, c, font) => { const t = glyphs(str, font); write(g, str, (w - t.w) >> 1, (h - t.h) >> 1, c, font); };
export const line = (g, x0, y0, x1, y1, c, t = 1) => { const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0), 1); for (let i = 0; i <= n; i++) g.r(x0 + ((x1 - x0) * i) / n, y0 + ((y1 - y0) * i) / n, t, t, c); };

/** 글씨 간판. 글자 크기에 딱 맞는 폭·높이(px)도 같이 준다 */
export const plate = (str, { bg = '#dfe4ee', fg = '#1c2338', font = 'mid', pad = [4, 3], edge = '#9aa3b8' } = {}) => {
  const t = glyphs(str, font); const w = t.w + pad[0] * 2; const h = t.h + pad[1] * 2;
  return { w, h, paint: P(`plate_${str}_${bg}`, (g, W, H) => { g.r(0, 0, W, H, edge); g.r(1, 1, W - 2, H - 2, bg); mid(g, W, H, str, fg, font); }) };
};

// ------------------------------------------------------------------ 바닥·벽
export const carpet = P('carpet', (g, w, h, r) => {
  const nx = 20; const nz = 8;   // 월드 16단위 타일 (2D 맵과 같은 크기)
  const C = ['#616a87', '#5a6380']; const D = ['#4e5775', '#48516e'];   // 통로는 밝은 타일, 책상 구역은 어두운 타일
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const x0 = Math.round((i * w) / nx); const x1 = Math.round(((i + 1) * w) / nx); const y0 = Math.round((j * h) / nz); const y1 = Math.round(((j + 1) * h) / nz);
    const c = (i > 2 && i < 12 && j > 0 && j < 5 ? D : C)[(i + j) & 1]; g.r(x0, y0, x1 - x0, y1 - y0, c);
    for (let k = 0; k < (x1 - x0) * (y1 - y0) * 0.07; k++) g.r(x0 + r() * (x1 - x0), y0 + r() * (y1 - y0), 1, 1, shade(c, r() < 0.5 ? 0.09 : -0.12));
    g.r(x0, y0, x1 - x0, 1, shade(c, -0.24)); g.r(x0, y0, 1, y1 - y0, shade(c, -0.24));
  }
});
export const rug = P('rug', (g, w, h, r) => { g.r(0, 0, w, h, '#3d4a5e'); for (let i = 0; i < w * h * 0.12; i++) g.r(r() * w, r() * h, 1, 1, r() < 0.5 ? '#465469' : '#354153'); for (const q of [2, 4]) { g.r(q, q, w - q * 2, 1, '#8d97a8'); g.r(q, h - 1 - q, w - q * 2, 1, '#8d97a8'); g.r(q, q, 1, h - q * 2, '#8d97a8'); g.r(w - 1 - q, q, 1, h - q * 2, '#8d97a8'); } });
export const plank = P('plank', (g, w, h, r) => {
  const n = 9;
  for (let j = 0; j < n; j++) {
    const y0 = Math.round((j * h) / n); const y1 = Math.round(((j + 1) * h) / n); let x = -((r() * 30) | 0);
    while (x < w) { const l = 26 + ((r() * 26) | 0); const c = shade('#938d94', r() * 0.16 - 0.1); g.r(x, y0, l, y1 - y0, c); g.r(x + l - 1, y0, 1, y1 - y0, '#5f5a66'); x += l; }
    g.r(0, y0, w, 1, '#6b6672');
  }
});
export const slab = P('slab', (g, w, h, r) => {
  g.r(0, 0, w, h, '#2a2f42'); g.r(0, 0, w, Math.max(1, h * 0.14), '#7d86a6'); g.r(0, h * 0.14, w, h * 0.22, '#1a1e2e');
  for (let x = 3; x < w; x += 14) g.r(x, h * 0.14, 2, h * 0.22, '#4d566f');
  g.r(0, h * 0.36, w, 1, '#59627e');
  for (let i = 0; i < w * h * 0.06; i++) g.r(r() * w, h * 0.42 + r() * h * 0.58, 1, 1, r() < 0.5 ? '#353b52' : '#20243a');
  g.r(0, h - 1, w, 1, '#0c0e18');
});
/** 벽지: 바닥에서 잰 높이로 밝기가 정해져서, 조각난 벽끼리도 이어진다 */
export const wall = (y0, H, base = '#878da6') => P(`wall_${y0}_${H}_${base}`, (g, w, h, r) => {
  for (let y = 0; y < h; y++) { const wy = y0 + H * (1 - (y + 0.5) / h); g.r(0, y, w, 1, shade(base, -0.2 + 0.2 * Math.min(1, wy / 40))); }
  for (let i = 0; i < w * h * 0.012; i++) g.r(r() * w, r() * h, 1, 1, shade(base, r() < 0.5 ? 0.06 : -0.24));
});

// ------------------------------------------------------------------ 벽에 걸린 것
/** 상장까지 며칠. 날이 바뀌면 이것이 적힌 그림만 다시 그린다 (scene.js 의 open) */
export const dday = { text: 'D-3' };
export const whiteboard = P('whiteboard', (g, w, h, r) => {
  g.r(0, 0, w, h, '#dde3ee');
  for (let i = 0; i < 26; i++) g.r(r() * w, r() * h, 3 + r() * 9, 1, '#d1d8e6');            // 덜 지워진 자국
  write(g, dday.text, 4, 3, '#2f5fb4', 'big', h > 34 ? 2 : 1);
  const s = h > 34 ? 2 : 1; const gx = Math.round(w * 0.44);
  write(g, 'IPO!', 4, 4 + 11 * s, '#cf3f49', 'big', 1);
  g.r(gx, 4, 1, h - 9, '#8b94ab'); g.r(gx, h - 6, w - gx - 5, 1, '#8b94ab');                  // 축
  const pts = [0.06, 0.12, 0.1, 0.3, 0.27, 0.48, 0.44, 0.7, 0.93];
  pts.slice(1).forEach((v, i) => { const X = (k) => gx + 2 + ((w - gx - 10) * k) / (pts.length - 1); const Y = (q) => h - 8 - (h - 15) * q; line(g, X(i), Y(pts[i]), X(i + 1), Y(v), '#d8434d', 2); });
  g.r(w - 11, 5, 5, 2, '#d8434d'); g.r(w - 8, 5, 2, 5, '#d8434d');
  for (let i = 0; i < 3; i++) { let x = 4; const y = h - 12 + i * 4; while (x < gx - 6) { const l = 2 + r() * 5; g.r(x, y, l, 1, i === 2 ? '#a9b2c8' : '#6c7694'); x += l + 2; } }   // 작은 메모
  [['#f0d873', w - 13, h - 15], ['#8fd6a2', w - 20, h - 12], ['#f0a5bb', w - 10, h - 9]].forEach(([c, x, y]) => { g.r(x, y, 6, 5, c); g.r(x, y + 4, 6, 1, shade(c, -0.25)); });
});
export const clock = P('clock', (g, w, h) => {
  const cx = (w - 1) / 2; const cy = (h - 1) / 2;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const q = Math.hypot((x - cx) / (w / 2), (y - cy) / (h / 2)); if (q <= 1) g.r(x, y, 1, 1, q > 0.84 ? '#20253a' : '#eceff6'); }
  for (let i = 0; i < 12; i += 3) { const a = (i / 12) * Math.PI * 2; g.r(cx + Math.sin(a) * w * 0.36, cy - Math.cos(a) * h * 0.36, 1, 1, '#5b6480'); }
  line(g, cx, cy, cx - Math.sin(0.17) * w * 0.24, cy - Math.cos(0.17) * h * 0.24, '#1b2136');          // 23시 40분
  line(g, cx, cy, cx - 0.866 * w * 0.33, cy + 0.5 * h * 0.33, '#d8434d');
});
export const poster = P('poster', (g, w, h) => { g.r(0, 0, w, h, '#27406e'); g.r(0, h * 0.62, w, h * 0.38, '#dfe6f2'); mid(g, w, h * 0.62, 'PAY', '#e8eefb', 'big'); g.r(3, h * 0.72, w - 6, 1, '#7f8cab'); g.r(3, h * 0.82, w * 0.6, 1, '#7f8cab'); });
export const cork = P('cork', (g, w, h, r) => {
  g.r(0, 0, w, h, '#8d95ab'); g.r(1, 1, w - 2, h - 2, '#9a8470');
  for (let i = 0; i < 7; i++) { const x = 3 + r() * (w - 14); const y = 3 + r() * (h - 13); const c = ['#e6e8ee', '#dfe6f5', '#efe3a4', '#e9c9d3'][i % 4]; g.r(x, y, 7 + r() * 4, 8 + r() * 3, c); g.r(x + 1, y + 3, 5, 1, '#8c94a8'); g.r(x + 1, y + 5, 4, 1, '#8c94a8'); g.r(x + 3, y, 1, 1, '#d8434d'); }
});

// ------------------------------------------------------------------ 모니터 화면 (전부 푸른빛 계열)
const scr = (key, bg, fn) => P(`scr_${key}`, (g, w, h, r) => { g.r(0, 0, w, h, '#12151f'); const o = { ...g, r: (x, y, a, b, c) => g.r(x + 1, y + 1, Math.min(a, w - 2 - x), Math.min(b, h - 2 - y), c) }; o.r(0, 0, w - 2, h - 2, bg); fn(o, w - 2, h - 2, r); });
export const SCREEN = {
  sheet: scr('sheet', '#94bcee', (g, w, h, r) => { g.r(0, 0, w, 2, '#2a5a9e'); for (let y = 4; y < h; y += 2) g.r(0, y, w, 1, '#739fd8'); for (let x = 5; x < w; x += 5) g.r(x, 2, 1, h, '#739fd8'); for (let i = 0; i < 9; i++) g.r(1 + ((r() * w) / 5 | 0) * 5, 3 + ((r() * h) / 2 | 0) * 2, 3, 1, '#4b6f9e'); g.r(6, 5, 4, 1, '#d8434d'); }),
  chat: scr('chat', '#1d3054', (g, w, h) => { g.r(0, 0, w * 0.28, h, '#152443'); for (let y = 1; y < h - 1; y += 3) { g.r(1, y, 2, 2, '#6f9ddc'); } for (let i = 0; i * 3 + 1 < h; i++) { const me = i % 3 === 1; g.r(me ? w * 0.6 : w * 0.34, 1 + i * 3, w * (me ? 0.34 : 0.4), 2, me ? '#9cc7ff' : '#cfe0f6'); } }),
  chart: scr('chart', '#0e2142', (g, w, h, r) => { for (let y = 3; y < h; y += 4) g.r(0, y, w, 1, '#1a3460'); let v = 0.25; for (let x = 1; x < w - 1; x += 2) { v = Math.min(0.9, v + r() * 0.13 - 0.035); g.r(x, h - h * v, 1, h * v, x % 6 === 1 ? '#c9e2ff' : '#5b9fec'); } }),
  mail: scr('mail', '#98bfee', (g, w, h) => { g.r(0, 0, w * 0.25, h, '#2a5a9e'); for (let y = 1; y < h; y += 3) { g.r(w * 0.32, y, w * 0.2, 1, '#38537c'); g.r(w * 0.56, y, w * 0.38, 1, '#86a4c9'); } }),
  code: scr('code', '#0d1830', (g, w, h, r) => { let ind = 0; for (let y = 1; y < h; y += 2) { ind = Math.max(0, Math.min(4, ind + ((r() * 3) | 0) - 1)); let x = 1 + ind * 2; const n = 1 + ((r() * 3) | 0); for (let i = 0; i < n && x < w - 2; i++) { const l = 2 + r() * (w * 0.28); g.r(x, y, l, 1, ['#7cc3ff', '#d8e6fb', '#8fa7ff', '#7fd9c6'][(r() * 4) | 0]); x += l + 1; } } }),
  lock: scr('lock', '#16305c', (g, w, h) => { g.r(0, h * 0.6, w, h, '#0f2446'); g.r(w * 0.3, h * 0.28, w * 0.4, 2, '#cfe2ff'); g.r(w * 0.38, h * 0.55, w * 0.24, 1, '#7ea9e6'); }),
  off: scr('off', '#1e2740', (g, w, h) => { g.r(0, 0, w, 1, '#33405f'); for (let i = 0; i < h * 0.7; i++) g.r(w * 0.62 + i, i, 2, 1, '#3a4869'); }),
};
export const monitorBack = P('monitorBack', (g, w, h) => { g.r(0, 0, w, h, '#2b3042'); g.r(0, 0, w, 1, '#565f7c'); g.r(0, h - 2, w, 2, '#1c2030'); g.r((w >> 1) - 1, h >> 1, 3, 2, '#5d6785'); for (let x = 3; x < w - 3; x += 2) g.r(x, h - 4, 1, 1, '#1a1e2c'); });
export const keyboard = P('keyboard', (g, w, h) => { g.r(0, 0, w, h, '#c3c9d8'); for (let y = 1; y < h - 1; y += 2) for (let x = 1; x < w - 1; x += 2) g.r(x, y, 1, 1, '#7f88a0'); });
export const keyboardDev = P('keyboardDev', (g, w, h) => { g.r(0, 0, w, h, '#1b2030'); for (let y = 1; y < h - 1; y += 2) for (let x = 1; x < w - 1; x += 2) g.r(x, y, 1, 1, (x + y) % 7 === 0 ? '#74a6e8' : '#6b7593'); });

// ------------------------------------------------------------------ 종이·작은 물건
export const doc = P('doc', (g, w, h, r) => { g.r(0, 0, w, h, '#e4e6ec'); for (let y = 2; y < h - 1; y += 2) g.r(1, y, w * (0.45 + r() * 0.4), 1, '#a3abbe'); });
/** 결재 서류: 오른쪽 위 결재 칸과 빨간 도장 */
export const approval = P('approval', (g, w, h) => { g.r(0, 0, w, h, '#eceef3'); g.r(w * 0.5, 1, w * 0.42, Math.max(2, h * 0.3), '#c3cada'); g.r(w * 0.72, 1, 2, 2, '#d0333f'); for (let y = Math.ceil(h * 0.45); y < h - 1; y += 2) g.r(1, y, w * 0.7, 1, '#a3abbe'); });
export const paperSide = P('paperSide', (g, w, h) => { for (let y = 0; y < h; y++) g.r(0, y, w, 1, y & 1 ? '#bfc4d1' : '#e2e4ea'); });
export const coupon = P('coupon', (g, w, h) => { g.r(0, 0, w, h, '#f0e6cf'); for (let x = 1; x < w - 1; x += 2) { g.r(x, 1, 1, 1, '#cf3f49'); if (h > 3) g.r(x, h - 2, 1, 1, x < w * 0.6 ? '#cf3f49' : '#b9ab90'); } });
export const ramen = P('ramen', (g, w, h) => { g.r(0, 0, w, h, '#e9e6e2'); g.r(0, Math.max(1, h * 0.25), w, Math.max(2, h * 0.42), '#c93a42'); for (let x = 2; x < w; x += 5) g.r(x, h * 0.42, 2, 1, '#f0e2c6'); });
export const books = (key, cols) => P(`books_${key}`, (g, w, h, r) => { let x = 0; let i = 0; while (x < w) { const l = 2 + ((r() * 3) | 0); const c = cols[i++ % cols.length]; const top = (r() * h * 0.22) | 0; g.r(x, 0, l, h, '#141826'); g.r(x, top, l, h - top, c); g.r(x, top, 1, h - top, shade(c, 0.18)); if (l > 2 && h > 8) g.r(x + 1, top + 3, l - 2, 2, '#dfe4ee'); x += l; } });
export const photo = P('photo', (g, w, h) => { g.r(0, 0, w, h, '#e4e8f0'); g.r(1, 1, w - 2, h - 2, '#6f93c4'); g.r(1, h * 0.6, w - 2, h * 0.4 - 1, '#4f7358'); g.r(w * 0.3, h * 0.4, 2, 2, '#e3b994'); g.r(w * 0.58, h * 0.46, 2, 2, '#e3b994'); });
export const boxFace = P('boxFace', (g, w, h, r) => { g.r(0, 0, w, h, '#a98864'); for (let y = 2; y < h; y += 3) g.r(0, y, w, 1, '#a08059'); g.r((w >> 1) - 2, 0, 4, Math.max(2, h * 0.3), '#cbbd9c'); g.r(0, 0, w, 1, '#c4a681'); g.r(0, h - 1, w, 1, '#6a5746'); if (w > 18 && h > 14) write(g, 'IPO', 3, h - 11, '#4d4350', 'mid'); });
export const boxTop = P('boxTop', (g, w, h) => { g.r(0, 0, w, h, '#b79570'); g.r(0, (h >> 1) - 1, w, 3, '#d2c4a4'); g.r(0, h - 1, w, 1, '#cfb28d'); });

// ------------------------------------------------------------------ 가구 앞면
export const drawers = (n, base, key) => P(`drawers_${key}_${n}`, (g, w, h) => { g.r(0, 0, w, h, base); for (let i = 0; i < n; i++) { const y0 = Math.round((i * h) / n); const y1 = Math.round(((i + 1) * h) / n); g.r(0, y0, w, 1, shade(base, 0.2)); g.r(0, y1 - 1, w, 1, shade(base, -0.45)); g.r(w * 0.33, y0 + Math.max(1, (y1 - y0) * 0.3), w * 0.34, 1, shade(base, -0.5)); if (y1 - y0 > 7) g.r(w * 0.38, y0 + (y1 - y0) * 0.55, w * 0.24, 2, '#d9dee8'); } g.r(w - 1, 0, 1, h, shade(base, -0.3)); });
export const copier = P('copier', (g, w, h) => { const c = '#b9c0cf'; g.r(0, 0, w, h, c); g.r(0, 0, w, 1, shade(c, 0.4)); g.r(2, h * 0.12, w * 0.62, h * 0.12, '#262b3b'); g.r(3, h * 0.2, w * 0.56, 1, '#e8ebf2'); for (const q of [0.42, 0.6, 0.78]) { g.r(1, h * q, w - 2, 1, shade(c, -0.45)); g.r(w * 0.38, h * q + 2, w * 0.24, 1, shade(c, -0.55)); } g.r(0, h - 2, w, 2, shade(c, -0.5)); });
export const lcd = P('lcd', (g, w, h) => { g.r(0, 0, w, h, '#1e5e9c'); g.r(1, 1, w * 0.5, 1, '#bfe0ff'); });
export const door = P('door', (g, w, h) => {
  const c = '#7a839d'; g.r(0, 0, w, h, c); g.r(0, 0, w, 1, shade(c, 0.25)); g.r(0, 0, 1, h, shade(c, 0.2)); g.r(w - 1, 0, 1, h, shade(c, -0.4)); g.r(0, h - 2, w, 2, shade(c, -0.4));
  g.r(w * 0.2, h * 0.12, w * 0.2, h * 0.42, '#141b2e'); g.r(w * 0.2 + 1, h * 0.12 + 1, 1, h * 0.36, '#3f5f92');   // 세로로 긴 유리창
  g.r(w * 0.8, h * 0.5, 2, Math.max(4, h * 0.14), '#d5dbe7'); g.r(w * 0.12, h * 0.7, w * 0.76, 1, shade(c, -0.18));
});
export const doorWindow = P('doorWindow', (g, w, h, r) => { for (let y = 0; y < h; y++) g.r(0, y, w, 1, y % 4 === 3 ? '#0f2a36' : '#1c5560'); for (let y = 1; y < h - 1; y += 4) for (let x = 1; x < w - 1; x += 2) if (r() < 0.6) g.r(x, y, 1, 1, '#b8f4e6'); });   // 문 유리 너머로 비치는 서버 불빛
export const serverRack = P('serverRack', (g, w, h, r) => { g.r(0, 0, w, h, '#1a1f2e'); for (let y = 1; y < h - 1; y += 3) { g.r(1, y, w - 2, 2, '#2b3247'); for (let x = 3; x < w - 2; x += 3) if (r() < 0.55) g.r(x, y, 1, 1, ['#6fe3a0', '#74b8ff', '#6fe3a0', '#ffb0a0'][(r() * 4) | 0]); } });
export const sofaFront = P('sofaFront', (g, w, h) => { const c = '#7c5a4c'; g.r(0, 0, w, h, c); g.r(0, 0, w, 1, shade(c, 0.25)); g.r((w >> 1) - 1, 0, 1, h, shade(c, -0.45)); g.r(0, h - 2, w, 2, shade(c, -0.5)); });

// ------------------------------------------------------------------ 외투 (의자 등받이 뒷면)
const coat = (key, c, fn) => P(`coat_${key}`, (g, w, h, r) => {
  g.r(0, 0, w, h, c); g.r(0, 0, w, 1, shade(c, 0.25));
  for (let i = 0; i < w * 0.5; i++) g.r(r() * w, h * 0.25 + r() * h * 0.6, 1, 2 + r() * h * 0.25, shade(c, r() < 0.7 ? -0.16 : 0.1));
  g.r(0, 0, 1, h, shade(c, 0.12)); g.r(w - 1, 0, 1, h, shade(c, -0.3)); g.r(0, h - 1, w, 1, shade(c, -0.4)); fn(g, w, h);
});
export const COAT = {
  wool: coat('wool', '#c9b7a4', (g, w, h) => { g.r((w >> 1), h * 0.2, 1, h * 0.8, '#97877c'); g.r(w * 0.2, h * 0.62, w * 0.6, 2, '#a89686'); g.r(w * 0.5 - 1, h * 0.62, 2, 2, '#6d5f5a'); }),
  hoodie: coat('hoodie', '#5a6586', (g, w, h) => { g.r(w * 0.2, 0, w * 0.6, h * 0.38, '#6d7a9e'); g.r(w * 0.3, h * 0.08, w * 0.4, h * 0.2, '#39425e'); g.r(w * 0.28, h * 0.56, w * 0.44, 2, '#b9c8ea'); }),
  suit: coat('suit', '#4d556e', (g, w, h) => { g.r((w >> 1), h * 0.1, 1, h, '#363d54'); }),
  parka: coat('parka', '#4e6f86', (g, w, h) => { for (const q of [0.3, 0.52, 0.74]) { g.r(0, h * q, w, 1, '#35505f'); g.r(0, h * q + 1, w, 1, '#6b8ea6'); } }),
};

// ------------------------------------------------------------------ 현장
export const tape = P('tape', (g, w, h) => { g.r(0, 0, w, h, '#e3c43a'); for (let x = -h; x < w; x += 9) for (let y = 0; y < h; y++) g.r(x + y, y, 4, 1, '#1b1a22'); });
export const tapeText = P('tapeText', (g, w, h) => { g.r(0, 0, w, h, '#e3c43a'); g.r(0, 0, w, 1, '#f3dc74'); g.r(0, h - 1, w, 1, '#a8902c'); const t = glyphs('출입금지', 'small'); const n = Math.max(1, Math.floor((w - 4) / (t.w + 14))); const gap = Math.floor((w - n * t.w) / n); for (let i = 0; i < n; i++) { const x = (gap >> 1) + i * (t.w + gap); write(g, '출입금지', x, Math.max(1, (h - t.h) >> 1), '#1b1a22', 'small'); for (let y = 1; y < h - 1; y++) for (const u of [x - 13, x + t.w + 5]) g.r(u + ((h - y) >> 1), y, 3, 1, '#1b1a22'); } });
export const marker = (n) => P(`marker_${n}`, (g, w, h) => { g.r(0, 0, w, h, '#ecd04a'); g.r(0, 0, w, 1, '#fbeb9a'); const D = { 1: ['010', '110', '010', '010', '111'], 2: ['111', '001', '111', '100', '111'], 3: ['111', '001', '011', '001', '111'], 4: ['101', '101', '111', '001', '001'] }[n]; const ox = Math.max(1, (w - 3) >> 1); const oy = Math.max(1, h - 6); D.forEach((row, y) => [...row].forEach((b, x) => b === '1' && g.r(ox + x, oy + y, 1, 1, '#15141c'))); });
export const caseTop = P('caseTop', (g, w, h) => { const c = '#aeb6c8'; g.r(0, 0, w, h, '#3a4157'); g.r(1, 1, w - 2, h - 2, '#262c3e'); for (let x = 3; x < w - 3; x += 4) g.r(x, 2, 2, Math.max(1, h - 4), x % 8 === 3 ? '#dfe5ef' : c); });
export const diary = P('diary', (g, w, h) => { g.r(0, 0, w, h, '#6d4a40'); g.r(1, 1, w - 2, h - 2, '#eceae4'); g.r(w >> 1, 0, 1, h, '#8c8a90'); for (let y = 2; y < h - 1; y += 2) g.r(2, y, w * 0.32, 1, '#a9aebd'); g.r(w * 0.6, h * 0.35, w * 0.26, 2, '#20242f'); });

// ------------------------------------------------------------------ 유리 (반투명)
export const A = (c, a) => `rgba(${c},${a})`;
export const glass = P('glass', (g, w, h) => {
  g.r(0, 0, w, h, A('120,165,230', 0.055));
  for (const [q, t, a] of [[0.2, 3, 0.07], [0.34, 1, 0.08]]) for (let y = 0; y < h; y++) g.r(w * q + (h - y) * 0.5 - h * 0.2, y, t, 1, A('190,215,255', a));
  g.r(0, h * 0.13, w, 2, A('200,220,255', 0.2));       // 부딪힘 방지 띠
});
export const windowGlass = P('windowGlass', (g, w, h) => { for (let y = 0; y < h; y++) g.r(w * 0.1 + (h - y) * 0.45, y, 7, 1, A('170,200,255', 0.045)); g.r(0, h - 2, w, 2, A('200,220,255', 0.12)); g.r(0, h - 3, w * 0.3, 1, A('200,220,255', 0.1)); });
export const blob = P('blob', (g, w, h) => { for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const q = Math.hypot((x + 0.5 - w / 2) / (w / 2), (y + 0.5 - h / 2) / (h / 2)); if (q < 1) g.r(x, y, 1, 1, A('4,5,14', q < 0.72 ? 0.62 : 0.34)); } });

// ------------------------------------------------------------------ 창밖 도시
/** haze: 0 가까운 줄 … 2 먼 줄. 멀수록 밤안개에 잠겨 푸르스름해지고 불빛은 잘아진다 */
export const tower = (i, haze) => P(`tower_${i}_${haze}`, (g, w, h, r) => {
  const base = [['#0f1428', '#121930', '#0d1224'], ['#182142', '#1b2549', '#151d3a'], ['#243159', '#283763', '#202b50']][haze][i % 3];
  g.r(0, 0, w, h, base); g.r(0, 0, 1, h, shade(base, 0.1)); g.r(0, 0, w, 1, shade(base, 0.16));
  const lit = [['#e6eefc', '#b9d0f6', '#efe2b8', '#8fb0e6'], ['#bccdee', '#93b1e4', '#d2c9a8', '#7391c9'], ['#8fa6d6', '#7a94c9', '#aaa695', '#6a83ba']][haze];
  const p = [0.2, 0.42, 0.3, 0.55, 0.14][i]; const sx = i === 1 ? 2 : 3; const c = lit[i % 4];
  for (let y = 3; y < h - 1; y += 3) {
    const whole = r() < 0.08;                                                          // 야근하는 층은 한 줄이 통째로 켜져 있다
    for (let x = 2; x < w - 1; x += sx) g.r(x, y, i === 3 ? 2 : 1, 1, whole || r() < p ? (r() < 0.75 ? c : lit[(r() * 4) | 0]) : shade(base, 0.05));
  }
});
export const roof = (haze) => P(`roof_${haze}`, (g, w, h, r) => { const c = ['#161c33', '#1f2a4e', '#2c3b69'][haze]; g.r(0, 0, w, h, c); g.r(0, h - 1, w, 1, shade(c, 0.12)); for (let i = 0; i < w * h * 0.03; i++) g.r(r() * w, r() * h, 2, 1, shade(c, 0.07)); });
export const street = P('street', (g, w, h, r) => { g.r(0, 0, w, h, '#0c1122'); for (let i = 0; i < w * h * 0.004; i++) g.r(r() * w, r() * h, 1, 1, ['#7d8fb8', '#c9b98f', '#9a4c55'][(r() * 3) | 0]); });
