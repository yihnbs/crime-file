// 「수상한 마을」 종점. 왼쪽부터 할머니 집, 민박집, 창고가 있는 뒷마당, 정류장, 고개로 넘어가는 길, 파출소. 왼쪽 아래 길은 마을회관으로 간다.
// 옆에서 오는 빛을 달지 않고 어스름과 그늘을 모두 그림으로 칠한다. 때는 넷: DUSK 노을 · DAY 비 오는 낮 · EVE 비 오는 해 질 녘 · NIGHT 비 오는 밤. 같은 모형에 색 단계만 곱한다.
// 걸을 수 있는 자리와 문, 조사할 곳, 사람이 설 자리는 맨 아래 PLACE · ANCHOR · SEATS 에 있다. 건물을 옮기면 같이 옮긴다.
import { P, line, glyphs, write } from './art.js';
import { fill } from './toon.js';
import { rng } from './paint.js';
import { flip } from './alive.js';

export const V = {
  ink: ['#17111f', '#241a2e'],
  dirt: ['#5e3a30', '#7d4f36', '#9a6640', '#b57f4e'],
  road: ['#2f2b40', '#403b52', '#544d64', '#6d657a'],
  mark: ['#b9ab98', '#d89a3c'],
  roof: ['#2a2036', '#3e304a', '#564460', '#725c76'],
  wall: ['#5d4242', '#856252', '#ab8364', '#cda67c'],
  wood: ['#38232e', '#573532', '#7b4f3e', '#a2704e'],
  lit: ['#c86a30', '#f2a444', '#ffd47a', '#fff2be'],
  stone: ['#392f42', '#574a5a', '#77676e', '#988884'],
  tin: ['#37424e', '#53626c', '#7b8886', '#a9aea0'],
  rust: ['#7c4030', '#ac5f38'],
  bus: ['#1b4038', '#2b6650', '#48906a', '#7cb88c'],
  cream: ['#857a6e', '#bdb096', '#e6d9ba'],
  dry: ['#5c3024', '#8a4c28', '#b87232', '#dc9c48'],
  cop: ['#7d7a8e', '#aaa5ae', '#d2cbc2'],
  navy: ['#222e54', '#364b82'],
  red: ['#842a34', '#c0483e'],
  dusk: ['#24163a', '#3c1d48', '#612850', '#8f3550', '#c04f44', '#e67c3a', '#f7b050'],
  hill: ['#2c1838', '#45204a', '#66294f'],
  moss: ['#4d5a3a', '#66744a'],
  rain: ['#4a5264', '#5d6878', '#76828e', '#929c9f'],
  pet: ['#7a4428', '#c47c3a', '#e8a650', '#fbe8c8'], leaf: ['#3f6b3c', '#66a04c'],
  night: ['#0d1226', '#131b34', '#1b2745', '#263556', '#34476a'],
};
/** 첫째 날과 둘째 날의 밝은 색표. 열쇠와 칸 수는 V 와 같다. 땅은 볕에 마른 황토, 벽은 크림색, 기와는 푸른 회색 */
export const SUN = { ...V,
  ink: ['#3a2c38', '#4a3a44'],
  dirt: ['#b5865a', '#cfa068', '#e2bd84', '#f0d6a0'], low: '#b9bd72', turf: ['#8f9c4e', '#a9b262', '#c8c97e'],
  road: ['#7e7c92', '#9896aa', '#aeacbd', '#c0bccb'],
  mark: ['#f4ead2', '#f0b850'],
  roof: ['#4b5a74', '#65779a', '#7f93b4', '#a2b4cc'],
  wall: ['#c49a72', '#dfbe90', '#f3dfb6', '#fcf0d2'],
  wood: ['#6e4a38', '#96694a', '#b98a5e', '#d8ae7c'],
  lit: ['#e08a3c', '#f8b850', '#ffdf8e', '#fff6d2'],
  stone: ['#7d7380', '#9c929c', '#b9b0b2', '#d2cac4'],
  tin: ['#7690a0', '#93aab4', '#b4c8cc', '#d8e4de'],
  rust: ['#c07a58', '#dc9a68'],
  bus: ['#2f7058', '#439a76', '#64b88e', '#a4dcb2'],
  cream: ['#c8b898', '#f0e2c2', '#fff8e4'],
  dry: ['#7f9446', '#a3ae50', '#c9c060', '#e6d27a'],
  cop: ['#a8b0c4', '#ccd4de', '#eef0ea'],
  navy: ['#4a6ca0', '#7ca0cc'],
  red: ['#b8483e', '#e2695a'],
  dusk: ['#8fbfe0', '#aacde2', '#c8dadc', '#e6dcc8', '#f8d8a8', '#fde2a0', '#fff0c0'],
  hill: ['#7f9a68', '#9db27c', '#bcc592'],
  moss: ['#7fa050', '#9cba62'],
  rain: ['#a9bccb', '#bccdd8', '#d0dde2', '#e6eeec'],
};
let C = V; const flat = (c) => `${c}/flat`; const pl = (c) => `${c}/plain`;
const S = 3.8; const CP = Math.cos((38 * Math.PI) / 180); const SP = Math.sin((38 * Math.PI) / 180);

/** 기울어진 면(지붕): 앞쪽 처마 (z1, y1) 에서 용마루 (z0, y0) 까지. 화면에서 차지하는 만큼의 그림을 받는다 */
function slope(k, x0, x1, y1, z1, y0, z0, art, inset = 0) {
  const h = Math.max(2, Math.round(((y0 - y1) * CP + (z1 - z0) * SP) * S)); const w = Math.round((x1 - x0) * S);
  const R = k.atlas.art(`${art.key}|${w}|${h}`, w, h, art); const i = inset / (x1 - x0);
  k.hold(z1, () => k.poly([[x0, y1, z1], [x1, y1, z1], [x1 - inset, y0, z0], [x0 + inset, y0, z0]], [[0, 0], [1, 0], [1 - i, 1], [i, 1]], R, null, 0));
}

// ------------------------------------------------------------------ 하늘과 산
const ridge = (g, w, h, base, amp, seed, c, hi) => {
  const f = (x) => base - amp * (0.5 * Math.sin(x / 97 + seed) + 0.3 * Math.sin(x / 41 + seed * 2.3) + 0.2 * Math.sin(x / 19 + seed * 4.1));
  for (let x = 0; x < w; x += 2) { const y = Math.round(f(x) / 2) * 2; g.r(x, y, 2, h - y, c); g.r(x, y, 2, 2, hi); }
};
const sky = (mode) => P(`v_sky_${mode}`, (g, w, h) => {
  const night = mode === 'night'; const day = mode === 'day'; const eve = mode === 'eve';
  const c = eve ? [C.night[3], C.night[3], C.night[4], C.rain[0], C.hill[2]] : day ? [C.rain[1], C.rain[1], C.rain[2], C.rain[2], C.rain[3]] : night ? [C.night[0], C.night[0], C.night[1], C.night[1], C.night[2]] : C.dusk; const cut = mode !== 'dusk' ? [0, 0.1, 0.18, 0.28, 0.38] : [0, 0.07, 0.14, 0.21, 0.28, 0.34, 0.4];
  g.r(0, 0, w, h, c[0]);
  cut.forEach((q, i) => { const y = Math.round(h * q); g.r(0, y, w, h - y, c[i]); if (i) for (let x = 0; x < w; x += 4) { const u = Math.sin(x / 63 + i * 2) + Math.sin(x / 23 + i); const d = Math.round(u * 2) * 2; if (d < 0) g.r(x, y + d, 4, -d, c[i]); else g.r(x, y, 4, d, c[i - 1]); } });
  if (mode === 'dusk') for (const [x, y, l, i] of [[60, 0.17, 150, 3], [420, 0.23, 170, 5], [760, 0.18, 210, 4], [980, 0.26, 160, 6], [560, 0.31, 220, 6], [1100, 0.13, 120, 3]]) { const Y = Math.round(h * y); g.r(x, Y, l, 4, c[i]); g.r(x + 18, Y - 4, l * 0.6, 4, c[i]); g.r(x + 30, Y + 4, l * 0.5, 2, c[i]); }
  const m = eve ? [C.night[4], C.night[3], C.night[2]] : day ? [C.rain[1], C.rain[0], C.tin[0]] : night ? [C.night[2], C.night[1], C.night[0]] : [C.hill[2], C.hill[1], C.hill[0]]; if (day && C.low) { m[0] = C.rain[0]; m[1] = C.hill[2]; m[2] = C.hill[0]; } const e = eve ? [C.rain[0], C.night[4], C.night[3]] : day ? [C.rain[2], C.rain[1], C.rain[0]] : night ? [C.night[3], C.night[2], C.night[1]] : [C.low ? C.hill[2] : C.dusk[3], C.hill[2], C.hill[1]]; if (day && C.low) { e[1] = C.dry[2]; e[2] = C.hill[1]; }
  ridge(g, w, h, h * 0.42, 34, 1.2, m[0], e[0]); ridge(g, w, h, h * 0.56, 26, 4.4, m[1], e[1]);
  // 앞산의 숲: 뾰족한 나무 줄
  const r = rng('숲'); for (let x = 0; x < w; x += 10) { const t = h * 0.66 - 10 * Math.sin(x / 80) - r() * 14; for (let i = 0; i < 9; i++) g.r(x + 5 - i, t + i * 4, i * 2 + 1, 4, m[2]); g.r(x, t + 30, 12, h, m[2]); }
});

// ------------------------------------------------------------------ 땅
const ROAD = [194, 256];                          // 고개로 넘어가는 길 (x)
const ground = (mode) => P(`v_ground_${mode}`, (g, w, h) => {
  const X = (x) => Math.round(((x + 10) / 340) * w); const Z = (z) => Math.round(((z - 57) / 187) * h); const r = rng('흙길');
  g.r(0, 0, w, h, C.dirt[2]);
  // 덩어리 얼룩: 밟혀서 밝은 곳, 처마 밑 그늘
  const blob = (x, z, a, b, c) => { for (let y = -b; y <= b; y += 2) { const l = Math.round((a * Math.sqrt(1 - (y / b) ** 2)) / 4) * 4; g.r(X(x) - l, Z(z) + y, l * 2, 2, c); } };
  // 문 앞에서 정류장, 찻길까지 밟혀 다져진 길. 가장자리는 울퉁불퉁하다
  const trod = (c, z0, z1, x0, x1, q) => { for (let y = Z(z0); y < Z(z1); y += 4) { const t = (y - Z(z0)) / (Z(z1) - Z(z0)); const n = (u) => Math.round((Math.sin(y / 9 + u) + Math.sin(y / 23 + u * 3)) * 3) * 4; const round = Math.round((1 - Math.sin(Math.PI * Math.min(1, Math.max(0, t)))) ** 2 * q / 4) * 4; const l = X(x0) + round + n(1); g.r(l, y, X(x1) - round + n(2) - l, 4, c); } };
  trod(C.low ?? C.dirt[1], 178, 250, -14, 192, 200); trod(C.dirt[3], 146, 184, 4, 40, 8); trod(C.dirt[3], 100, 152, 24, 200, 150); trod(C.dirt[3], 80, 116, 50, 74, 16); trod(C.dirt[3], 84, 116, 0, 22, 12); trod(C.dirt[3], 72, 112, 97, 108, 4); trod(C.dirt[3], 96, 128, 252, 320, 60);
  if (C.turf) for (let i = 0; i < 80; i++) { const x = r() * w; const y = Z(196 + r() * 46); if (x > X(ROAD[0]) - 60) continue; g.r(x, y, 14, 4, C.turf[i % 3 ? 2 : 0]); g.r(x + 6, y - 4, 10, 4, C.turf[i % 3 ? 2 : 0]); }
  for (let i = 0; i < 90; i++) { const x = r() * w; const y = r() * h; const c = r() < 0.6 ? C.dirt[1] : C.dirt[3]; g.r(x, y, 8, 2, c); g.r(x + 4, y + 2, 8, 2, c); }
  // 아스팔트 길: 뒤는 고개로, 앞은 화면 아래로
  const a = X(ROAD[0]); const b = X(ROAD[1]); g.r(a, 0, b - a, h, C.road[1]);
  for (let y = 0; y < h; y += 4) { const d = Math.round(Math.sin(y / 17) + Math.sin(y / 7)) * 2; g.r(a - 4 + d, y, 6, 4, C.road[0]); g.r(b - 2 - d, y, 6, 4, C.road[0]); }
  for (let y = 0; y < h; y += 2) { g.r(a + 12, y, 4, 2, C.mark[0]); g.r(b - 16, y, 4, 2, C.mark[0]); }
  for (let i = 0; i < 26; i++) { const x = a + 20 + r() * (b - a - 60); const y = r() * h; g.r(x, y, 14, 2, C.road[i % 3 ? 0 : 2]); g.r(x + 8, y + 2, 10, 2, C.road[i % 3 ? 0 : 2]); }
  line(g, a + 40, Z(150), a + 90, Z(162), C.road[0], 2); line(g, a + 90, Z(162), a + 84, Z(176), C.road[0], 2); line(g, a + 90, Z(162), a + 140, Z(168), C.road[0], 2);
  // 물건 밑의 그늘
  const sh = (x0, x1, z0, z1, c = C.dirt[0]) => g.r(X(x0), Z(z0), X(x1) - X(x0), Z(z1) - Z(z0), c);
  sh(-10, 26, 57, 85); sh(26, 98, 57, 84); sh(98, 126, 57, 73); sh(133, 183, 57, 85); sh(107, 130, 73, 90); sh(258, 332, 57, 83); sh(199, 253, 76, 124, C.road[0]);
  const wet = { day: [C.tin[1], C.tin[2]], eve: [C.tin[0], C.tin[1]], night: [C.stone[1], C.stone[2]] }[mode]; if (wet && C.low) { wet[0] = C.rain[0]; wet[1] = C.rain[2]; } if (wet) for (const [x, z, a2, b2] of [[92, 136, 64, 8], [112, 139, 40, 6], [168, 156, 48, 6], [288, 118, 46, 7], [226, 172, 50, 6], [40, 176, 52, 7]]) { blob(x, z, a2, b2, wet[0]); blob(x - 2, z - 1, a2 * 0.6, 2, wet[1]); }
  // 마른 풀: 앞쪽 가장자리에만
  for (let i = 0; i < 150; i++) { const x = r() * w; const y = Z(204 + r() * 40); if ((x > a - 14 && x < b + 6) || (x > X(2) && x < X(42))) continue; const c = C.dry[(r() * 3) | 0]; for (let j = -2; j <= 2; j++) line(g, x + j * 2, y, x + j * 5, y - 16 - r() * 10, c, 2); }
});

// ------------------------------------------------------------------ 건물 그림
const tiles = P('v_tiles', (g, w, h) => {          // 기와: 세로 골 + 가로 겹줄
  g.r(0, 0, w, h, C.roof[1]); for (let x = 0; x < w; x += 12) { g.r(x, 0, 6, h, C.roof[2]); g.r(x, 0, 2, h, C.roof[3]); g.r(x + 8, 0, 2, h, C.roof[0]); }
  for (let y = 8; y < h; y += 10) for (let x = 0; x < w; x += 12) g.r(x, y, 7, 2, C.roof[1]);
  g.r(0, h - 4, w, 4, C.roof[0]); for (let x = 0; x < w; x += 12) g.r(x + 1, h - 6, 6, 5, C.roof[3]); g.r(0, 0, w, 3, C.roof[3]);
});
const tin = P('v_tin', (g, w, h) => {              // 녹슨 골함석
  g.r(0, 0, w, h, C.tin[2]); for (let x = 0; x < w; x += 8) { g.r(x, 0, 2, h, C.tin[3]); g.r(x + 5, 0, 2, h, C.tin[1]); }
  for (const [x, y, a, b] of [[0.08, 0.5, 40, 0.5], [0.3, 0, 30, 0.45], [0.55, 0.62, 56, 0.4], [0.82, 0.1, 34, 0.6]]) for (let i = 0; i < a; i += 4) { const l = h * b * (0.6 + 0.4 * Math.sin(i / 5)); g.r(w * x + i, h * y, 4, l, C.rust[i % 8 ? 0 : 1]); }
  g.r(0, h - 3, w, 3, C.tin[0]);
});
const pane = (g, x, y, w, h, on, nx = 2, ny = 2) => {
  g.r(x - 4, y - 4, w + 8, h + 8, C.wood[0]); g.r(x - 4, y - 4, w + 8, 2, C.wood[2]); g.r(x, y, w, h, on ? C.lit[1] : C.navy[0]);
  if (on) { g.r(x, y + h * 0.3, w, h * 0.7, C.lit[2]); g.r(x + 4, y + h * 0.62, w - 8, h * 0.24, C.lit[3]); } else { line(g, x + 4, y + h - 6, x + w * 0.4, y + 4, C.navy[1], 3); }
  for (let i = 1; i < nx; i++) g.r(x + (w * i) / nx - 1, y, 3, h, C.wood[0]); for (let i = 1; i < ny; i++) g.r(x, y + (h * i) / ny - 1, w, 3, C.wood[0]);
};
const plaster = (g, w, h) => { g.r(0, 0, w, h, C.wall[2]); g.r(0, 0, w, 10, C.wall[1]); for (const [x, y, l] of [[0.05, 0.6, 26], [0.47, 0.3, 20], [0.86, 0.7, 24]]) { g.r(w * x, h * y, l, 2, C.wall[1]); g.r(w * x + 6, h * y + 2, l - 8, 2, C.wall[1]); } g.r(0, h - 16, w, 16, C.stone[1]); for (let x = 0; x < w; x += 22) { g.r(x + 1, h - 15, 19, 6, C.stone[2]); g.r(x - 10, h - 7, 19, 6, C.stone[2]); } };
const inn1 = (day) => P(`v_inn1_${day}`, (g, w, h) => {
  plaster(g, w, h); for (const x of [0, 0.33, 0.66, 1]) g.r(Math.min(w - 8, w * x), 0, 8, h, C.wood[1]);
  pane(g, w * 0.07, h * 0.26, w * 0.2, h * 0.38, !day); pane(g, w * 0.73, h * 0.26, w * 0.2, h * 0.38, true, 3);
  // 미닫이 문
  const x = Math.round(w * 0.37); const q = Math.round(w * 0.26); g.r(x - 5, 8, q + 10, h - 8, C.wood[0]); for (const i of [0, 1]) { const a = x + (i * q) / 2; g.r(a, 13, q / 2 - 2, h - 15, C.wood[2]); g.r(a + 6, 19, q / 2 - 14, h * 0.52, day ? C.cream[1] : C.lit[1]); g.r(a + 6, 19 + h * 0.2, q / 2 - 14, h * 0.32, day ? C.cream[2] : C.lit[2]); for (let j = 1; j < 4; j++) g.r(a + 6, 19 + (h * 0.52 * j) / 4, q / 2 - 14, 2, C.wood[1]); g.r(a + q / 4 - 1, 19, 2, h * 0.52, C.wood[1]); } g.r(x + q / 2 - 7, h * 0.56, 3, 10, C.lit[1]);
});
const inn2 = (day) => P(`v_inn2_${day}`, (g, w, h) => { g.r(0, 0, w, h, C.wall[2]); g.r(0, 0, w, 12, C.wall[1]); for (const x of [0, 0.5, 1]) g.r(Math.min(w - 8, Math.max(0, w * x - 4)), 0, 8, h, C.wood[1]); g.r(0, h - 6, w, 6, C.wood[1]); pane(g, w * 0.11, h * 0.3, w * 0.28, h * 0.46, false, 3, 1); pane(g, w * 0.61, h * 0.3, w * 0.28, h * 0.46, !day, 3, 1); });
const cop = (night) => P(`v_cop_${night}`, (g, w, h) => {
  g.r(0, 0, w, h, C.cop[1]); g.r(0, 0, w, 10, C.cop[0]); g.r(0, h - 34, w, 34, C.navy[0]); g.r(0, h - 36, w, 3, C.navy[1]);
  for (const [x, y, l] of [[0.04, 0.45, 18], [0.6, 0.62, 16]]) { g.r(w * x, h * y, l, 3, C.cop[0]); g.r(w * x + 4, h * y + 3, l - 8, 3, C.cop[0]); }
  pane(g, w * 0.09, h * 0.3, w * 0.4, h * 0.34, night, 2, 1);
  const x = Math.round(w * 0.62); const q = Math.round(w * 0.27); g.r(x - 4, h * 0.16, q + 8, h, C.ink[1]); g.r(x, h * 0.27, q, h, C.cop[0]); g.r(x + 5, h * 0.24, q - 10, h * 0.36, night ? C.lit[1] : C.navy[0]); g.r(x + 4, h * 0.68, 4, 8, C.cream[2]);
});
const board = (str, bg, fg, edge) => P(`v_sign_${str}`, (g, w, h) => { g.r(0, 0, w, h, bg); g.r(0, 0, w, 2, edge); g.r(0, h - 2, w, 2, edge); g.r(0, 0, 2, h, edge); g.r(w - 2, 0, 2, h, edge); const t = glyphs(str, 'mid'); write(g, str, (w - t.w * 2) >> 1, (h - t.h * 2) >> 1, fg, 'mid', 2); });
const stopSign = P('v_stopsign', (g, w, h) => {
  g.r(0, 0, w, h, C.bus[1]); g.r(0, 0, w, 3, C.bus[2]); g.r(w - 3, 0, 3, h, C.bus[0]); g.r(0, h - 3, w, 3, C.bus[0]);
  const m = (w >> 1) - 13; g.r(m, 8, 26, 18, C.cream[2]); g.r(m + 3, 11, 20, 8, C.bus[1]); g.r(m + 3, 26, 5, 4, C.cream[2]); g.r(m + 18, 26, 5, 4, C.cream[2]); g.r(m + 3, 21, 3, 3, C.bus[1]); g.r(m + 20, 21, 3, 3, C.bus[1]);
  g.r(5, 36, w - 10, 32, C.cream[2]); g.r(7, 38, 13, 28, C.cream[1]);                       // 앞 글자를 덧칠한 자리
  const t = glyphs('두동마을', 'mid'); write(g, '두동마을', Math.round((w - t.w) / 2) + 4, 46, C.ink[1], 'mid'); line(g, 14, 76, w - 16, 76, C.cream[2], 2);
});
// 할머니 집: 흙벽, 낮은 처마, 창호지 문 두 짝과 툇마루
const gran = (day) => P(`v_gran_${day}`, (g, w, h) => {
  g.r(0, 0, w, h, C.wall[1]); g.r(0, 0, w, 10, C.wall[0]); for (const [x, y, l] of [[0.08, 0.5, 18], [0.8, 0.34, 16], [0.84, 0.72, 14]]) { g.r(w * x, h * y, l, 3, C.wall[2]); g.r(w * x + 4, h * y + 3, l - 6, 3, C.wall[0]); }
  for (const x of [0.02, 0.33, 0.78, 0.96]) g.r(w * x, 0, 7, h, C.wood[1]); g.r(0, h - 20, w, 4, C.wood[1]);
  const x = Math.round(w * 0.36); const q = Math.round(w * 0.2); for (const i of [0, 1]) { const a = x + i * q + 2; g.r(a, 12, q - 1, h - 28, C.wood[0]); g.r(a + 3, 15, q - 7, h - 34, day ? C.cream[1] : C.lit[1]); g.r(a + 3, 15 + h * 0.2, q - 7, h * 0.3, day ? C.cream[2] : C.lit[2]); for (let j = 1; j < 5; j++) g.r(a + 3, 15 + ((h - 34) * j) / 5, q - 7, 2, C.wood[1]); for (const u of [0.33, 0.66]) g.r(a + 3 + (q - 7) * u, 15, 2, h - 34, C.wood[1]); }
  g.r(x + q - 1, h * 0.5, 5, 7, C.tin[3]);
});
// 창고: 널빤지 벽에 빗장 지른 문
const shed = P('v_shed', (g, w, h) => {
  g.r(0, 0, w, h, C.wood[1]); g.r(0, 0, w, 10, C.wood[0]); for (let x = 0; x < w; x += 12) { g.r(x, 0, 2, h, C.wood[0]); g.r(x + 3, 12 + (x % 5) * 4, 1, 16, C.wood[2]); }
  const x = Math.round(w * 0.06); const q = Math.round(w * 0.38); g.r(x - 3, 8, q + 6, h, C.ink[1]); g.r(x, 11, q, h, C.wood[2]); for (let i = 9; i < q; i += 9) g.r(x + i, 11, 1, h, C.wood[0]); g.r(x, 17, q, 5, C.wood[3]); g.r(x, h - 14, q, 5, C.wood[3]); line(g, x + 1, h - 15, x + q - 4, 23, C.wood[3], 3); g.r(x + 3, h * 0.5, 7, 4, C.tin[3]);
});
const fence = P('v_fence', (g, w, h) => { for (let x = 0; x < w; x += 9) { const d = (x * 7) % 5; g.r(x, d, 8, h - d, C.wood[1 + (x % 2)]); g.r(x, d, 2, h - d, C.wood[0]); g.r(x + 2, d, 5, 2, C.wood[3]); } g.r(0, h * 0.4, w, 3, C.wood[0]); });
const paper = P('v_paper', (g, w, h) => { g.r(0, 0, w, h, C.cream[2]); g.r(0, h - 2, w, 2, C.cream[0]); for (let y = 4; y < h - 4; y += 4) g.r(3, y, w - 7 - (y % 3) * 2, 1, C.cream[0]); });
const shelter = P('v_shelter', (g, w, h) => {
  g.r(0, 0, w, h, C.tin[0]); for (let x = 0; x < w; x += 14) { g.r(x, 0, 2, h, C.tin[1]); g.r(x + 9, 0, 1, h, C.ink[1]); } g.r(0, 0, w, 12, C.ink[1]);
  for (const [x, y, a, b, c] of [[0.1, 0.34, 26, 34, 2], [0.62, 0.32, 34, 42, 2], [0.84, 0.36, 22, 28, 1]]) { const X = Math.round(w * x); const Y = Math.round(h * y); g.r(X, Y, a, b, C.cream[c]); g.r(X, Y + b - 2, a, 2, C.cream[0]); for (let i = 7; i < b - 8; i += 6) g.r(X + 4, Y + i, a - 8 - (i % 4) * 3, 2, C.cream[0]); if (c === 2) g.r(X + 4, Y + 3, a - 8, 3, C.red[1]); }
});
const busFront = P('v_busfront', (g, w, h) => {
  const b = C.bus; const c = C.cream; g.r(0, 0, w, h, c[2]); g.r(0, h * 0.62, w, h * 0.38, b[1]); g.r(0, h * 0.62, w, 4, b[2]); g.r(0, 0, w, h * 0.25, b[1]); g.r(0, 0, w, 3, b[3]);
  const s = glyphs('농어촌버스', 'mid'); g.r(w / 2 - s.w - 8, 4, s.w * 2 + 16, s.h * 2 + 3, C.ink[1]); write(g, '농어촌버스', Math.round(w / 2 - s.w), 6, C.lit[2], 'mid', 2);
  g.r(8, h * 0.27, w - 16, h * 0.32, C.ink[1]); g.r(12, h * 0.29, w - 24, h * 0.26, C.navy[0]); fill(g, [[24, h * 0.53], [70, h * 0.29], [98, h * 0.29], [52, h * 0.53]], C.navy[1]); g.r(w / 2 - 1, h * 0.27, 3, h * 0.32, C.ink[1]);
  line(g, w * 0.3, h * 0.52, w * 0.44, h * 0.34, C.ink[0], 3); line(g, w * 0.62, h * 0.52, w * 0.76, h * 0.34, C.ink[0], 3);
  for (const x of [10, w - 40]) { g.r(x, h * 0.68, 30, 20, C.ink[1]); g.r(x + 3, h * 0.68 + 3, 24, 14, C.lit[2]); g.r(x + 7, h * 0.68 + 5, 14, 7, C.lit[3]); }
  g.r(w / 2 - 20, h * 0.71, 40, 3, b[0]); g.r(w / 2 - 20, h * 0.75, 40, 3, b[0]); g.r(0, h - 20, w, 20, C.ink[1]); g.r(w / 2 - 22, h - 17, 44, 14, C.mark[1]); g.r(w / 2 - 16, h - 12, 32, 4, C.wood[0]);
  g.r(18, h * 0.64, 14, 4, C.rust[0]); g.r(w - 50, h * 0.86, 20, 4, C.rust[0]);
});
const busTop = P('v_bustop', (g, w, h) => { g.r(0, 0, w, h, C.cream[2]); g.r(0, 0, 4, h, C.cream[1]); g.r(w - 4, 0, 4, h, C.cream[1]); for (let y = 14; y < h; y += 26) g.r(6, y, w - 12, 2, C.cream[1]); g.r(w * 0.25, h * 0.3, w * 0.5, h * 0.34, C.cream[1]); g.r(w * 0.25, h * 0.3 + h * 0.34 - 4, w * 0.5, 4, C.cream[0]); g.r(0, h - 2, w, 2, C.cream[2]); });
const rocks = P('v_rocks', (g, w, h) => { g.r(0, 0, w, h, C.stone[0]); let i = 0; for (let y = 1; y < h; y += 14) for (let x = (i++ % 2) * -12; x < w; x += 26) { const d = (x * 7 + y * 3) % 9; g.r(x + 1, y + 1, 22 - (d % 5), 11, C.stone[1 + (d % 2)]); g.r(x + 3, y + 1, 14, 2, C.stone[3 - (d % 2)]); } });
/** 비 한 장. 세 장을 번갈아 보여 준다 (아래 LIFE). 빗줄기마다 가는 면 하나 */
const rain = (k, n, day) => { const r = rng(`비${n}`); const c = day ? C.rain[3] : C.night[4]; for (let i = 0; i < (day ? 190 : 260); i++) { const x = r() * 336 - 6; const y = 44 + r() * 250; const l = 3 + r() * 4; const w = 0.53; k.poly([[x - l * 0.2, y, 243], [x - l * 0.2 + w, y, 243], [x + w, y + l, 243], [x, y + l, 243]], [[0, 0], [1, 0], [1, 1], [0, 1]], null, c, 1); } };

/** 굴을 덮은 넓적한 돌. 세 군데가 같은 돌, 같은 크기다. moss: 이끼가 덮였나 */
const slabs = (k, list, moss) => { for (const [x, z, r, h, u] of list) { k.cyl(x, 1.2, z, r, r - 0.5, h, 7, pl(C.stone[1]), { top: pl(C.stone[3]), turn: u }); if (moss) for (const [a, b, q] of [[-1.3, -0.8, 0.5], [1.6, 0.9, 0.38], [0.8, -1.6, 0.24]]) k.cyl(x + a, 1.2 + h, z + b, r * q, r * q, 0.08, 8, flat(C.moss[0]), { top: flat(C.moss[q > 0.45 ? 1 : 0]) }); } };
/** 진흙에 끌린 자국: (x0, z0) 에서 (x1, z1) 까지 움푹 팬 띠. 가장자리는 울퉁불퉁하다 */
const drag = (k, x0, z0, x1, z1, w) => { const n = Math.round((z1 - z0) / 1.6); for (let i = 0; i < n; i++) { const p = (j) => [x0 + ((x1 - x0) * j) / n + Math.sin(j * 0.55) * 0.7, z0 + ((z1 - z0) * j) / n]; const [a, c] = p(i); const [b, d] = p(i + 1); const q = w * (0.85 + 0.15 * Math.sin(i * 2.1)) * Math.min(1, (n - i) / 5); k.poly([[a - q, 0.05, d], [a + q, 0.05, d], [a + q, 0.05, c], [a - q, 0.05, c]], [[0, 0], [1, 0], [1, 1], [0, 1]], null, C.dirt[0]); k.poly([[a + q, 0.05, d], [a + q + 0.6, 0.05, d], [a + q + 0.6, 0.05, c], [a + q, 0.05, c]], [[0, 0], [1, 0], [1, 1], [0, 1]], null, C.dirt[3]); } };

/** 마을회관의 앞벽: 아래는 초록 띠, 노란 불이 켜진 창 셋. 방 안(v_hall_day)과 같은 크림색 벽, 회색 창틀이다 */
const hallWall = (n) => P(`v_hallwall_${n}`, (g, w, h) => {
  g.r(0, 0, w, h, C.cream[1]); g.r(0, 0, w, 4, C.cream[0]); g.r(0, h - 17, w, 17, C.bus[2]); g.r(0, h - 19, w, 2, C.bus[1]); g.r(0, h - 4, w, 4, C.stone[1]);
  for (const x of [0.07, 0.4, 0.73]) { const X = Math.round(w * x); g.r(X - 4, 6, 50, 27, C.tin[0]); g.r(X, 10, 42, 19, n ? C.lit[1] : C.navy[0]); if (n) g.r(X, 18, 42, 11, C.lit[2]); else line(g, X + 5, 26, X + 16, 12, C.navy[1], 3); g.r(X + 20, 10, 2, 19, C.tin[0]); g.r(X - 6, 33, 54, 3, C.tin[2]); if (x === 0.4) { g.r(X + 26, 25, 8, 6, C.rust[1]); g.r(X + 24, 19, 12, 6, C.leaf[1]); g.r(X + 28, 16, 4, 4, C.leaf[0]); } }
});
const hallRoof = P('v_hallroof', (g, w, h) => {      // 옥상: 초록 방수 칠, 물 고인 자국
  g.r(0, 0, w, h, C.bus[2]); for (const [x, y, l] of [[0.1, 0.24, 40], [0.62, 0.5, 46], [0.3, 0.72, 34]]) { g.r(w * x, h * y, l, 4, C.bus[1]); g.r(w * x + 8, h * y + 4, l - 14, 2, C.bus[1]); } for (let x = 52; x < w; x += 54) g.r(x, 0, 2, h, C.bus[1]);
});
const mat = P('v_mat', (g, w, h) => { g.r(0, 0, w, h, C.bus[1]); g.r(2, 2, w - 4, h - 4, C.bus[2]); for (let x = 6; x < w - 4; x += 6) g.r(x, 4, 2, h - 8, C.bus[1]); });
/** 점 그림 한 장을 세운다. 한 점 = 화면 2칸. rows 의 글자마다 색 하나, 점(.)은 비어 있다 */
const dots = (k, x, y, z, rows, ink, sx = 0.5, sy = 0.635) => k.hold(z, () => rows.forEach((row, j) => { for (let a = 0; a < row.length;) { let b = a + 1; while (b < row.length && row[b] === row[a]) b++; const c = ink[row[a]]; const t = y + (rows.length - j) * sy; if (c) k.poly([[x + a * sx, t - sy, z], [x + b * sx, t - sy, z], [x + b * sx, t, z], [x + a * sx, t, z]], [[0, 0], [1, 0], [1, 1], [0, 1]], null, c); a = b; } }));
/** 눌러 보는 물건 다섯. 날마다 달라지는 것은 decal:first(첫째 날) 와 decal:later(둘째 날부터) 로 나눠 placeOn 이 고른다 */
function things(k, wet) {
  k.part('spot:sot', () => {                       // 가마솥 건 아궁이와 까맣게 탄 국솥
    k.box(47.5, 0, 180, 13, 5.4, 9, { f: P('v_stove', (g, w, h) => { g.r(0, 0, w, h, C.rust[0]); for (let y = 0, i = 0; y < h; y += 6, i++) for (let x = (i % 2) * -6; x < w; x += 12) g.r(x + 1, y + 1, 10, 4, C.rust[1]); g.r(w / 2 - 9, h - 13, 18, 13, C.ink[0]); if (!wet) { g.r(w / 2 - 6, h - 6, 12, 6, C.lit[0]); g.r(w / 2 - 4, h - 8, 5, 8, C.lit[1]); g.r(w / 2 - 2, h - 5, 6, 5, C.lit[2]); } }), t: flat(C.stone[2]), all: null });
    k.cyl(54, 5.4, 184.6, 4.6, 5.2, 2.4, 16, flat(C.ink[1]), { top: flat(C.ink[0]) }); k.cyl(54, 7.8, 184.6, 4.7, 3.4, 1.1, 16, flat(C.tin[0]), { top: flat(C.tin[1]) }); k.box(53.2, 8.9, 184.2, 1.6, 1.3, 1, flat(C.wood[0]));
    k.cyl(66.4, 0, 186, 4.1, 3.7, 4.6, 14, flat(V.ink[1]), { top: flat(V.ink[0]) }); k.cyl(66.4, 0, 186, 4.6, 4.6, 0.9, 14, flat(C.rust[0]), { top: null }); for (const x of [61.6, 70]) k.box(x, 1.2, 186, 1.3, 1.2, 1.4, flat(V.ink[1]));
    if (!wet) dots(k, 51.2, 10.6, 184, ['..ss.......', '...ss...ss.', '...ss..ss..', '..ss..ss...', '.ss...ss...', '.ss....ss..', '..ss...ss..', '..ss..ss...'], { s: C.cream[2], t: C.cream[1] });
  });
  k.part('spot:cat', () => dots(k, 13, 2.4, 79.6, ['...........k...k..', '..........kok.kok.', '..........kooooook', '...kkkkkkkkododook', '..koodoodookoeooek', '..koodoodooowwpwwk', '.koooodoooookwwwk.', '.kooooooooooggggk.', '.koooooooooookggk.', '.kwwooooooooowwwk.', '..kkkkkkkkkkkkkk..'], { k: C.pet[0], o: C.pet[2], d: C.pet[1], w: C.pet[3], p: C.red[1], e: V.ink[1], g: C.leaf[1] }, 0.5, 0.6));
  k.part('spot:laundry', () => { for (const x of [28.4, 49]) { k.box(x, 0, 80.4, 1, 18, 1, pl(C.wood[2])); k.box(x - 1.2, 17, 80.4, 3.4, 0.8, 1, pl(C.wood[1])); } k.rod([29, 16.6, 81], [39, 15.9, 81], 0.16, flat(C.cream[1])); k.rod([39, 15.9, 81], [49.4, 16.6, 81], 0.16, flat(C.cream[1])); for (const x of [31, 34.6, 37.2, 40.6, 43.4, 46.6]) k.box(x, 15.2, 81.2, 0.6, 1.6, 0.5, flat(C.red[1])); });
  const quilt = (n) => P(`v_quilt${n}`, (g, w, h) => { g.r(0, 0, w, h, C.lit[1]); g.r(0, 0, w, 5, C.cream[2]); g.r(w - 4, 5, 4, h, C.lit[0]); g.r(3, 5, 3, h, C.lit[2]); g.r(0, h - 3, w, 3, C.lit[0]); for (const [x, y] of [[8, 10], [15, 18], [7, 25]]) { g.r(x, y + 2, 6, 2, C.cream[2]); g.r(x + 2, y, 2, 6, C.cream[2]); } });
  k.part('decal:first', () => { [30.3, 36.6, 42.9].forEach((x, i) => k.box(x, [5.4, 4.8, 5.4][i], 81.4, 5.7, 10.9, 0.5, { f: quilt(i), all: flat(C.lit[1]) })); });
  k.part('decal:pot', () => dots(k, 296.6, 4.8, 81.85, ['....l....l....', '.l..l....l..l.', '.l..ll..ll..l.', '..l..l..l..l..', '..l..l..l.ll..', '..ll.l.gl.l...', '...l.lgg.ll...', '...glgggllg...', '....ggwggg....', '....wwwwww....'], { l: C.leaf[1], g: C.leaf[0], w: C.cream[2] }, 0.5, 0.8));      // 셋째 날에는 하나만 남는다
  k.part('decal:shine', () => { k.cyl(66.4, 0.9, 186, 4.2, 3.9, 3.8, 14, flat(C.tin[2]), { top: flat(C.tin[1]) }); k.box(63.2, 1.4, 190, 1.2, 2.6, 0.2, flat('#ffffff')); k.box(65, 1.4, 190.2, 0.6, 2.6, 0.2, flat(C.tin[3])); dots(k, 68.6, 4.6, 190.4, ['..w..', '..w..', 'wwwww', '..w..', '..w..'], { w: '#ffffff' }, 0.5, 0.635); });      // 밤새 닦은 국솥
  k.part('spot:pyeong', () => { k.box(116, 3.2, 183, 34, 1.4, 15, { f: pl(C.wood[1]), t: P('v_pyeong', (g, w, h) => { g.r(0, 0, w, h, C.wood[3]); for (let y = 0; y < h; y += 9) g.r(0, y, w, 1, C.wood[1]); for (const [x, y] of [[20, 4], [70, 13], [100, 22], [40, 31]]) g.r(x, y, 16, 2, C.wood[2]); }), all: null }); for (const x of [117, 146.6]) k.box(x, 0, 195, 2.4, 3.2, 2, pl(C.wood[0])); });
  k.part('decal:janggi', () => {
    k.box(127, 4.6, 185.6, 12, 1.2, 10, { f: flat(C.wood[1]), t: P('v_janggi', (g, w, h) => { g.r(0, 0, w, h, C.lit[2]); g.r(0, 0, w, 1, C.wood[1]); g.r(0, h - 1, w, 1, C.wood[1]); for (let i = 1; i < 6; i++) g.r((w * i) / 6, 2, 1, h - 4, C.wood[2]); for (let i = 1; i < 5; i++) g.r(2, (h * i) / 5, w - 4, 1, C.wood[2]); }), all: null });
    for (const [x, z, c] of [[129, 187, 0], [135, 187, 0], [133, 190, 0], [131, 194, 1], [137, 194, 1]]) k.cyl(x, 5.8, z, 0.9, 0.9, 0.7, 8, flat(C.wood[2]), { top: flat(c ? C.red[1] : C.cream[2]) }); k.box(128.6, 5.8, 191.4, 0.9, 0.7, 0.8, flat(C.leaf[1]));   // 졸 자리의 콩
  });
  k.part('decal:later', () => {                    // 비 오는 날: 비닐을 덮고 돌로 눌러 둔다
    k.box(115, 2.2, 182.6, 36, 3.4, 16, { f: P('v_vinyl_f', (g, w, h) => { g.r(0, 0, w, h, C.tin[1]); for (let x = 5; x < w; x += 13) g.r(x, 0, 2, h, C.tin[2]); }), t: P('v_vinyl', (g, w, h) => { g.r(0, 0, w, h, C.tin[2]); g.r(w * 0.34, h * 0.24, w * 0.34, h * 0.5, C.tin[1]); g.r(w * 0.34, h * 0.24, w * 0.34, 2, C.tin[3]); for (const [x, y, l] of [[8, 6, 30], [60, 32, 40], [100, 8, 26], [16, 24, 16]]) { g.r(x, y, l, 2, C.tin[3]); g.r(x + 6, y + 2, l - 8, 2, C.tin[3]); } }), all: null });
    for (const [x, z] of [[118, 185.4], [148, 185.4], [118, 196], [148, 196]]) k.cyl(x, 5.6, z, 1.5, 1.2, 1.2, 7, flat(C.stone[1]), { top: flat(C.stone[3]) });
  });
  k.part('spot:pot', () => { k.cyl(300, 0, 81.6, 2.6, 3.4, 4.2, 12, flat(C.rust[0]), { top: null }); k.cyl(300, 4.2, 81.6, 3.7, 3.7, 1, 12, flat(C.rust[1]), { top: flat(V.dirt[0]) }); dots(k, 296.6, 4.8, 81.8, ['......ll......', '......ll......', '......lg......', '......lg......', '......lg......', '......lg......', '......lg......', '......lg......', '......ww......', '......ww......'], { l: C.leaf[1], g: C.leaf[0], w: C.cream[2] }, 0.5, 0.8); k.box(302.2, 5.6, 82.6, 3.4, 3.2, 0.2, { f: P('v_note', (g, w, h) => { g.r(0, 0, w, h, C.cream[2]); g.r(2, 3, w - 5, 2, C.red[1]); g.r(2, 6, w - 6, 1, C.cream[0]); }), all: null }); });
}

const LAMP = ['#2c3350', '#565468'];              // 비 오는 밤 땅에 비친 손전등 빛
export function buildVillage(k, look) {
  C = look.tone ?? V; const N = !!look.night; const day = look.sky === 'day'; const on = { glow: { f: N ? 0.8 : 0.12 } };
  k.part('shell', () => {
    k.box(-10, 0, 56, 340, 104, 0.5, { f: sky(look.sky), all: null }, on);
    k.floor(-10, 57, 330, 244, 0.01, k.atlas.face(ground(look.sky), 340, 187, 't'));
  });
  k.part('room', () => {
    // 먼 집 둘: 산 앞에 낮게 앉은 지붕
    for (const [x, w, y] of [[262, 76, 40]]) { k.box(x + 5, 0, 57, w - 10, y, 1, { f: flat(C.wall[0]), all: null }); slope(k, x, x + w, y, 60, y + 9, 57, tiles, 6); }
    // 고개로 올라가는 길: 산허리에서 좁아지며 사라진다
    k.poly([[ROAD[0], 0, 57.2], [ROAD[1], 0, 57.2], [241, 26, 57.2], [229, 26, 57.2]], [[0, 0], [1, 0], [1, 1], [0, 1]], null, C.road[1]);
    // 할머니 집: 낮은 기와집. 툇마루가 앞으로 나와 있다
    k.box(-10, 0, 58, 33, 25, 16, { f: gran(day), all: null }); slope(k, -14, 27, 23.4, 79, 34, 60, tiles, 3); k.box(-10, 0, 74, 31, 2.4, 6, { f: pl(C.wood[1]), t: pl(C.wood[3]), all: null }); k.box(2, 0, 80, 8, 1.4, 3, { f: pl(C.stone[1]), t: pl(C.stone[3]), all: null });
    // 민박집 (2층)
    k.box(28, 0, 58, 68, 27, 18, { f: inn1(day), all: null }); slope(k, 25, 100, 25, 83, 34, 70, tiles, 3);
    k.box(36, 31, 57, 52, 25, 13, { f: inn2(day), all: null }); slope(k, 31, 93, 55, 75, 74, 58, tiles, 8); k.box(38.6, 73.4, 57.6, 47, 2.6, 2, { f: pl(C.roof[3]), t: flat(C.roof[3]), all: null });
    k.box(49, 27, 83.4, 26, 10.6, 0.8, { f: board('민박', C.wood[1], C.lit[2], C.wood[3]), all: flat(C.wood[0]) }, { snap: true });
    // 창에 불이 켜진 면만 밤에도 밝다
    for (const [x, y, w, h, z] of N ? [[32.3, 9.7, 14.2, 10.2, 76.2], [77.2, 9.7, 14.2, 10.2, 76.2], [67.3, 37.6, 15.4, 11.4, 70.2]] : []) k.box(x, y, z, w, h, 0.1, { f: P(`v_lit_${w}`, (g, a, b) => pane(g, 4, 4, a - 8, b - 8, true, 3)), all: null }, { glow: { f: 0.8 } });
    // 뒷마당: 창고, 울타리, 장독. 장독 뒤에 흙이 볼록하다
    k.box(100, 0, 57, 33, 12, 1, { f: fence, all: null }); k.box(100, 0, 58, 24, 21, 10, { f: shed, all: null }); slope(k, 97.5, 126.5, 20, 72, 26, 58, tin, 0); k.box(97.5, 18.8, 72, 29, 1.4, 0.4, flat(C.rust[0]));
    k.cyl(117.5, 0, 79, 12, 10, 1.4, 14, flat(C.dirt[0]), { top: flat(C.dirt[1]) });
    for (const [x, z, r, h] of [[125, 95, 4.2, 6.8], [117.4, 96, 3.4, 5.2], [111, 95, 2.8, 4]]) { k.cyl(x, 0, z, r * 0.7, r, h * 0.6, 12, flat(C.wood[1]), { top: null }); k.cyl(x, h * 0.6, z, r, r * 0.7, h * 0.4, 12, flat(C.wood[2]), { top: null }); k.cyl(x, h, z, r * 0.85, r * 0.85, 1, 12, flat(C.wood[1]), { top: flat(C.wood[3]) }); }
    // 정류장
    k.box(137, 0, 62, 43, 46, 2, { f: shelter, all: null }); for (const x of [136, 178]) k.box(x, 0, 80, 2.4, 41, 2, pl(C.wood[1])); k.box(135, 39.6, 80, 47, 2, 2, pl(C.wood[2]));
    slope(k, 133, 184, 41, 83, 50, 62, tin, 0); k.box(133, 39.8, 83, 51, 1.4, 0.4, flat(C.rust[0]));
    k.box(142, 5.4, 68, 30, 1.6, 7, { f: pl(C.wood[1]), t: pl(C.wood[3]), all: null }); for (const x of [144, 167]) k.box(x, 0, 70, 2.4, 5.4, 4, pl(C.wood[0]));
  });
  // 마을회관: 야트막한 한 층 건물. 문은 위쪽(z 178)에 나 있고, 그 앞에 신발 벗는 깔개가 있다. 옥상 높이는 문 앞에 선 사람을 안 가리는 만큼만
  k.part('room', () => {
    k.box(-10, 0, 180, 55, 15, 35, { f: hallWall(true), t: hallRoof, all: flat(C.cream[0]) }); for (const [x, z, w, d] of [[-10, 180, 55, 1.6], [-10, 213.6, 56, 1.8], [43.6, 180, 1.8, 35]]) k.box(x, 15, z, w, 1.8, d, { f: flat(C.cream[1]), t: flat(C.cream[2]), all: flat(C.cream[0]) });
    k.box(2, 16.8, 214.6, 36, 11, 1, { f: board('마을회관', C.cream[2], C.ink[1], C.bus[1]), t: flat(C.bus[2]), all: null }, { snap: true });
    k.cyl(-2, 15, 194, 4.6, 4.6, 7, 14, flat(C.lit[1]), { top: flat(C.lit[2]) }); k.cyl(-2, 22, 194, 1.6, 1.4, 0.8, 10, flat(C.lit[0]));                       // 노란 물탱크
    k.box(36.6, 15, 192, 1, 12, 1, pl(C.tin[1])); dots(k, 29.2, 23, 193, ['cc...........cc', 'ccc.........ccc', 'cgccc..k..cccgc', 'cggccckkkcccggc', 'cggccckkkcccggc', 'cgccc..k..cccgc', 'ccc.........ccc', 'cc...........cc'], { c: C.cream[2], g: C.tin[1], k: C.tin[0] }, 0.5, 0.75);   // 마을 방송 나팔
    k.floor(14, 150, 30, 157.4, 0.04, k.atlas.face(mat, 16, 7.4, 't')); for (const [x, c] of [[8.4, C.red[1]], [10, C.red[1]], [32, C.navy[0]], [33.7, C.navy[0]], [36, C.cream[2]], [37.6, C.cream[2]]]) k.box(x, 0, 153, 1.1, 0.9, 2.6, { f: flat(c), t: flat(c), all: null });
  });
  things(k, !!look.wet);
  // 돌이 덮인 자리 셋. 무엇이 언제 보이는지는 맨 아래 placeOn 이 정한다
  k.part('spot:yard', () => slabs(k, [[112.6, 74.6, 4.6, 1.9, 0.3], [122.4, 74.4, 4.7, 2.2, 0.9], [113.4, 82.4, 4.5, 2, 0.6], [123, 82.2, 4.6, 1.8, 0.1]]));
  k.part('decal:yard_soil', () => { k.cyl(117.9, 1.3, 78.6, 10.6, 9.8, 1.35, 14, flat(C.dirt[1]), { top: flat(C.dirt[2]) }); for (const [x, z, r, u] of [[117.5, 78.6, 2.7, 0.2], [117.6, 73.4, 1.7, 0.9], [118.2, 83.6, 2, 0.5], [112.4, 78.7, 1.9, 0.4], [123.2, 78.5, 1.9, 1.1]]) k.cyl(x, 2.6, z, r, r * 0.7, 0.95, 9, flat(C.dirt[2]), { top: flat(C.dirt[3]), turn: u }); });
  k.part('room', () => k.cyl(10.5, 0, 105.6, 12, 10.4, 1.4, 14, flat(C.dirt[0]), { top: flat(C.dirt[1]) }));
  k.part('spot:stone_gran', () => slabs(k, [[5.6, 105.4, 4.6, 2, 0.5], [15.6, 105, 4.7, 1.8, 0.2]], true));
  k.part('decal:cop_drag', () => { k.cyl(275, 0, 93.5, 12, 10.4, 1.4, 14, flat(C.dirt[0]), { top: flat(C.dirt[1]) }); drag(k, 271, 101, 263, 131, 1.9); drag(k, 279, 101, 272, 126, 1.7); });
  k.part('spot:stone_cop', () => slabs(k, [[270, 90, 4.6, 1.9, 0.8], [280, 90.2, 4.5, 2.1, 0.3], [275.2, 98, 4.7, 1.8, 0.6]]));
  k.part('spot:v_mail', () => {
    k.box(170.6, 0, 90, 1.6, 9, 1.6, pl(C.wood[0])); k.box(167, 9, 88.4, 9, 7, 5, { f: pl(C.red[1]), t: pl(C.red[1]), all: null }); k.box(168.6, 13, 93.5, 5.8, 1, 0.1, flat(C.ink[1]));
  });
  k.part('spot:v_sign', () => {
    k.box(186.6, 0, 93, 1.8, 24, 1.8, pl(C.tin[2])); k.box(177.6, 24, 93, 20, 27, 1.4, { f: stopSign, t: flat(C.bus[2]), all: null }, { snap: true });
  });
  k.part('room', () => {
    // 전봇대와 전선
    k.cyl(131, 0, 84, 1.9, 1.5, 100, 8, pl(C.wood[1]), { top: null }); for (const y of [82, 90]) k.box(121, y, 84.6, 20, 1.6, 1.6, pl(C.wood[1])); k.cyl(135.4, 70, 86, 2.4, 2.4, 9, 10, pl(C.tin[1]), { top: flat(C.tin[2]) });
    k.cyl(262, 0, 60, 1.4, 1.2, 84, 8, pl(C.wood[0]), { top: null }); k.box(255, 76, 60.6, 14, 1.4, 1.4, pl(C.wood[0]));
    const wire = (a, b, sag) => { let p = a; for (let i = 1; i <= 14; i++) { const t = i / 14; const q = a.map((v, j) => v + (b[j] - v) * t - (j === 1 ? sag * 4 * t * (1 - t) : 0)); k.rod(p, q, 0.28, flat(C.ink[0])); p = q; } };
    wire([122, 92, 85], [-12, 88, 85], 6); wire([122, 84, 85], [84, 72, 70], 4); wire([140, 92, 85], [256, 77.6, 61], 8); wire([140, 84, 85], [268, 77.6, 61], 10);
    // 파출소
    k.box(262, 0, 58, 70, 31, 20, { f: cop(N), all: null }); k.box(259, 31, 58, 76, 3, 23, { f: pl(C.cop[0]), t: pl(C.cop[2]), all: null });
    k.box(271, 33.4, 79.6, 38, 11, 1, { f: board('파출소', C.navy[1], C.cop[2], C.navy[0]), t: flat(C.cop[2]), all: null }, { snap: true });
    if (N) k.box(267.2, 10, 78.1, 30, 13, 0.1, { f: P('v_copwin', (g, a, b) => { pane(g, 4, 4, a - 8, b - 8, true, 2, 1); const m = a * 0.4; g.r(m - 5, 7, 12, 12, C.ink[0]); g.r(m - 3, 5, 8, 2, C.ink[0]); g.r(m - 11, 20, 24, b - 24, C.ink[0]); g.r(m + 9, 10, 4, 12, C.ink[0]); }), all: null }, { glow: { f: 0.8 } });
    for (const x of [262]) { k.box(x, 0, 84, 1.2, 11, 1.2, pl(C.stone[2])); }
  });
  k.part('spot:v_bus', () => {                       // 버스: 이쪽을 보고 서 있다
    for (const x of [203, 241]) k.box(x, 0, 110, 7, 6, 6, flat(C.ink[0])); k.box(202, 3, 78, 48, 42, 39, { f: busFront, t: null, all: null }); k.box(202, 44.98, 78, 48, 0.05, 39, { t: busTop, all: null });
    for (const [x, s] of [[197.4, 1], [250.4, -1]]) { k.box(x + (s > 0 ? 0 : 0), 27, 117, 4.2, 9, 1.4, pl(C.ink[1])); }
    if (N) for (const x of [204.6, 239.5]) k.box(x, 11.5, 117.1, 7.9, 5, 0.1, { f: flat(C.cream[0]), all: null });
  });
  k.part('spot:bus_log', () => k.box(231, 23.4, 117.1, 7, 8, 0.1, { f: paper, all: null }));   // 앞유리에 끼워 둔 운행 종이
  k.part('room', () => {
    // 앞쪽 돌담: 화면 아래를 막아 준다. 회관 가는 길만 비어 있다
    k.box(46, 0, 232, 40, 9, 7, { f: rocks, t: pl(C.stone[2]), all: null }); k.box(286, 0, 232, 44, 9, 7, { f: rocks, t: pl(C.stone[2]), all: null });
    // 마른 풀 다발
    const r = rng('풀'); for (const [x, z] of [[136, 91], [260, 84], [284, 84], [326, 96], [84, 236], [96, 238], [280, 237], [150, 240], [160, 238]]) k.hold(z, () => { for (let i = 0; i < 13; i++) { const u = x + r() * 7 - 3.5; const h = 4 + r() * 5; k.poly([[u - 0.6, 0, z], [u + 0.6, 0, z], [u + (u - x) * 0.9, h, z]], [[0, 0], [1, 0], [0.5, 1]], null, C.dry[(r() * 4) | 0]); } });
  });
  // 손전등 넷: 바닥의 불빛과 손에 든 등. 든 사람을 scene.js 가 따라가게 한다
  if (N) for (let i = 0; i < 4; i++) k.part(`lamp:hand${i}`, () => { k.cyl(0, 0, 3, 13, 13, 0.06, 18, flat(LAMP[0]), { top: flat(LAMP[0]), glow: 0.8 }); k.cyl(0, 0.06, 3, 8, 8, 0.06, 16, flat(LAMP[1]), { top: flat(LAMP[1]), glow: 0.8 }); k.box(5, 9, 1, 2.2, 2.2, 0.4, flat(C.lit[3]), { glow: { f: 0.8 } }); });
  if (look.wet) for (let i = 0; i < 3; i++) k.part(`blink:rain${i}`, () => rain(k, i, !N));
}

const mul = (c, m) => `#${[1, 3, 5].map((i, j) => { const v = (parseInt(c.slice(i, i + 2), 16) / 255) ** 2.2 * m[j]; return Math.round(Math.min(1, v) ** (1 / 2.2) * 255).toString(16).padStart(2, '0'); }).join('')}`;
const ALL = Object.values(V).flat(); const D = [0.74, 0.66, 0.82]; const N1 = [0.13, 0.2, 0.42]; const N2 = [0.08, 0.13, 0.3];
const base = { yaw: 0, pitch: 38, ppu: 1.9, target: [160, 0, 87], walls: [], hemi: ['#ffffff', '#cfcfcf', 3.2], front: ['#ffffff', 0], lights: [], grade: { uExposure: 1, uContrast: 1, uSat: 1, uVig: 0, uBloom: 0, uAO: 0.5, uLevels: 32, uChroma: 72, uDither: 0 } };
const G1 = [0.84, 0.92, 1.02]; const G2 = [0.62, 0.7, 0.84]; const E1 = [0.4, 0.4, 0.6]; const E2 = [0.27, 0.27, 0.45];
const soak = (a, b, more) => [...new Set([...ALL.map((c) => mul(c, a)), ...ALL.map((c) => mul(c, b)), ...more])];
const SUNNY = Object.values(SUN).flat(); const S1 = [0.86, 0.8, 0.84]; const R1 = [0.94, 0.96, 0.98]; const R2 = [0.76, 0.8, 0.88];
export const DUSK = { ...base, tag: 'v_dusk', name: '종점, 볕 드는 저녁', sky: 'dusk', tone: SUN, toon: { edge: 2.2, tint: 0, steps: [[0.84, S1], [9, [1, 1, 1]]] }, fill: [0.05, 0.03, 0], palette: [...new Set([...SUNNY, ...SUNNY.map((c) => mul(c, S1)), ...V.ink])] };
export const DAY = { ...base, tag: 'v_day', name: '종점, 환한 비', sky: 'day', wet: true, tone: SUN, toon: { edge: 2.2, tint: 0, steps: [[0.84, R2], [9, R1]] }, fill: [0.04, 0.04, 0.05], palette: [...new Set([...SUNNY.map((c) => mul(c, R1)), ...SUNNY.map((c) => mul(c, R2)), ...SUN.rain, ...V.ink])] };
export const DAY3 = { ...base, tag: 'v_day3', name: '종점, 비 오는 낮', sky: 'day', wet: true, toon: { edge: 2.2, tint: 0, steps: [[0.84, G2], [9, G1]] }, fill: [0, 0, 0.02], palette: soak(G1, G2, V.rain) };
export const EVE = { ...base, tag: 'v_eve', name: '종점, 비 오는 해 질 녘', sky: 'eve', wet: true, toon: { edge: 2.2, tint: 0, steps: [[0.84, E2], [9, E1]] }, fill: [0.02, 0.02, 0.06], palette: soak(E1, E2, [...V.rain, ...V.lit]) };
export const NIGHT = { ...base, tag: 'v_night', name: '종점, 비 오는 밤', sky: 'night', night: true, wet: true, toon: { edge: 2.2, tint: 0, steps: [[0.17, N2], [9, N1]] }, hemi: ['#707c9c', '#666f8c', 3.2], fill: [0.05, 0.08, 0.16], palette: [...new Set([...ALL.map((c) => mul(c, N1)), ...V.night, ...V.lit, ...V.ink, ...LAMP])] };
export const LIFE = { rhythm: { rain: flip(3) } };         // rooms.js 의 그 칸에 펼쳐 넣는다

// ------------------------------------------------------------------ 자리 (places.js 의 칸)
export const PLACE = {
  blocks: [
    [0, 0, 27, 84], [26, 0, 98, 80], [98, 0, 125, 72], [125, 0, 133, 66], [133, 0, 184, 84], [184, 0, 258, 84], [258, 0, 320, 81],
    [106, 72, 130, 99], [0, 99, 24, 113], [129, 81, 134, 87], [166, 88, 177, 95], [185, 91, 190, 96], [198, 80, 254, 122],
    [0, 149, 44, 180], [0, 177, 320, 180], [0, 0, 3, 180], [317, 0, 320, 180],
  ],
  spots: [
    { id: 'yard', x: 113, y: 87, r: 15 }, { id: 'v_mail', x: 171, y: 92, r: 12 }, { id: 'v_sign', x: 188, y: 95, r: 11 }, { id: 'v_phone', x: 155, y: 82, r: 13 },
    { id: 'sot', x: 55, y: 174, r: 13 }, { id: 'cat', x: 20, y: 87, r: 9 }, { id: 'laundry', x: 40, y: 86, r: 11 }, { id: 'pyeong', x: 133, y: 174, r: 15 }, { id: 'pot', x: 299, y: 86, r: 8 },
    { id: 'board', x: 140, y: 86, r: 11 }, { id: 'jang', x: 97, y: 92, r: 11 }, { id: 'v_bus', x: 212, y: 121, r: 14 }, { id: 'bus_log', x: 238, y: 121, r: 13 },
  ],
  doors: { inn: { x: 62, y: 80, r: 13 }, gran: { x: 9, y: 84, r: 14 }, shed: { x: 104, y: 73, r: 12 }, cop: { x: 311, y: 81, r: 14 }, hall: { x: 22, y: 151, r: 13 } },
};
const THIRD = ['spot:stone_cop', 'decal:cop_drag', 'decal:shine'];
/** 그날의 마을 (1~3). PLACES 의 네 마을에 펼쳐 넣는다. 파출소 옆 돌과 끌린 자국은 셋째 날에만, 뒷마당 돌 틈의 흙은 밤새 비가 온 둘째 날부터 있다 */
export const placeOn = (day) => ({ ...PLACE,
  blocks: day > 2 ? [...PLACE.blocks, [263, 81, 287, 104]] : PLACE.blocks,
  spots: [...PLACE.spots, { id: 'stone_gran', x: 14, y: 106, r: 15 }, ...(day > 2 ? [{ id: 'stone_cop', x: 276, y: 96, r: 15 }] : [])].filter((s) => s.id !== (day > 2 ? 'v_bus' : 'bus_log')),
  hide: day > 2 ? ['decal:first', 'decal:later', 'decal:pot'] : day > 1 ? [...THIRD, 'decal:first', 'decal:janggi'] : [...THIRD, 'decal:yard_soil', 'decal:later'] });
/** 안내 글씨가 붙는 곳 [x, 높이, z] */
export const ANCHOR = {
  board: [142, 26, 72], jang: [94, 10, 78],
  sot: [54, 12, 185], cat: [17, 10, 80], laundry: [39, 19, 81], pyeong: [133, 8, 190], pot: [300, 13, 82],
  yard: [118, 5, 79], stone_gran: [10, 5, 105], stone_cop: [275, 5, 93], v_mail: [171, 17, 93], v_sign: [188, 52, 94], v_phone: [155, 14, 70], v_bus: [212, 26, 117], bus_log: [234, 32, 117],
  inn: [62, 22, 76], gran: [6, 17, 74], shed: [106, 15, 68], cop: [311, 24, 78], hall: [22, 27, 181],
};
const at = (id, x, y, row = 'down', flip = false) => ({ id, x, y, row, flip });
/** 장면마다 사람이 서는 자리. places 의 npcs 에 그대로 넣는다 */
export const SEATS = {
  v1_walk: [at('eunchan', 186, 138, 'side', true), at('jeongsik', 158, 94, 'side'), at('malsuk', 119, 171, 'side'), at('suncheol', 148, 171, 'side', true), at('gapsu', 98, 104), at('boksun', 30, 118, 'side', true), at('hyesuk', 54, 95, 'side', true), at('chunho', 76, 168, 'side', true), at('tak', 276, 98, 'side')],
  v2_day: [at('jeongsik', 150, 120), at('gapsu', 84, 92), at('eunchan', 186, 138)],
  v3_day: [at('jeongsik', 141, 119), at('malsuk', 155, 120), at('gapsu', 127, 125), at('suncheol', 168, 127), at('eunchan', 186, 138), at('boksun', 30, 118, 'side', true)],
  v3_rumor: [at('gapsu', 112, 112), at('malsuk', 76, 96), at('suncheol', 62, 130, 'side'), at('jeongsik', 148, 98), at('eunchan', 190, 152, 'side', true)],
  v3_mayor: [at('chunho', 158, 94), at('eunchan', 186, 138)],
  v3_plan: [at('tak', 158, 92, 'side', true)],
  v4_push: [at('tak', 106, 102, 'side'), ...[['gapsu', 34, 134], ['eunchan', 22, 140], ['jeongsik', 34, 144], ['suncheol', 20, 146]].map(([id, x, y], i) => ({ ...at(id, x, y, 'side'), lamp: `hand${i}` }))],      // 넷은 회관 쪽에서 손전등을 들고 온다 (days.json 의 come)
  v4_shove: [at('tak', 106, 102, 'side'), ...[['gapsu', 34, 134], ['eunchan', 22, 140], ['jeongsik', 34, 144], ['suncheol', 20, 146], ['malsuk', 12, 138], ['chunho', 44, 140]].map(([id, x, y]) => at(id, x, y, 'side'))],      // 저녁상에서 일어선 사람만 나온다 (서버의 only)
  v3_ground: [at('boksun', 34, 98, 'side', true), at('tak', 158, 92)],
};
SEATS.v_end_bus = SEATS.v1_walk.filter((p) => !['hyesuk', 'boksun'].includes(p.id)).map((p) => (p.id === 'tak' ? { ...p, x: 297, y: 100 } : p));      // 월요일 아침 정류장. 첫날 그 자리에서 둘만 없다. 탁 형사가 섰던 곳에는 셋째 날부터 돌이 있어서 옆으로 비킨다
