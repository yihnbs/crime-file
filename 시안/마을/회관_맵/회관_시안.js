// 「수상한 마을」 마을회관 안. 바깥 맵(village.js)과 같은 도트, 같은 색표로 지은 걸어 다니는 방.
// 가구는 그림 v_hall_day · v_hall_eve 에 있는 것을 그대로 옮겼다. 자리는 맨 아래 PLACE · ANCHOR · SEATS 에 있다.
import { P, line, write, glyphs } from './art.js';
import { fill } from './toon.js';
import { SUN } from './village.js';

export const H = {
  ink: ['#3a2c38', '#4a3a44'],
  wall: ['#cdb68a', '#e6d5aa', '#f3e6c4', '#fbf3dc'], green: ['#6f8f68', '#8fae84', '#a8c39a'], trim: ['#5a3428', '#7e4c36', '#a06848'],
  ceil: ['#cabf9e', '#e0d8be', '#ece5d0'], floor: ['#cfc09a', '#e2d6b4', '#e8ddbe', '#f3ebd2'],
  wood: ['#6a3e2a', '#93583a', '#b87848', '#d79c60', '#ecbf86'], door: ['#6a3e2e', '#8c5640', '#a86c50'],
  steel: ['#3e5468', '#587288', '#7894a8', '#a6bfcc'], tin: ['#5c6470', '#7e8894', '#aab2b8'],
  white: ['#9ca4a4', '#c6cac2', '#e8e8dc', '#fffdf2'], water: ['#5a94b8', '#8ec0d8', '#c4e4ee'],
  red: ['#96443c', '#c86654', '#e28e78'], leaf: ['#3f6b3c', '#66a04c', '#94c468'], cloth: ['#8a6a34', '#b89450', '#d8b870'],
  book: ['#50342c', '#74503e'], pot: ['#a45c3c', '#cc8054'], sky: ['#8ea6b6', '#a9bccb', '#c4d4dc', '#dfe9ea'], hill: ['#7d95a0', '#96aab2'],
  night: ['#1f2c50', '#2c3f6c', '#40588a', '#5a78a4'], lamp: ['#f0b050', '#ffdc8c', '#fff4cc'], soup: ['#b8482c', '#e07a3c'], turf: SUN.turf, dirt: SUN.dirt,
};
const mul = (c, m) => `#${[1, 3, 5].map((i, j) => { const v = (parseInt(c.slice(i, i + 2), 16) / 255) ** 2.2 * m[j]; return Math.round(Math.min(1, v) ** (1 / 2.2) * 255).toString(16).padStart(2, '0'); }).join('')}`;
/** 저녁의 바깥 색 */
const dim = (c) => mul(c, [0.24, 0.32, 0.5]);
const flat = (c) => `${c}/flat`; const pl = (c) => `${c}/plain`;
const W = H.wood;
const TOP = 12;                  // 상 윗면
const TALL = 62;                 // 뒷벽 높이. 그 위는 천장이다
const box3 = (g, x, y, w, h, c, hi, lo) => { g.r(x, y, w, h, c); g.r(x, y, w, 2, hi); g.r(x, y, 2, h, hi); g.r(x, y + h - 2, w, 2, lo); g.r(x + w - 2, y, 2, h, lo); };

// ------------------------------------------------------------------ 벽, 천장, 바닥
const wall = P('h_wall', (g, w, h) => {
  const Y = (u) => Math.round(h - (u / TALL) * h);
  g.r(0, 0, w, h, H.wall[2]); g.r(0, Y(54), w, Y(50) - Y(54), H.wall[1]); g.r(0, 0, w, Y(54), H.wall[1]); for (let x = 0; x < w; x += 6) g.r(x, Y(50), 6, 2 + Math.round((Math.sin(x / 70) + 1) * 3) * 2, H.wall[1]);
  g.r(0, Y(20), w, h, H.green[2]); g.r(0, Y(20), w, 2, H.green[0]); g.r(0, Y(9), w, h, H.green[1]); for (let x = 0; x < w; x += 6) g.r(x, Y(9) - 2 * Math.round(1.4 + Math.sin(x / 47)), 6, 8, H.green[1]);
  g.r(0, Y(4), w, h, H.trim[1]); g.r(0, Y(4), w, 2, H.trim[2]); g.r(0, h - 4, w, 4, H.trim[0]);
  g.r(0, 0, w, 10, H.trim[1]); g.r(0, 0, w, 2, H.trim[2]); g.r(0, 10, w, 2, H.trim[0]); g.r(0, 12, w, 4, H.wall[0]);
});
/** 천장: 벽 위로 앞쪽을 향해 누운 면. 뒤로 갈수록 줄 사이가 좁아진다 */
const ceiling = P('h_ceil', (g, w, h) => {
  g.r(0, 0, w, h, H.ceil[1]); const rows = [0, 0.13, 0.31, 0.56, 0.9]; const m = w / 2;
  for (const q of rows) g.r(0, h - h * q - 2, w, 2, H.ceil[0]);
  for (let i = -9; i <= 9; i++) line(g, m + i * 78, h, m + i * 104, 0, H.ceil[0], 2);
  g.r(0, h - 6, w, 6, H.ceil[0]);
});
const floorArt = (eve) => P(`h_floor_${eve}`, (g, w, h) => {
  g.r(0, 0, w, h, H.floor[1]); const nx = 19; const s = w / nx; const t = 42;
  for (let j = 0, y = 0; y < h; j++, y += t) for (let i = 0; i < nx; i++) { const k = (i * 7 + j * 11) % 13; if (k === 2 || k === 7) g.r(i * s + 2, y + 2, s - 2, t - 2, H.floor[2]); if (k === 5) { g.r(i * s + 14, y + 12, 16, 2, H.floor[0]); g.r(i * s + 22, y + 14, 12, 2, H.floor[0]); } }
  // 비친 빛: 낮에는 창과 유리문이, 저녁에는 형광등이 바닥에 어린다. 끝은 계단으로 둥글린다
  const X = (x) => ((x + 12) / 344) * w; const Z = (z) => ((z - 57) / 135) * h;
  const gleam = (x0, x1, z0, z1) => { const a = X(x0); const b = X(x1); const p = Math.round(Z(z0) / 2) * 2; const q = Math.round(Z(z1) / 2) * 2; const put = (d, c) => { for (const [i, e] of [[0, 12], [2, 6], [4, 2], [6, 0]]) g.r(a + d + e, p + d + i, b - a - 2 * (d + e), q - p - 2 * (d + i), c); }; put(0, H.floor[2]); put(6, H.floor[3]); };
  if (eve) { gleam(36, 90, 160, 171); gleam(133, 177, 164, 175); gleam(230, 284, 160, 171); } else { gleam(98, 124, 73, 89); gleam(146, 166, 73, 89); gleam(231, 259, 73, 89); gleam(184, 215, 74, 95); }
  for (let y = 0; y < h; y += t) g.r(0, y, w, 2, H.floor[0]); for (let i = 0; i <= nx; i++) g.r(i * s, 0, 2, h, H.floor[0]);
  // 가구 밑의 그늘
  const sh = (x0, x1, z0, z1) => { g.r(X(x0), Z(z0), X(x1) - X(x0), Z(z1) - Z(z0), H.floor[0]); };
  sh(-12, 332, 57, 59.5); sh(94, 230, 112, 141); sh(6, 35, 93, 109); sh(82, 96, 58, 71); sh(96, 127, 58, 71); sh(129, 144, 58, 69); sh(228, 253, 59, 70); sh(262, 292, 58, 71); sh(299, 318, 84, 116); sh(299, 318, 132, 164); sh(8, 32, 57, 61);
  for (const x of BACK) sh(x - 7, x + 7, 98, 110); for (const x of BACK) sh(x - 7, x + 7, 144, 156); sh(234, 248, 117, 131);
});

// ------------------------------------------------------------------ 창과 문
const view = (g, x, y, w, h, eve, seed) => {      // 창밖: 산 두 겹, 이웃집 지붕, 전봇대, 빗줄기
  const s = eve ? H.night : H.sky; const c = eve ? [s[1], s[0], '#18223e', '#141b32', s[2]] : [s[2], H.hill[1], H.hill[0], SUN.roof[0], SUN.roof[2]]; const v = (a) => x + Math.round((w * a) / 2) * 2; const u = (a) => y + Math.round((h * a) / 2) * 2;
  g.ctx.save(); g.ctx.beginPath(); g.ctx.rect(g.ox + Math.round(x), g.oy + Math.round(y), Math.round(w), Math.round(h)); g.ctx.clip();
  g.r(x, y, w, h, c[0]); g.r(x, y, w, h * 0.2, eve ? s[0] : s[1]);
  for (let i = 0; i < w; i += 2) { const p = u(0.46 - 0.1 * Math.sin((i + seed * 31) / 15)); g.r(x + i, p, 2, h, c[1]); const q = u(0.66 - 0.05 * Math.sin((i + seed * 13) / 9)); g.r(x + i, q, 2, h, c[2]); }
  g.r(v(0.26), u(0.16), 2, h, c[3]); g.r(v(0.26) - 6, u(0.22), 14, 2, c[3]);
  if (w > 50) { g.r(v(0.6), u(0.78), w * 0.34, h, eve ? '#141b32' : SUN.wall[2]); g.r(v(0.56), u(0.66), w * 0.42, 4, c[4]); g.r(v(0.54), u(0.66) + 4, w * 0.46, 6, c[3]); g.r(v(0.7), u(0.84), 8, 6, eve ? H.lamp[0] : SUN.wood[1]); }
  else g.r(x, u(0.84), w, h, eve ? '#141b32' : SUN.hill[0]);
  if (!eve) for (let i = 0; i < (w * h) / 420; i++) { const a = (i * 37 + seed * 11) % (w - 2); const b = (i * 53 + seed * 7) % (h - 8); g.r(x + a + 1, y + b, 1, 4, H.sky[3]); g.r(x + a, y + b + 4, 1, 4, H.sky[3]); }
  g.ctx.restore();
};
const windowArt = (eve, seed) => P(`h_win_${eve}_${seed}`, (g, w, h) => {
  const S = H.steel; g.r(0, 0, w, h, H.wall[3]); g.r(0, h - 8, w, 2, H.wall[0]); g.r(4, 2, w - 8, h - 10, H.tin[0]); g.r(6, 4, w - 12, h - 14, H.tin[1]); const m = w >> 1;
  view(g, 10, 8, w - 20, h - 22, eve, seed); g.r(m - 4, 4, 8, h - 14, H.tin[1]); g.r(m - 4, 4, 2, h - 14, H.tin[0]); g.r(m + 3, 4, 2, h - 14, H.tin[0]); g.r(m - 1, h * 0.45, 2, 8, S[0]);
  g.r(10, 8, w - 20, 2, H.tin[0]); g.r(0, h - 6, w, 6, H.wall[1]); g.r(0, h - 2, w, 2, H.wall[0]);
});
const glassDoor = (eve) => P(`h_gdoor_${eve}`, (g, w, h) => {
  const S = H.steel; g.r(0, 0, w, h, S[1]); g.r(0, 0, w, 2, S[3]); g.r(0, 0, 2, h, S[0]); g.r(w - 2, 0, 2, h, S[0]); const t = Math.round(h * 0.2); const m = Math.round(w * 0.64);
  view(g, 8, 8, m - 12, t - 10, eve, 3); view(g, m + 2, 8, w - m - 10, t - 10, eve, 8); g.r(4, t + 2, w - 8, h, S[0]); g.r(6, t + 4, m - 8, h, S[2]); g.r(6, t + 4, m - 8, 2, S[3]); g.r(m + 2, t + 4, w - m - 8, h, S[2]); g.r(m + 2, t + 4, w - m - 8, 2, S[3]);
  g.r(14, t + 14, m - 24, h * 0.36, S[0]); view(g, 16, t + 16, m - 28, h * 0.36 - 4, eve, 5); g.r(m + 9, t + 14, w - m - 22, h * 0.36, S[0]); view(g, m + 11, t + 16, w - m - 26, h * 0.36 - 4, eve, 2);
  g.r(m - 20, h * 0.68, 14, 4, H.white[1]); g.r(m - 10, h * 0.68, 4, 8, H.white[0]); g.r(6, h - 8, w - 12, 8, S[1]); for (const [x, q] of [[6, 4], [m - 14, 4], [m - 10, 8], [w - 14, 6]]) g.r(x, h - q, 6, q, H.trim[2]);
});
const sideDoor = P('h_sdoor', (g, w, h) => {
  const D = H.door; g.r(0, 0, w, h, D[0]); g.r(0, 0, w, 2, H.trim[2]); g.r(0, 0, 2, h, H.trim[2]); g.r(8, 8, w - 16, h, D[1]); g.r(8, 8, w - 16, 2, D[0]); g.r(18, 22, w - 36, h * 0.42, D[0]); g.r(20, 26, w - 40, h * 0.42 - 6, D[2]); g.r(20, 26, w - 40, 2, D[1]);
  g.r(w - 24, h * 0.62, 10, 4, H.white[1]); g.r(w - 16, h * 0.62 - 2, 4, 9, H.white[0]);
});

// ------------------------------------------------------------------ 벽에 걸린 것
/** 시계. 저녁 그림의 바늘은 일곱 시, 낮은 아홉 시다 */
const clock = (k, x, y, eve) => {
  const N = 21; const c = 10; const rows = Array.from({ length: N }, (_, j) => Array.from({ length: N }, (__, i) => { const d = Math.hypot(i - c, j - c); return d > 10.3 ? '.' : d > 9.3 ? 'k' : d > 7.6 ? 'w' : d > 6.8 ? 'k' : (i === c || j === c) && d > 5 ? 'm' : 'f'; }));
  for (let i = 0; i < 6; i++) rows[c - i][c] = 'h'; if (eve) for (const [i, j] of [[0, 1], [-1, 2], [-1, 3], [-2, 4]]) rows[c + j][c + i] = 'h'; else for (let i = 1; i < 5; i++) rows[c][c - i] = 'h';
  dots(k, x, y, 57.8, rows.map((r) => r.join('')), { k: H.trim[0], w: H.trim[2], f: H.white[3], m: H.white[0], h: H.ink[0] });
};
const calendar = P('h_cal', (g, w, h) => { g.r(0, 0, w, h, H.white[0]); g.r(1, 2, w - 2, h - 4, H.white[3]); g.r(0, 0, w, 3, H.tin[0]); const p = Math.round(h * 0.42); g.r(3, 5, w - 6, p - 5, H.sky[2]); g.r(3, p - 7, w - 6, 7, H.leaf[2]); g.r(3, p - 4, w - 6, 4, H.leaf[1]); for (let y = p + 5; y < h - 4; y += 5) for (let x = 4; x < w - 5; x += 5) g.r(x, y, 3, 2, x < 6 ? H.red[1] : H.white[0]); });
const boardArt = P('h_board', (g, w, h) => {
  g.r(0, 0, w, h, H.trim[0]); g.r(1, 1, w - 2, h - 2, H.trim[2]); g.r(5, 5, w - 10, h - 10, H.trim[0]); g.r(7, 7, w - 14, h - 14, '#5f8a62'); g.r(7, 7, w - 14, 3, '#4d7452');
  const sheet = (x, y, a, b, n) => { g.r(x + 2, y + 2, a, b, '#4d7452'); g.r(x, y, a, b, H.white[3]); g.r(x, y + b - 2, a, 2, H.white[1]); g.r(x + (a >> 1) - 1, y - 2, 4, 4, H.red[1]); for (let i = 0, v = y + 8; v < y + b - 4; v += 4, i++) g.r(x + 4, v, a - 8 - ((i * n) % 3) * 4, 2, H.white[0]); };
  sheet(13, 14, 24, 32, 1); const x = 45; g.r(x + 2, 13, 44, 42, '#4d7452'); g.r(x, 11, 44, 42, H.white[3]); g.r(x + 20, 9, 4, 4, H.red[1]); const t = glyphs('식단표', 'small'); write(g, '식단표', x + ((44 - t.w) >> 1), 15, H.ink[0], 'small'); for (let j = 0; j < 4; j++) { g.r(x + 4, 28 + j * 6, 8, 3, H.red[2]); g.r(x + 15, 28 + j * 6, 24 - ((j * 5) % 9), 2, H.white[0]); }
  sheet(93, 14, 20, 24, 2); sheet(96, 43, 14, 11, 1);
});
const poster = P('h_poster', (g, w, h) => { g.r(0, 0, w, h, H.trim[0]); g.r(1, 1, w - 2, h - 2, H.trim[2]); g.r(5, 5, w - 10, h - 10, H.white[2]); g.r(9, 9, w - 18, 7, H.green[1]); for (let y = 22; y < h - 22; y += 5) g.r(9, y, w - 18 - ((y * 7) % 11), 2, H.white[0]); g.r(9, h - 18, 12, 9, H.red[2]); g.r(24, h - 18, w - 34, 2, H.white[0]); g.r(24, h - 12, w - 38, 2, H.white[0]); });
/** 점 그림 한 장을 세운다. 한 점 = 화면 2칸 */
const dots = (k, x, y, z, rows, ink, sx = 0.5263, sy = 0.668, glow = 0) => k.hold(z, () => rows.forEach((row, j) => { for (let a = 0; a < row.length;) { let b = a + 1; while (b < row.length && row[b] === row[a]) b++; const c = ink[row[a]]; const t = y + (rows.length - j) * sy; if (c) k.poly([[x + a * sx, t - sy, z], [x + b * sx, t - sy, z], [x + b * sx, t, z], [x + a * sx, t, z]], [[0, 0], [1, 0], [1, 1], [0, 1]], null, c, glow); a = b; } }));
const PLANT = ['....l...l..', '..l.ll.ll..', '.ll.gl.lg.l', '..lgglgl.ll', 'l.glglglgl.', '.llglgglg..', '...gglgg...', '..kkkkkkk..', '..koooook..', '...kpppk...', '...kpppk...', '...kkkkk...'];
const plantInk = { l: H.leaf[1], g: H.leaf[0], k: H.trim[0], o: H.pot[1], p: H.pot[0] };
const BAG = ['......kk......', '.....kttk.....', '.....t..t.....', '....t....t....', '....t....t....', '...t......t...', '...t......t...', '..t........t..', '..t........t..', '.t..........t.', '.kkkkkkkkkkkk.', 'kccccccccccccк'.replace('к', 'k'), 'kchhhhhhhhhhck', 'kchhhhhhhhhhck', 'kcchhhhhhhhcck', 'kbccccccccccbk', 'kbbbbkddkbbbbk', 'kccccbddbccccк'.replace('к', 'k'), 'kcccccccccccck', 'kcccccccccccck', 'kbccccccccccbk', '.kkkkkkkkkkkk.'];

// ------------------------------------------------------------------ 가구
const plank = (c, d, hi) => P(`h_plank_${c}`, (g, w, h) => { g.r(0, 0, w, h, c); for (const [x, y, l] of [[0.06, 0.24, 0.2], [0.42, 0.4, 0.26], [0.7, 0.2, 0.18], [0.16, 0.68, 0.24], [0.58, 0.76, 0.24]]) g.r(Math.round(w * x), Math.round((h * y) / 2) * 2, w * l, 2, d); g.r(0, 0, w, 2, d); g.r(0, h - 2, w, 2, hi); g.r(0, 0, 2, h, hi); g.r(w - 2, 0, 2, h, d); });
const slat = P('h_slat', (g, w, h) => { g.r(0, 0, w, h, W[2]); g.r(0, 0, w, 2, W[4]); g.r(0, h - 2, w, 2, W[1]); g.r(8, h * 0.42, w * 0.4, 2, W[1]); });
/** 의자. at: (x, z) 앉는 자리의 가운데. dir: 등받이가 있는 쪽 'n'(벽 쪽) · 's'(화면 쪽) · 'e'(오른쪽) */
function chair(k, x, z, dir) {
  const leg = (a, b, h) => k.box(a, 0, b, 1.5, h, 1.5, { f: flat(W[1]), t: flat(W[3]), all: flat(W[0]) });
  if (dir === 'e') { for (const b of [z - 5, z + 3.5]) { leg(x - 5.5, b, 7); leg(x + 4.5, b, 20); } k.box(x - 6, 7, z - 5.5, 11, 1.4, 11, { f: flat(W[2]), t: flat(W[3]), all: flat(W[1]) }); k.box(x + 4.5, 11, z - 5, 1.6, 7.4, 10, { f: flat(W[1]), t: flat(W[4]), all: flat(W[2]) }); return; }
  const b = dir === 'n' ? z - 6 : z + 4.6; const f = dir === 'n' ? z + 4 : z - 5;
  for (const a of [x - 6.4, x + 4.9]) { leg(a, b, 18.6); leg(a, f, 7); }
  k.box(x - 6.6, 7, z - 5.4, 13.2, 1.4, 10.4, { f: pl(W[2]), t: flat(W[3]), all: flat(W[1]) }); k.box(x - 5.2, 10.6, b + 0.2, 10.4, 7, 1.1, { f: slat, t: flat(W[4]), all: flat(W[1]) });
}
/** 긴 의자, 등받이가 벽 쪽 */
function bench(k, x, z, w) {
  for (const a of [x, x + w - 1.8]) { k.box(a, 0, z, 1.8, 16.4, 1.8, { f: flat(W[1]), t: flat(W[3]), all: null }); k.box(a, 0, z + 8, 1.8, 6.4, 1.8, { f: flat(W[1]), t: flat(W[3]), all: null }); }
  k.box(x - 0.6, 6.4, z, w + 1.2, 1.5, 10.6, { f: pl(W[1]), t: plank(W[3], W[2], W[4]), all: flat(W[1]) }); k.box(x + 1.2, 9.4, z + 0.2, w - 2.4, 6.2, 1.2, { f: slat, t: flat(W[4]), all: null });
}
/** 오른쪽 벽에 붙은 긴 의자, 등받이가 오른쪽 */
function sideBench(k, x, z, d) {
  for (const b of [z, z + d - 1.8]) { k.box(x + 0.4, 0, b, 1.8, 6.4, 1.8, { f: flat(W[1]), all: flat(W[0]) }); k.box(x + 11.4, 0, b, 1.8, 8, 1.8, { f: flat(W[1]), t: flat(W[3]), all: flat(W[0]) }); }
  k.box(x, 6.4, z, 12, 1.5, d, { f: pl(W[1]), t: P('h_sbench', (g, w, h) => { g.r(0, 0, w, h, W[3]); g.r(0, 0, 2, h, W[4]); g.r(w * 0.36, 0, 2, h, W[2]); g.r(w * 0.7, 0, 2, h, W[2]); g.r(0, 0, w, 2, W[2]); g.r(0, h - 2, w, 2, W[4]); }), all: flat(W[1]) });
  // 등받이는 뒤로 기울어서 안쪽 면이 보인다
  const [a, b, e, f] = [z + 0.6, z + d - 0.6, x + 11.4, x + 16]; k.poly([[e, 8.6, b], [f, 17, b], [f, 17, a], [e, 8.6, a]], [[0, 0], [1, 0], [1, 1], [0, 1]], null, W[2]); k.poly([[e + 3.6, 15.2, b], [f, 17, b], [f, 17, a], [e + 3.6, 15.2, a]], [[0, 0], [1, 0], [1, 1], [0, 1]], null, W[3]); k.poly([[e, 8.6, b], [e + 0.8, 8.6, b], [f + 0.8, 17, b], [f, 17, b]], [[0, 0], [1, 0], [1, 1], [0, 1]], null, W[1]); k.box(f, 16.2, a, 1.2, 1.2, b - a, { f: flat(W[1]), t: flat(W[4]), all: null });
}
const drawers = P('h_desk', (g, w, h) => { g.r(0, 0, w, h, W[1]); const a = Math.round(w * 0.56); box3(g, 2, 3, a - 4, 13, W[2], W[3], W[0]); g.r(4, 18, a - 6, h, W[0]); for (const y of [3, 20]) { box3(g, a, y, w - a - 3, 15, W[2], W[3], W[0]); g.r(a + ((w - a) >> 1) - 8, y + 7, 14, 3, H.tin[2]); g.r(a + ((w - a) >> 1) - 8, y + 10, 14, 2, W[0]); } });
const cupboard = P('h_cup', (g, w, h) => { g.r(0, 0, w, h, W[1]); const m = w >> 1; for (const x of [4, m + 1]) { box3(g, x, 5, m - 5, h - 14, W[2], W[3], W[0]); g.r(x + 6, 11, m - 17, 2, W[1]); g.r(x + 6, 11, 2, h - 27, W[1]); } g.r(m - 7, h * 0.38, 3, 9, H.white[1]); g.r(m + 5, h * 0.38, 3, 9, H.white[1]); g.r(0, h - 5, w, 5, W[0]); });
const aircon = P('h_air', (g, w, h) => { const c = H.white; g.r(0, 0, w, h, c[2]); g.r(0, 0, w, 2, c[3]); g.r(w - 3, 0, 3, h, c[1]); g.r(5, 7, w - 11, 22, c[0]); for (let y = 9; y < 28; y += 5) g.r(6, y, w - 13, 3, H.tin[0]); g.r(14, 34, w - 28, 6, H.tin[1]); g.r(16, 36, 4, 2, H.lamp[0]); g.r(5, 46, w - 11, 2, c[1]); for (let y = 58; y < h - 10; y += 6) { g.r(6, y, w - 14, 2, c[0]); g.r(6, y + 2, w - 14, 2, c[3]); } g.r(0, h - 5, w, 5, c[0]); });
const cooler = P('h_cool', (g, w, h) => { const c = H.white; g.r(0, 0, w, h, c[2]); g.r(0, 0, w, 2, c[3]); g.r(w - 3, 0, 3, h, c[1]); g.r(8, 9, w - 17, 19, H.tin[1]); g.r(8, 9, w - 17, 3, H.tin[0]); g.r(12, 14, 4, 6, H.red[1]); g.r(w - 18, 14, 4, 6, H.water[0]); g.r(8, 26, w - 17, 3, c[0]); g.r(6, 34, w - 14, h - 40, c[1]); g.r(8, 36, w - 18, h - 44, c[2]); g.r(0, h - 3, w, 3, c[0]); });

function shell(k, eve) {
  k.part('shell', () => {
    k.box(-12, 0, 53, 344, TALL, 4, { f: wall, all: null });
    // 천장
    const R = k.atlas.art('h_ceil|', 1300, 152, ceiling); k.hold(57, () => k.poly([[-12, TALL, 57], [332, TALL, 57], [332, TALL + 51, 57], [-12, TALL + 51, 57]], [[0, 0], [1, 0], [1, 1], [0, 1]], R));
    k.quad([-14, -0.1, 246], [334, -0.1, 246], [334, -0.1, 57], [-14, -0.1, 57], null, eve ? dim(H.dirt[1]) : H.dirt[1]);
    k.floor(-12, 57, 332, 192, 0.01, k.atlas.face(floorArt(eve), 344, 135, 't'));
  });
  k.part('room', () => {
    // 형광등 셋. 천장에 붙어 있다
    for (const [x, y, w] of [[36, 78, 54], [133, 70, 44], [230, 78, 54]]) { k.box(x, y, 58, w, 6.4, 1, { f: P(`h_tube_${w}`, (g, a, b) => { g.r(0, 0, a, b, H.tin[0]); g.r(2, 2, a - 4, b - 4, H.white[1]); for (const v of [4, b - 9]) { g.r(8, v, a - 16, 5, H.lamp[2]); g.r(8, v + 4, a - 16, 1, H.lamp[1]); } g.r(4, 2, 4, b - 4, H.tin[2]); g.r(a - 8, 2, 4, b - 4, H.tin[2]); }), all: null }, { glow: { f: 0.9 } }); }
    // 옆벽과 앞벽은 낮게 잘라 냈다. 앞벽 너머는 회관 뒤뜰이다
    for (const x of [-14, 324]) k.box(x, 0, 57, 10, 8, 138, { f: pl(H.wall[1]), t: flat(H.trim[1]), all: flat(H.wall[1]) });
    k.box(-4, 0, 191, 328, 8, 4, { f: P('h_front', (g, w, h) => { g.r(0, 0, w, h, H.wall[1]); g.r(0, 0, w, 2, H.wall[3]); g.r(0, h - 9, w, 9, H.green[1]); g.r(0, h - 10, w, 2, H.green[0]); }), t: flat(H.trim[1]), all: null });
    k.floor(-14, 195, 334, 246, 0.02, k.atlas.face(P(`h_yard_${eve}`, (g, w, h) => {
      const o = eve ? dim : (c) => c; g.r(0, 0, w, h, o(SUN.low)); g.r(0, 0, w, 10, o(H.dirt[0])); for (let x = 0; x < w; x += 8) g.r(x, 8, 8, Math.round((1 + Math.sin(x / 31)) * 2) * 2, o(H.dirt[0]));
      for (let i = 0; i < 70; i++) { const x = (i * 197) % w; const y = 24 + ((i * 71) % (h - 30)); g.r(x, y, 14, 4, o(H.turf[i % 3 ? 2 : 0])); g.r(x + 6, y - 4, 10, 4, o(H.turf[i % 3 ? 2 : 0])); }
      for (let i = 0; i < 46; i++) { const x = (i * 283) % w; const y = 40 + ((i * 47) % (h - 40)); for (let j = -2; j <= 2; j++) line(g, x + j * 2, y, x + j * 5, y - 12 - ((i * 5 + j) % 7), o(SUN.dry[i % 3]), 2); }
    }), 348, 51, 't'));
  });
}
function back(k, eve) {
  k.part('room', () => {
    k.box(8, 0, 57, 24, 43, 1, { f: sideDoor, all: flat(H.door[0]) }); clock(k, 33.6, 43.4, eve); k.box(34.6, 24, 57, 9, 15.6, 0.5, { f: calendar, all: null });
    [[98, 26, 1], [146, 21, 4], [231, 28, 6]].forEach(([x, w, s]) => k.box(x, 24, 57, w, 23, 0.7, { f: windowArt(eve, s), t: flat(H.wall[1]), all: null }, { glow: { f: eve ? 0.95 : 0 } }));
    dots(k, 116.4, 25.6, 58.6, PLANT, plantInk); dots(k, 148, 25.6, 58.6, PLANT, plantInk); dots(k, 235.6, 25.6, 58.6, PLANT, plantInk);
    k.box(182, 0, 57, 35, 51, 1, { f: glassDoor(eve), all: flat(H.steel[0]) }); k.box(219.6, 28, 57, 7.4, 13, 0.5, { f: calendar, all: null }); k.box(295, 25, 57, 19, 22, 0.8, { f: poster, all: flat(H.trim[0]) });
    k.floor(184, 60, 215, 70, 0.05, k.atlas.face(P('h_mat', (g, w, h) => { g.r(0, 0, w, h, H.green[0]); g.r(2, 2, w - 4, h - 4, H.green[1]); for (let x = 6; x < w - 4; x += 6) g.r(x, 4, 2, h - 8, H.green[0]); }), 31, 10, 't'));
    // 대걸레 꽂은 양동이
    k.rod([39.6, 3, 62.4], [36, 21, 58.6], 0.6, flat(W[2])); k.cyl(40, 0, 63.5, 3.4, 4.3, 7.4, 14, flat(H.red[1]), { top: flat(H.red[0]) }); k.cyl(40, 6.4, 63.5, 4.6, 4.6, 1, 14, flat(H.red[2]), { top: null });
    // 정수기
    k.box(83, 0, 59, 11.6, 19, 9.6, { f: cooler, t: flat(H.white[3]), all: flat(H.white[1]) }); k.cyl(88.8, 19, 64, 3, 3, 1.4, 14, flat(H.water[0]), { top: null }); k.cyl(88.8, 20.4, 64, 4.4, 4.4, 9.6, 14, P('h_bottle', (g, w, h) => { g.r(0, 0, w, h, H.water[1]); g.r(w * 0.2, 0, 5, h, H.water[2]); for (const y of [0.3, 0.62]) g.r(0, h * y, w, 2, H.water[0]); g.r(0, 0, w, 2, H.water[2]); }), { top: flat(H.water[2]) });
    bench(k, 98, 59, 27);
    k.box(130, 0, 59, 13, 37, 8.6, { f: aircon, t: flat(H.white[3]), all: flat(H.white[1]) });
    // 휴지통, 작은 책상
    k.cyl(224, 0, 62.6, 2.8, 3.5, 7.4, 12, pl(H.tin[0]), { top: flat(H.ink[0]) }); k.cyl(224, 6.6, 62.6, 3.8, 3.8, 0.9, 12, flat(H.tin[1]), { top: null });
    for (const [x, z] of [[230.4, 60], [249, 60], [230.4, 67], [249, 67]]) k.box(x, 0, z, 1.3, 11, 1.3, flat(H.tin[0])); k.box(231, 8, 66.6, 18.6, 3, 0.6, flat(H.tin[1])); k.box(229.4, 11, 59, 22, 1.6, 10, { f: pl(W[2]), t: plank(W[3], W[2], W[4]), all: null });
    // 서랍장과 꽃병
    k.box(264, 0, 58.6, 27, 17, 10, { f: cupboard, t: null, all: flat(W[1]) }); k.box(263.2, 17, 58.2, 28.6, 1.4, 11, { f: pl(W[3]), t: plank(W[3], W[2], W[4]), all: null });
    k.cyl(268.6, 18.4, 64, 1.8, 2.7, 3, 12, flat(H.water[0]), { top: null }); k.cyl(268.6, 21.4, 64, 2.7, 1.7, 2.8, 12, flat(H.water[1]), { top: flat(H.leaf[0]) }); dots(k, 265.4, 24, 64, PLANT.slice(0, 7), plantInk);
  });
  k.part('spot:h_menu', () => k.box(47, 26, 57, 33, 21, 0.8, { f: boardArt, all: flat(H.trim[0]) }));
  k.part('spot:h_mailbag', () => { k.box(173.2, 41.6, 57, 1.6, 1.6, 1.6, flat(H.tin[0])); dots(k, 170.2, 27.4, 58.4, BAG, { k: H.book[0], t: H.cloth[0], c: H.cloth[1], h: H.cloth[2], b: H.cloth[0], d: H.white[2] }); });
  k.part('spot:h_photo', () => { k.box(280.4, 18.4, 63, 8.4, 9.4, 1, { f: P('h_photo', (g, w, h) => { g.r(0, 0, w, h, H.trim[0]); g.r(1, 1, w - 2, h - 2, H.trim[2]); g.r(4, 4, w - 8, h - 8, H.white[2]); g.r(6, 6, w - 12, h - 12, '#c8b48c'); for (const [x, y] of [[8, 12], [14, 10], [20, 12]]) { g.r(x, y, 4, 4, H.ink[1]); g.r(x - 1, y + 4, 6, h - y - 10, H.book[1]); } }), t: flat(H.trim[2]), all: flat(H.trim[0]) }); });
}
const bowl = (k, x, z, r = 2.5) => { k.cyl(x, 0, z, r * 0.6, r, r * 0.86, 14, flat(H.white[1]), { top: flat(H.white[0]) }); k.cyl(x, r * 0.86, z, r * 0.82, r * 0.5, 0.9, 12, flat(H.white[2]), { top: flat(H.white[3]) }); };
const dish = (k, x, z, c) => { k.cyl(x, 0, z, 1.6, 2.4, 0.7, 14, flat(H.white[1]), { top: flat(H.white[3]) }); k.cyl(x, 0.7, z, 1.5, 1, 0.6, 10, flat(c[0]), { top: flat(c[1]) }); };
export const BACK = [106, 134, 162, 190, 218];     // 상에 앉는 자리의 x. 벽 쪽 다섯, 화면 쪽 다섯이 마주 본다
function table(k, eve) {
  k.part('room', () => { for (const x of BACK) chair(k, x, 104, 'n'); chair(k, 241, 124, 'e'); });
  k.part('spot:h_table', () => {
    for (const x of [94, 160, 227.6]) for (const z of [109.4, 137]) k.box(x, 0, z, 2.6, TOP - 1.6, 2.6, { f: flat(W[1]), all: flat(W[0]) });
    k.box(95, TOP - 4.4, 138.6, 134, 2.8, 0.8, flat(W[1])); const t = P('h_table', (g, w, h) => { plank(W[3], W[2], W[4])(g, w, h); g.r((w >> 1) - 1, 0, 2, h, W[1]); for (const x of [0.12, 0.62]) { g.r(w * x, h * 0.42, 110, 4, W[4]); g.r(w * x + 22, h * 0.42 + 4, 110, 4, W[4]); g.r(w * x + 40, h * 0.42 + 8, 66, 2, W[4]); } });
    k.box(92, TOP - 1.6, 108, 140, 1.6, 33, { f: pl(W[2]), t, all: null });
  });
  k.part('room', () => { for (const x of BACK) chair(k, x, 149, 's'); });
  if (eve) k.part('decal:dinner', () => k.at(0, TOP, 0, () => {
    for (const x of BACK) { bowl(k, x, 113.4); bowl(k, x + 9.6, 129.4); k.rod([x + 4, 0.2, 115.4], [x + 4.6, 0.2, 111.4], 0.24, flat(H.white[2])); } bowl(k, 226.6, 119);
    k.cyl(150, 0, 120.4, 6.8, 6.8, 0.6, 18, flat(H.trim[0]), { top: flat(H.trim[1]) }); k.cyl(150, 0.6, 120.4, 5, 6, 2.8, 18, flat(H.ink[1]), { top: flat(H.soup[0]) }); k.cyl(150, 3.3, 120.4, 4.6, 4.6, 0.12, 16, flat(H.soup[1]), { top: flat(H.soup[1]) }); for (const [a, b, c] of [[-2, 0.6, H.leaf[2]], [1.6, -1.6, H.white[3]], [2, 1.4, H.leaf[1]], [-0.6, -2, H.soup[0]]]) k.box(150 + a, 3.4, 120.4 + b, 1.3, 0.3, 1.3, flat(c));
    for (const [x, z, c] of [[98.6, 121.4, H.lamp], [111.6, 120.8, H.soup], [124, 120.4, H.leaf], [135.6, 121.6, H.lamp], [163, 121.4, H.leaf], [176, 120.6, H.soup], [189, 121.8, H.lamp], [202, 120.6, H.leaf], [214, 121.4, H.soup]]) dish(k, x, z, c);
  }));
}
function rest(k) {
  k.part('spot:h_book', () => {
    for (const z of [94, 105.4]) for (const x of [7, 31]) k.box(x, 0, z, 2, 11, 2, { f: flat(W[1]), all: flat(W[0]) }); k.box(7, 3.4, 106.6, 26, 8, 0.6, { f: drawers, all: null }); k.box(5.4, 11.4, 92.6, 29, 1.6, 16, { f: pl(W[2]), t: plank(W[3], W[2], W[4]), all: null });
  });
  k.part('room', () => {
    sideBench(k, 300, 85, 30); sideBench(k, 300, 133, 30);
  });
  k.part('spot:h_book', () => k.at(0, 13, 0, () => { k.box(13, 0, 96.4, 13, 2.2, 8.6, { f: P('h_leafs', (g, w, h) => { g.r(0, 0, w, h, H.white[1]); g.r(0, 0, w, 2, H.book[1]); g.r(0, h - 2, w, 2, H.book[0]); g.r(0, 0, 3, h, H.book[0]); g.r(4, 3, w, 1, H.white[0]); }), t: P('h_cover', (g, w, h) => { g.r(0, 0, w, h, H.book[1]); g.r(0, 0, 7, h, H.book[0]); g.r(0, 0, w, 1, H.book[0]); g.r(17, 4, w - 24, h - 9, H.cloth[2]); g.r(20, 7, w - 30, 2, H.book[0]); g.r(20, 11, w - 34, 1, H.book[0]); }), all: flat(H.book[0]) }); }));
}
export function buildVHall(k, look) { const eve = !!look.eve; shell(k, eve); back(k, eve); rest(k); table(k, eve); }

// ------------------------------------------------------------------ 빛. 바깥 맵과 똑같이 그림의 색에 단계만 곱한다
const ALL = [...new Set([...Object.values(H).flat(), ...Object.values(SUN).flat(), '#5f8a62', '#4d7452', '#c8b48c'])]; const OUT = [...SUN.turf, ...SUN.dry, ...SUN.dirt, SUN.low].map(dim);
const base = { yaw: 0, pitch: 38, ppu: 1.9, target: [160, 0, 87], walls: [], hemi: ['#ffffff', '#cfcfcf', 3.2], front: ['#ffffff', 0], lights: [], sky: 'in', grade: { uExposure: 1, uContrast: 1, uSat: 1, uVig: 0, uBloom: 0, uAO: 0.5, uLevels: 32, uChroma: 72, uDither: 0 } };
const D1 = [0.98, 0.98, 0.97]; const D2 = [0.84, 0.82, 0.86]; const E1 = [1, 0.91, 0.74]; const E2 = [0.82, 0.66, 0.54]; const SHADE = [...H.floor, ...H.floor.map((c) => mul(c, [0.7, 0.62, 0.56])), ...H.floor.map((c) => mul(c, [0.5, 0.42, 0.4]))];
export const HALL_DAY = { ...base, tag: 'vh_day', name: '마을회관, 비 오는 낮', toon: { edge: 2.2, tint: 0, steps: [[0.84, D2], [9, D1]] }, fill: [0.05, 0.05, 0.05], palette: [...new Set([...ALL.map((c) => mul(c, D1)), ...ALL.map((c) => mul(c, D2)), ...ALL, ...SHADE])] };
export const HALL_EVE = { ...base, tag: 'vh_eve', name: '마을회관, 저녁 밥상', eve: true, toon: { edge: 2.2, tint: 0, steps: [[0.84, E2], [9, E1]] }, fill: [0.06, 0.03, 0], palette: [...new Set([...ALL.map((c) => mul(c, E1)), ...ALL.map((c) => mul(c, E2)), ...SHADE.map((c) => mul(c, E1)), ...OUT, ...OUT.map((c) => mul(c, E1)), ...H.night, ...H.lamp, '#18223e', '#141b32', ...H.steel.map((c) => mul(c, E1))])] };
/** 국솥과 밥에서 오르는 김 */
export const EVE_LIFE = { dust: [[14, '#fff0d8', (r) => [146 + r() * 8, TOP + 4 + r() * 2, 119 + r() * 3], { size: 2, life: [1.8, 1.6], drift: 5, rise: [8, 6], power: 0.5 }]] };

// ------------------------------------------------------------------ 자리 (places.js 의 칸 320×180)
export const PLACE = {
  blocks: [
    [0, 0, 320, 60], [36, 57, 45, 68], [83, 57, 95, 70], [97, 57, 126, 71], [129, 57, 144, 69], [220, 57, 252, 70], [262, 57, 293, 71],
    [4, 92, 36, 109],                              // 장부 책상
    [92, 98, 232, 155], [234, 117, 248, 131],      // 상과 의자 열, 끝자리 의자
    [298, 84, 320, 116], [298, 132, 320, 164],     // 벽에 붙은 긴 의자 둘
    [0, 178, 320, 180], [0, 0, 3, 180], [317, 0, 320, 180],
  ],
  spots: [
    { id: 'h_book', x: 24, y: 106, r: 20 }, { id: 'h_menu', x: 63, y: 62, r: 14 }, { id: 'h_mailbag', x: 173, y: 62, r: 10 }, { id: 'h_photo', x: 281, y: 72, r: 12 }, { id: 'h_table', x: 122, y: 156, r: 12 },
  ],
  exits: [{ to: 'village', x: 199, y: 62, r: 11 }],
  spawn: { _: { x: 199, y: 72, facing: 'down' } },
};
export const ANCHOR = { h_book: [20, 18, 98], h_menu: [63, 49, 58], h_mailbag: [174, 44, 58], h_photo: [284, 30, 63], h_table: [148, 14, 138], village: [199, 53, 58] };
const at = (id, x, y, row = 'down', flip = false, r = 28) => ({ id, x, y, row, flip, r });
export const SEATS = {
  // 저녁: 벽 쪽 다섯은 얼굴이, 화면 쪽 넷은 등이 보인다. 화면 쪽 가운데가 내 자리, 오른쪽 끝 의자는 비어 있다
  dinner: [at('eunchan', 106, 104), at('suncheol', 134, 104), at('chunho', 162, 104), at('boksun', 190, 104), at('tak', 218, 104), at('hyesuk', 106, 149, 'up'), at('gapsu', 134, 149, 'up'), at('jeongsik', 190, 149, 'up'), at('malsuk', 218, 149, 'up')],
  morning: [at('gapsu', 134, 104), at('chunho', 70, 88, 'side', false, 22), at('hyesuk', 84, 116, 'side', true, 22)],
  day2: [at('suncheol', 134, 104), at('chunho', 70, 88, 'side', false, 22)],
  day2_malsuk: [at('suncheol', 134, 104), at('chunho', 70, 88, 'side', false, 22), at('malsuk', 226, 86, 'side', true, 22)],
  day3: [at('chunho', 70, 88, 'side', false, 22)],
};
