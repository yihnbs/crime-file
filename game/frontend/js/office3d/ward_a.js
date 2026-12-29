// 시안 A: 302호 병실 (3D 그대로, 도트·색·빛만 다시). 가구 자리는 ward.js 와 같다. 주소에 ?art=a 를 붙이면 나온다.
// 규칙: 방도 인물과 같은 1280×720 도트, 색은 아래 표 48개만, 빛은 단계로 끊고, 어두운 쪽은 푸르게·밝은 쪽은 따뜻하게.
import { P, line, glyphs, write } from './art.js';
import { M, at, blink } from './office.js';
import { shell, doorway } from './parts.js';
import { ramp } from './paint.js';
import { flip } from './alive.js';
import { ANCHOR } from './ward.js';

export { ANCHOR };
/** 병실 색표: 재질마다 어두운 색 → 밝은 색 */
export const RAMP = {
  ink: ['#12141f', '#1d2233'],
  wall: ['#2c3f4b', '#3f5a62', '#587a7c', '#7a9c97', '#a2bfb2', '#cfd0a0'],
  floor: ['#2b3950', '#3d506a', '#546b82', '#70899b', '#93aab4', '#b9cbcc'],
  white: ['#4a5670', '#6b7a92', '#93a3b4', '#bccad0', '#e4ebe6', '#fffbea'],
  teal: ['#1d4250', '#2b6068', '#3f8580', '#6bac9c'],
  wood: ['#3f3040', '#6a4c4a', '#98735a', '#c49d74', '#e8cb9a'],
  rose: ['#4f3350', '#81506c', '#b6788a', '#dfa8a6'],
  red: ['#6b2538', '#a83c44', '#dc6a52'],
  gold: ['#b8742f', '#eaa943', '#ffe08a'],
  leaf: ['#1f4a3c', '#38734a', '#6ea858'],
  beam: ['#63e6a0', '#8fb4cc', '#c4dde4'],
  navy: ['#26324e', '#38507a'],
  lamp: ['#a5946c'],
};
const R = RAMP; const MATT = 10.4; const CAB = 13; const TABLE = 9;
const C = { steel: `${R.white[3]}/metal`, dsteel: `${R.white[1]}/plain`, shell: `${R.white[4]}/plain`, side: `${R.white[3]}/plain`, cab: `${R.white[3]}/plain`, cabTop: `${R.white[4]}/plain`, ink: `${R.ink[1]}/flat` };

// ------------------------------------------------------------------ 그림 (점 하나 = 화면 1280×720 의 한 칸)
/** 다각형을 계단 모서리로 칠한다 */
const fill = (g, pts, c) => { const ys = pts.map((p) => p[1]); for (let y = Math.ceil(Math.min(...ys)); y <= Math.max(...ys); y++) { const xs = []; pts.forEach(([ax, ay], i) => { const [bx, by] = pts[(i + 1) % pts.length]; if (ay > y !== by > y) xs.push(ax + ((y - ay) * (bx - ax)) / (by - ay)); }); xs.sort((a, b) => a - b); for (let i = 0; i + 1 < xs.length; i += 2) g.r(Math.round(xs[i]), y, Math.round(xs[i + 1]) - Math.round(xs[i]), 1, c); } };
const frame = (g, w, h, base, hi, lo) => { g.r(0, 0, w, h, base); g.r(0, 0, w, 1, hi); g.r(0, 0, 1, h, hi); g.r(w - 1, 0, 1, h, lo); g.r(0, h - 1, w, 1, lo); };

const tiles = P('a_tiles', (g, w, h) => {
  const nx = 16; const nz = 7; const [, , , a, b, hi] = R.floor;
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const x0 = Math.round((i * w) / nx); const x1 = Math.round(((i + 1) * w) / nx); const y0 = Math.round((j * h) / nz); const y1 = Math.round(((j + 1) * h) / nz);
    g.r(x0, y0, x1 - x0, y1 - y0, b); g.r(x0, y1 - 1, x1 - x0, 1, a); g.r(x1 - 1, y0, 1, y1 - y0, a); g.r(x0 + 2, y0 + 1, 9, 1, hi); g.r(x0 + 1, y0 + 2, 1, 5, hi);
    const k = (i * 7 + j * 11) % 13;                                    // 몇 장에만 닳은 자국. 점을 흩뿌리지 않고 두세 칸씩 묶는다
    if (k === 0) { g.r(x0 + 22, y0 + 18, 10, 1, a); g.r(x0 + 28, y0 + 19, 9, 1, a); } if (k === 5) { g.r(x1 - 14, y1 - 9, 6, 1, a); g.r(x1 - 10, y1 - 8, 5, 1, a); } if (k === 9) g.r(x0 + 40, y0 + 9, 7, 1, hi);
  }
});
const ledge = P('a_ledge', (g, w, h) => { const f = R.floor; g.r(0, 0, w, h, R.ink[1]); g.r(0, 0, w, 3, f[2]); g.r(0, 3, w, 6, R.ink[0]); g.r(0, 9, w, 1, f[0]); g.r(0, h - 4, w, 4, R.ink[0]); });
/** 아래쪽은 짙은 판, 위쪽은 밝은 벽. 바닥에서 잰 높이로 그려서 조각난 벽끼리 이어진다 */
const wall = (y0, H, X0, W) => P(`a_wall_${y0}_${H}_${X0}_${W}`, (g, w, h) => {
  const Y = (u) => Math.round(((y0 + H - u) / H) * h); const X = (u) => Math.round(((u - X0) / W) * w); const [, d, c, b, a] = R.wall;
  const row = (u0, u1, col) => g.r(0, Y(u1), w, Y(u0) - Y(u1), col); row(-1, 60, a); row(52, 60, b); row(51.2, 52, R.wall[5]);
  row(0, 14, c); row(14, 14.7, d); row(14.7, 17, b); row(17, 17.7, R.wall[5]);
  for (let u = Math.ceil(X0 / 16) * 16; u < X0 + W; u += 16) { g.r(X(u), Y(13.4), 1, Math.max(0, Y(3) - Y(13.4)), d); g.r(X(u) + 1, Y(13.4), 1, Math.max(0, Y(3) - Y(13.4)), b); }
  // 침대와 휠체어가 부딪쳐 긁힌 자국, 칠이 벗겨진 자리
  const scratch = (u, v, n, dy) => { for (let i = 0; i < n; i++) g.r(X(u) + i * 3, Y(v) + Math.round(i * dy), 3, 1, i % 4 === 2 ? b : R.wall[5]); };
  scratch(113, 11, 5, 0.4); scratch(116, 9.4, 7, 0.4); scratch(275, 21.5, 6, -0.4); scratch(12, 9, 5, 0.3);
  for (const [u, v, n] of [[8, 24, 5], [276, 33, 6]]) { g.r(X(u), Y(v), n, 2, b); g.r(X(u) + 1, Y(v) + 2, n - 3, 1, b); }
});
const rain = (n) => P(`a_rain_${n}`, (g, w, h) => {
  const [, sky, pale] = R.beam; g.r(0, 0, w, h, pale); g.r(0, 0, w, h * 0.3, sky); for (let x = 0; x < w; x += 46) g.r(x + ((x * 3) % 17), h * 0.3, 26, 3, sky);   // 구름 밑동은 덩어리로
  const far = [[0, 30, 0.5], [34, 24, 0.36], [62, 40, 0.58], [108, 22, 0.42], [134, 34, 0.54], [172, 26, 0.34], [202, 38, 0.52], [244, 30, 0.44]];
  for (const [x, ww, q] of far) { g.r(x, h * (1 - q), ww, h * q, R.floor[4]); g.r(x, h * (1 - q), ww, 1, R.floor[5]); for (let y = h * (1 - q) + 5; y < h - 6; y += 7) for (let u = x + 4; u < x + ww - 5; u += 7) g.r(u, y, 3, 3, R.floor[3]); }
  for (const [x, ww, q] of [[12, 34, 0.24], [80, 46, 0.3], [150, 30, 0.22], [226, 44, 0.28]]) { g.r(x, h * (1 - q), ww, h * q, R.floor[3]); g.r(x, h * (1 - q), ww, 1, R.floor[4]); }
  const rnd = (i) => { const v = Math.sin(i * 78.233) * 43758.5453; return v - Math.floor(v); };
  for (let i = 0; i < 44; i++) { const x = rnd(i) * (w - 4); const y = (rnd(i + 90) * h + n * (h / 4)) % h; const l = 5 + ((i * 3) % 5); g.r(x + 1, y, 1, l, R.white[5]); g.r(x, y + l, 1, l - 2, R.white[4]); }
});
const curtain = (side) => P(`a_curtain_${side}`, (g, w, h) => {
  const [, d, c, b, a] = R.wall; g.r(0, 0, w, h, b); const waist = Math.round(h * 0.62);
  for (let y = 0; y < h; y++) { const pinch = Math.max(0, 1 - Math.abs(y - waist) / (h * 0.3)); for (let i = 0; i < 5; i++) { const x = (i + 0.5) * (w / 5); const u = w / 2 + (x - w / 2) * (1 - pinch * 0.35); g.r(u - 2, y, 2, 1, c); g.r(u, y, 1, 1, d); g.r(u + 1, y, 2, 1, a); } }
  g.r(0, 0, w, 2, d); g.r(0, waist, w, 4, R.wood[3]); g.r(0, waist, w, 1, R.wood[4]); g.r(0, h - 1, w, 1, d);
});
/** 침대 윗면. mine: 이불을 걷고 일어난 내 자리 / 아니면 할머니의 누비이불 */
const bedTop = (mine) => P(`a_bed_${mine}`, (g, w, h) => {
  const [, s1, s2, s3, s4, s5] = R.white; g.r(0, 0, w, h, s4); g.r(0, 0, 2, h, s3); g.r(w - 2, 0, 2, h, s2);
  if (mine) {
    for (const [x, y, l] of [[60, 34, 22], [52, 39, 16], [84, 44, 26], [70, 51, 14], [100, 37, 12]]) { g.r(x, y, l, 1, s3); g.r(x + 3, y + 1, l - 5, 1, s5); }   // 누워 있던 자리의 주름
    const [d, c, b, a] = R.teal; const Y = (q) => Math.round(q * h);
    const e = [[2, 0.36], [34, 0.33], [74, 0.47], [112, 0.55], [w - 2, 0.66]]; const lo = [[2, 0.47], [30, 0.43], [70, 0.57], [110, 0.65], [w - 2, 0.75]];
    fill(g, [...e.map(([x, q]) => [x, Y(q)]), [w - 2, h], [2, h]], b);
    fill(g, [...e.map(([x, q]) => [x, Y(q)]), ...[...lo].reverse().map(([x, q]) => [x, Y(q)])], a);   // 뒤집혀 접힌 안감
    for (let i = 0; i < 4; i++) { line(g, lo[i][0], Y(lo[i][1]), lo[i + 1][0], Y(lo[i + 1][1]), d); line(g, e[i][0], Y(e[i][1]) - 1, e[i + 1][0], Y(e[i + 1][1]) - 1, s2); line(g, e[i][0], Y(e[i][1]), e[i + 1][0], Y(e[i + 1][1]), s5); }
    for (const [x, y, u, v] of [[14, 0.54, 26, 0.86], [46, 0.6, 52, 0.95], [78, 0.68, 92, 0.96], [116, 0.76, 124, 0.98]]) { fill(g, [[x, Y(y)], [x + 6, Y(y) + 2], [u + 4, Y(v)], [u - 3, Y(v)]], c); line(g, x + 7, Y(y) + 2, u + 5, Y(v), a); line(g, x, Y(y), u - 3, Y(v), d); }
  } else {
    const [, c, b, a] = R.rose; const y0 = Math.round(h * 0.3); g.r(1, y0, w - 2, h - y0, b);
    const s = 15; for (let y = y0 + 11, j = 0; y < h; y += s, j++) for (let x = 0, i = 0; x < w; x += s, i++) { const k = (i + j) % 3; const ww = Math.min(s, w - 1 - x); const hh = Math.min(s, h - y); if (k === 0) g.r(x, y, ww, hh, R.wood[4]); if (k === 1) g.r(x, y, ww, hh, a); if (k === 0 && ww > 9 && hh > 9) { g.r(x + 6, y + 4, 3, 7, c); g.r(x + 4, y + 6, 7, 3, c); g.r(x + 6, y + 6, 3, 3, R.gold[1]); } g.r(x, y, ww, 1, c); g.r(x, y, 1, hh, c); }
    g.r(0, y0, w, 11, s4); g.r(0, y0, w, 1, s5); g.r(0, y0 + 10, w, 1, c); g.r(18, y0 + 4, 24, 1, s3); g.r(88, y0 + 6, 30, 1, s3);
  }
  g.r(0, h - 1, w, 1, s1);
});
const pillow = (mine) => P(`a_pillow_${mine}`, (g, w, h) => { const [, , s2, s3, s4, s5] = R.white; g.r(0, 0, w, h, s4); g.r(2, 1, w - 4, 2, s5); g.r(0, h - 2, w, 2, s2); if (mine) { g.r(w * 0.34, h * 0.36, w * 0.34, h * 0.36, s3); g.r(w * 0.3, h * 0.44, w * 0.42, h * 0.2, s3); g.r(w * 0.2, h * 0.3, 8, 1, s2); g.r(w * 0.74, h * 0.62, 9, 1, s2); } else for (let x = 8; x < w - 6; x += 14) { g.r(x, h * 0.4, 5, 3, R.rose[3]); g.r(x + 1, h * 0.4 + 1, 2, 1, R.rose[1]); } });
const footboard = (name) => P(`a_foot_${name}`, (g, w, h) => {
  const [s0, s1, s2, s3, s4, s5] = R.white; frame(g, w, h, s3, s5, s1); g.r(0, 1, w, 2, s4); g.r(6, 8, w - 12, h - 16, s2); g.r(7, 9, w - 14, h - 18, s3); g.r(7, h - 9, w - 14, 1, s4); g.r(0, h - 3, w, 2, s1);
  if (!name) return; const t = glyphs(name, 'mid'); const cw = t.w + 12; const x = (w - cw) >> 1; g.r(x - 1, 9, cw + 2, h - 17, s0); g.r(x, 10, cw, h - 19, s5); g.r(x + (cw >> 1) - 6, 7, 12, 4, s1); write(g, name, x + 6, 10 + ((h - 19 - t.h) >> 1), R.ink[1], 'mid');
});
const headPanel = (on) => P(`a_head_${on}`, (g, w, h) => {
  const [s0, s1, s2, s3, s4, s5] = R.white; frame(g, w, h, s3, s5, s1); g.r(8, 4, 78, 9, s1); g.r(9, 5, 76, 7, on ? R.gold[2] : s2); if (on) g.r(9, 5, 76, 2, s5);
  [R.red[1], R.beam[1], R.gold[1]].forEach((c, i) => { g.r(12 + i * 14, h - 10, 8, 6, s0); g.r(13 + i * 14, h - 9, 6, 4, c); }); for (const x of [w - 44, w - 26]) { g.r(x, h - 13, 13, 9, s1); g.r(x + 1, h - 12, 11, 7, s4); g.r(x + 3, h - 10, 2, 3, s0); g.r(x + 8, h - 10, 2, 3, s0); }
});
const locker = P('a_locker', (g, w, h) => {
  const [n0, n1] = R.navy; const [f0, f1, f2, f3, f4] = R.floor; g.r(0, 0, w, h, n0); const m = w >> 1;
  for (const [x, ww] of [[2, m - 3], [m + 1, w - m - 3]]) { g.r(x, 2, ww, h - 7, f2); g.r(x, 2, ww, 1, f4); g.r(x, 2, 1, h - 7, f3); g.r(x + ww - 1, 2, 1, h - 7, f0); for (const y of [10, 14, 18, h - 30, h - 26, h - 22]) { g.r(x + 7, y, ww - 14, 2, f0); g.r(x + 7, y + 2, ww - 14, 1, f3); } g.r(x + 7, 27, ww - 14, 9, R.white[4]); g.r(x + 9, 30, ww - 20, 1, f1); g.r(x + 9, 33, ww - 24, 1, f1); }
  for (const x of [m - 8, m + 5]) { g.r(x, h * 0.5, 3, 13, R.white[4]); g.r(x + 3, h * 0.5 + 1, 1, 13, f0); } g.r(0, h - 5, w, 5, n0); g.r(0, h - 5, w, 1, n1);
});
const mirror = P('a_mirror', (g, w, h) => { const [s0, , s2, s3, s4, s5] = R.white; frame(g, w, h, s3, s5, s0); g.r(3, 3, w - 6, h - 6, s0); g.r(4, 4, w - 8, h - 8, R.beam[1]); fill(g, [[4, h * 0.62], [w - 4, h * 0.34], [w - 4, h - 4], [4, h - 4]], R.floor[3]); fill(g, [[12, h - 4], [w - 22, 4], [w - 12, 4], [22, h - 4]], R.beam[2]); fill(g, [[27, h - 4], [w - 7, 4], [w - 4, 4], [w - 4, 9], [31, h - 4]], s4); g.r(4, 4, w - 8, 1, s2); });
const basin = P('a_basin', (g, w, h) => { const [, s1, s2, s3, s4, s5] = R.white; g.r(0, 0, w, h, s4); g.r(0, h - 1, w, 1, s5); g.r(8, 3, w - 16, h - 6, s1); g.r(6, 5, w - 12, h - 9, s1); g.r(8, 5, w - 16, h - 8, s2); g.r(14, h - 6, w - 28, 2, s3); g.r((w >> 1) - 2, h >> 1, 5, 2, R.ink[1]); });
const door = P('a_door', (g, w, h) => {
  const [, d, c, b, a] = R.wood; const s = R.white; frame(g, w, h, b, a, c); g.r(1, h - 34, w - 2, 33, s[2]); g.r(1, h - 34, w - 2, 1, s[4]); g.r(1, h - 4, w - 2, 3, s[1]);
  g.r(18, 16, 22, 60, d); g.r(20, 18, 18, 56, R.beam[2]); fill(g, [[20, 60], [38, 34], [38, 46], [20, 73]], s[5]); g.r(20, 18, 18, 2, R.beam[1]);
  g.r(w - 17, 44, 6, 42, s[1]); g.r(w - 17, 44, 4, 41, s[4]); g.r(w - 17, 44, 2, 40, s[5]); for (const [x, y, l] of [[46, 96, 8], [44, 99, 5], [10, 92, 6]]) g.r(x, y, l, 1, c);
});
const exit = P('a_exit', (g, w, h) => { g.r(0, 0, w, h, R.leaf[0]); g.r(1, 1, w - 2, h - 2, R.leaf[1]); const t = glyphs('EXIT', 'big'); write(g, 'EXIT', (w - t.w) >> 1, (h - t.h) >> 1, R.beam[0], 'big'); });
const drawer = (n) => P(`a_drawer_${n}`, (g, w, h) => { const [s0, s1, s2, s3, s4, s5] = R.white; g.r(0, 0, w, h, s3); for (let i = 0; i < n; i++) { const y = Math.round((i * h) / n); const y1 = Math.round(((i + 1) * h) / n); g.r(1, y, w - 2, 1, s5); g.r(1, y1 - 1, w - 2, 1, s1); g.r(w - 2, y, 1, y1 - y, s2); g.r(w * 0.32, y + 6, w * 0.36, 4, s0); g.r(w * 0.32, y + 6, w * 0.36, 2, s4); } });
const ecg = (n) => P(`a_ecg_${n}`, (g, w, h) => {
  const hi = R.beam[0]; g.r(0, 0, w, h, R.ink[1]); g.r(2, 2, w - 4, h - 4, R.ink[0]); for (let x = 9; x < w - 3; x += 8) g.r(x, 3, 1, h - 6, R.ink[1]); for (let y = 9; y < h - 3; y += 7) g.r(3, y, w - 6, 1, R.ink[1]);
  g.r(w - 13, 4, 8, 3, hi); g.r(4, h - 6, 9, 2, R.gold[1]); if (n < 0) return; const B = [0, 0, 0, 0, -1, -2, -1, 0, 0, 2, -9, -4, 5, 1, 0, 0, 0, -1, -3, -1, 0, 0, 0, 0]; const W = w - 8; const my = (h >> 1) + 2; const head = Math.round(((n + 0.5) / 4) * W); let last = my;
  for (let x = 0; x < W; x++) { const d = (head - x + W) % W; const y = my + B[x % B.length]; if (d < W * 0.82) g.r(4 + x, Math.min(y, last), 1, Math.abs(y - last) + 1, d < 3 ? R.white[5] : d < W * 0.5 ? hi : R.leaf[1]); last = y; }
});
const bag = P('a_iv', (g, w, h) => { const s = R.white; frame(g, w, h, s[4], s[5], s[1]); g.r(2, h * 0.42, w - 4, h * 0.52, R.beam[1]); g.r(2, h * 0.42, w - 4, 1, R.beam[2]); g.r(4, 5, w - 8, 4, R.navy[1]); });
const table = P('a_table', (g, w, h) => { const [, , c, b, a] = R.wood; g.r(0, 0, w, h, b); for (const [x, y, l] of [[8, 5, 40], [70, 8, 52], [22, 14, 30], [104, 19, 44], [52, 24, 36]]) g.r(x, y, l, 1, c); g.r(12, 20, 26, 1, a); g.r(0, 0, w, 1, c); g.r(0, h - 1, w, 1, a); });
const paper = P('a_paper', (g, w, h) => { const s = R.white; g.r(0, 0, w, h, s[4]); g.r(2, 2, w - 4, 3, s[1]); for (let y = 7; y < h - 1; y += 3) { g.r(2, y, w * 0.4, 1, s[2]); g.r(w * 0.55, y, w * 0.36, 1, s[2]); } g.r(0, h - 1, w, 1, s[2]); });
const seat = P('a_seat', (g, w, h) => { const [d, c, b, a] = R.teal; g.r(0, 0, w, h, b); for (const q of [1 / 3, 2 / 3]) { g.r(w * q - 1, 0, 1, h, d); g.r(w * q, 0, 2, h, a); } g.r(0, 0, w, 1, c); g.r(0, h - 1, w, 1, a); g.r(w * 0.43, h * 0.55, 13, 1, c); g.r(w * 0.45, h * 0.55 + 2, 7, 1, c); });
const knit = (key, c, d, e) => P(`a_knit_${key}`, (g, w, h) => { g.r(0, 0, w, h, c); for (let y = 2; y < h; y += 6) g.r(0, y, w, 2, d); for (let x = 3; x < w - 2; x += 8) g.r(x, 5, 3, 1, e); });
const puddle = P('a_wet', (g, w, h) => { g.r(0, 0, w, h, R.floor[4]); for (let y = 0; y < h; y++) { const q = Math.sqrt(Math.max(0, 1 - ((y + 0.5) / h * 2 - 1) ** 2)); g.r(w / 2 - (q * w) / 2, y, q * w, 1, R.floor[3]); } g.r(w * 0.3, h * 0.3, w * 0.3, 1, R.floor[5]); g.r(w * 0.5, h * 0.6, w * 0.24, 1, R.floor[5]); });

// ------------------------------------------------------------------ 가구
function bed(k, x0, mine) {
  const X = x0 + 1; const s = R.white; const metal = { f: `${s[3]}/plain`, t: `${s[4]}/plain`, all: `${s[2]}/plain` };
  k.box(X, 0, 60, 42, 21, 1.6, metal); k.box(X + 3, 13, 61.6, 36, 5, 0.3, `${s[2]}/plain`);
  for (const x of [X + 1, X + 39]) for (const z of [62, 101.4]) k.box(x, 0, z, 2, 6, 2, C.dsteel);
  k.box(X + 0.6, 5.6, 61.6, 40.8, 1.6, 42, C.dsteel); k.box(X + 1.2, 7.2, 61.6, 39.6, MATT - 7.2, 41.8, { t: bedTop(mine), all: C.side });
  k.at(X + 21, MATT, 68, { ry: mine ? 0.1 : 0 }, () => k.box(-13, 0, -4.8, 26, 2.4, 9.6, { t: pillow(mine), f: `${s[3]}/plain`, all: C.side }));
  k.box(X, 0, 103.4, 42, 15.6, 1.6, { f: footboard(mine ? '한여름' : ''), t: `${s[5]}/plain`, all: `${s[2]}/plain` });
}
const cabinet = (k, x, fn) => { k.box(x, 0, 82, 17.4, CAB, 16, { f: drawer(2), t: C.cabTop, all: C.cab }); k.at(0, CAB, 0, fn); };
const legs = (k, n, r) => { for (let i = 0; i < n; i++) k.at(0, 0, 0, { ry: (i * 6.283) / n + 0.4 }, () => { k.box(0, 0.8, -0.5, r, 0.9, 1, C.dsteel); k.box(r - 0.8, 0, -0.7, 1.4, 1.4, 1.4, C.ink); }); };
/** 큼직한 잎 몇 장. 자잘한 잎을 흩뿌리지 않아서 윤곽으로 읽힌다 */
const fern = (k, x, y, z, list) => { for (const [dx, dy, r, i] of list) k.ball(x + dx, y + dy, z, r, r * 0.8, 1, R.leaf[i], { seg: 8, rows: 6 }); };

function walls(k) {
  const s = R.white;
  shell(k, { slab: ledge, floor: tiles, wall, base: R.wall[4], skirt: R.wall[1], holes: [[122, 194]], sill: [16, 48], under: R.floor[0], edge: `${R.floor[1]}/plain` });
  for (let i = 0; i < 4; i++) blink(k, 'rain', () => k.box(122, 16, 54.6, 72, 32, 0.05, { f: rain(i), all: null }, { glow: { f: 0.94 } }));
  k.part('spot:w_window', () => {
    k.box(119.6, 14.2, 55, 76.8, 1.8, 5.6, { t: `${s[5]}/plain`, all: `${s[3]}/plain` });
    for (const [x, w] of [[121, 2], [156.8, 2.4], [193, 2]]) k.box(x, 16, 56, w, 31, 1.4, `${s[4]}/plain`); k.box(121, 46.6, 56, 74, 1.8, 1.4, `${s[4]}/plain`); k.box(123, 31, 56.2, 70, 1, 0.8, `${s[3]}/plain`);
    at(k, 183, 58.2, 0, () => { k.cyl(0, 0, 0, 2.2, 3, 4, 10, `${R.wood[2]}/plain`, { top: `${R.wood[0]}/flat` }); fern(k, 0, 5, 0, [[-2.6, 0.6, 2, 0], [2.6, 0.4, 2, 0], [0, 1.6, 2.5, 1], [-1.4, 3.4, 1.8, 1], [1.7, 3, 1.7, 2]]); }, 16);
  });
  k.part('room', () => {
    k.box(112, 50, 57.4, 92, 1, 1.4, C.steel); for (const x of [113.4, 192.6]) k.box(x, 11, 58, 10, 39, 1.2, { f: curtain(x), all: `${R.wall[3]}/plain` });
    k.box(26, 30, 57, 48, 9, 1.4, { f: headPanel(true), all: C.side }, { glow: { f: 0.02 } }); k.box(28.4, 35.3, 58.4, 20, 2.3, 0.25, `${R.gold[2]}/flat`, { glow: 0.96 });
    k.box(222, 30, 57, 48, 9, 1.4, { f: headPanel(false), all: C.side });
    // 침대 사이를 가리는 커튼: 벽 쪽으로 걷어 두었다
    for (const [x0, x1, x] of [[22, 77, 22.4], [218, 274, 270.6]]) { k.box(x0, 50, 57.6, x1 - x0, 0.8, 1, C.steel); k.box(x, 6, 58, 5.2, 44, 1.4, { f: curtain(x), all: `${R.wall[3]}/plain` }); }
    doorway(k, 286, 24, 42, door, { frame: `${s[2]}/plain` }); k.box(290, 44.4, 57, 16, 7.4, 1, { f: exit, all: `${R.leaf[0]}/flat` }, { glow: { f: 0.9 }, snap: true });
    k.box(111, 20, 57, 2.4, 5.4, 1.8, C.shell); k.box(111.4, 19, 57.6, 1.4, 1, 1, `${R.teal[3]}/flat`);
    k.cyl(115, 0, 60.4, 2.4, 3, 6.6, 9, C.side, { top: C.ink });
    // 문 옆에 기대어 둔 젖은 우산
    at(k, 315.4, 58.6, 0, () => { k.at(0, 0, 0, { rz: 0.09 }, () => { k.cyl(0, 0.8, 0, 0.5, 1.9, 13, 7, `${R.navy[1]}/plain`, { top: `${R.navy[0]}/flat` }); k.box(-0.35, 13.8, -0.35, 0.7, 5, 0.7, `${R.wood[2]}/flat`); k.box(-0.35, 18.8, -0.35, 2.6, 0.8, 0.7, `${R.wood[2]}/flat`); }); });
  });
  k.part('decal:wet', () => k.floor(309.5, 59.4, 319.5, 64, 0.06, k.atlas.face(puddle, 10, 4.6, 't')));
}

function left(k) {
  const s = R.white;
  k.part('room', () => {
    bed(k, 28, true);
    at(k, 18.5, 77, 0, () => {
      legs(k, 5, 5.6); k.box(-0.5, 0, -0.5, 1, 46, 1, C.steel); k.box(-3.6, 45.4, -0.4, 7.2, 0.9, 0.8, C.steel); for (const x of [-3.6, 2.8]) k.box(x, 43.8, -0.4, 0.8, 1.8, 0.8, C.steel);
      k.box(-5, 34.4, -0.7, 4.8, 9.2, 1.4, { f: bag, all: C.shell }); k.box(1, 21, -1.6, 5.8, 7.6, 3.2, C.shell); k.box(2, 24.6, 1.6, 3.8, 2.6, 0.1, `${R.beam[0]}/flat`, { glow: 0.7 }); k.box(2, 22.2, 1.6, 1, 1, 0.1, `${R.red[1]}/flat`);
    });
    k.rod([15.8, 34.4, 77], [16.6, 25, 77.6], 0.2, `${s[5]}/flat`); k.rod([16.6, 25, 77.6], [31, 12.4, 81], 0.2, `${s[5]}/flat`);
    cabinet(k, 74.6, () => k.cyl(79, 0, 90.6, 1.4, 1.2, 3.2, 8, C.shell, { top: `${R.beam[1]}/flat` }));       // 내 자리: 물컵 하나뿐
    for (const [x, z, r] of [[76.6, 107.6, 0.2], [80.4, 108.4, -0.1]]) at(k, x, z, r, () => { k.box(-1.2, 0, -2.6, 2.4, 0.6, 5.2, C.shell); k.box(-1.2, 0.6, -2.6, 2.4, 0.9, 2.4, `${R.teal[2]}/plain`); });
  });
  k.part('spot:w_monitor', () => at(k, 83, 69, 0, () => {
    legs(k, 4, 5.4); k.box(-0.6, 0, -0.6, 1.2, 19, 1.2, C.steel); k.box(-4, 13, -2.6, 8, 0.8, 5.2, C.steel);
    k.box(-7.2, 18.6, -2.8, 14.4, 11.8, 5, { f: `${s[1]}/plain`, t: `${s[4]}/plain`, all: `${s[2]}/plain` }); k.box(-6.4, 20, 2.2, 12.8, 9.6, 0.1, { f: ecg(-1), all: null }, { glow: { f: 0.9 } });
    k.rod([-7.2, 21, 1], [-11, 13, 5], 0.2, `${s[5]}/flat`);
  }));
  for (let i = 0; i < 4; i++) blink(k, 'pulse', () => at(k, 83, 69, 0, () => k.box(-6.4, 20, 2.34, 12.8, 9.6, 0.05, { f: ecg(i), all: null }, { glow: { f: 1 } })));
  k.part('spot:w_charger', () => {
    k.at(0, CAB, 0, () => { k.box(85.8, 0, 84.4, 3.8, 1.8, 3, { t: `${s[5]}/plain`, all: `${s[4]}/plain` }); const L = [[87.8, 0.3, 87.4], [89.6, 0.3, 90.4], [86.2, 0.3, 93.6], [88.4, 0.3, 98]]; for (let i = 0; i < L.length - 1; i++) k.rod(L[i], L[i + 1], 0.36, `${R.gold[2]}/flat`); });
    k.box(88, 5.4, 98.02, 0.72, 7.6, 0.2, `${R.gold[2]}/flat`); k.box(87.5, 3, 98.02, 1.8, 2.6, 0.4, `${s[0]}/flat`);
  });
  k.part('spot:w_hand', () => {
    k.box(93, 24, 57, 16, 22, 0.8, { f: mirror, all: C.dsteel }); k.box(91.6, 12, 57, 18.8, 4.6, 7, { t: basin, f: C.shell, all: C.side }); k.box(99.4, 0, 57.4, 3.2, 12, 3, C.side);
    k.box(100.3, 16.6, 57.6, 1.4, 3, 1, C.steel); k.box(100.3, 19, 57.6, 1.4, 0.9, 3.4, C.steel);
  });
}

function right(k) {
  const s = R.white; const w = R.wood;
  k.part('spot:w_locker', () => { k.box(202, 0, 57, 19, 44, 6, { f: locker, t: `${R.floor[4]}/plain`, all: `${R.floor[1]}/plain` }); k.box(201.6, 44, 57, 19.8, 0.9, 6.4, `${R.floor[4]}/plain`); });
  k.part('room', () => {
    bed(k, 224, false);
    k.at(230, MATT + 0.4, 97, { ry: -0.18 }, () => k.box(0, 0, -4, 13, 1.6, 8, { t: knit('shawl', R.teal[2], R.teal[3], R.gold[1]), all: `${R.teal[1]}/plain` }));   // 뜨개 숄
    // 할머니 서랍장: 과일 바구니, 포갠 반찬통, 물통. 살림이 넘친다
    cabinet(k, 270.6, () => {
      at(k, 276.4, 91.6, 0, () => {
        k.cyl(0, 0, 0, 3.8, 4.8, 3, 10, `${w[2]}/plain`, { top: `${w[1]}/flat` }); k.cyl(0, 2.6, 0, 5, 5, 0.8, 10, `${w[3]}/plain`, { top: null });
        for (const [x, z, y, c, r] of [[-2, -0.6, 2.6, R.gold[1], 2], [2, -1, 2.6, R.red[2], 2], [0, 1.4, 2.8, R.gold[1], 1.9], [0.2, -0.2, 5, R.gold[1], 1.7]]) k.ball(x, y + 0.8, z, r, r * 0.9, r, c, { seg: 9, rows: 7 });
      });
      for (const [y, c] of [[0, R.teal[3]], [2.6, R.rose[3]]]) { k.box(281.8, y, 84.6, 5.4, 2, 5, `${s[5]}/plain`); k.box(281.5, y + 2, 84.3, 6, 0.7, 5.6, `${c}/plain`); }
      k.cyl(284.6, 0, 94, 1.5, 1.5, 5.4, 8, `${R.beam[1]}/plain`, { top: null }); k.cyl(284.6, 5.4, 94, 1, 1, 1.2, 8, `${R.navy[1]}/plain`);
    });
    // 침대 난간에 널어 둔 수건, 침대 밑의 보따리와 털신
    k.box(258.4, 7.2, 105.02, 7, 10, 0.5, { f: knit('towel', w[4], R.rose[3], R.rose[2]), all: `${w[3]}/plain` });
    for (const [x, z, r] of [[272, 104.4, -0.2], [276, 105.2, 0.1]]) at(k, x, z, r, () => { k.box(-1.3, 0, -2.6, 2.6, 1.8, 5.2, `${R.rose[1]}/plain`); k.box(-1.3, 1.8, -0.4, 2.6, 0.6, 3, `${w[4]}/plain`); });
    at(k, 279, 70, 0, () => { k.cyl(0, 0, 0, 3.2, 3.2, 0.8, 9, C.dsteel); k.cyl(0, 0.8, 0, 0.9, 0.9, 6.4, 6, C.steel, { top: null }); k.cyl(0, 7.2, 0, 4.4, 4.4, 1.6, 12, `${R.teal[1]}/plain`, { top: `${R.teal[2]}/plain` }); });
    // 낮은 탁자: 신문과 종이컵
    k.box(136, TABLE - 1.6, 112, 44, 1.6, 14, { t: table, all: `${w[2]}/plain` }); k.box(138.4, TABLE - 3.4, 113.4, 39.2, 1.8, 11.4, `${w[1]}/plain`); for (const x of [137.4, 177]) for (const z of [113, 123.4]) k.box(x, 0, z, 1.6, TABLE - 1.6, 1.6, `${w[1]}/plain`);
    k.at(0, TABLE, 0, () => { at(k, 144.6, 119, 0, () => k.box(-4, 0, -4, 8, 0.4, 8, { t: paper, all: `${s[2]}/flat` })); k.cyl(174, 0, 117.6, 1.2, 1.5, 3, 8, C.shell, { top: `${w[1]}/flat` }); });
    wheelchair(k);
    // 보호자 간이침대: 베개와 개어 둔 담요
    k.box(238, 1.4, 146, 62, 4.4, 16, { t: seat, f: `${R.teal[1]}/plain`, all: `${R.teal[0]}/plain` }); for (const x of [240, 296]) for (const z of [148, 159]) k.box(x, 0, z, 2, 1.4, 2, C.ink);
    k.box(241, 5.8, 149, 12, 2.6, 9.6, { t: `${s[4]}/plain`, f: `${s[3]}/plain`, all: C.side }); at(k, 288.6, 154, 0, () => { for (let i = 0; i < 3; i++) k.box(-7 + i * 0.3, i * 1.5, -4.8, 14 - i * 0.6, 1.4, 9.6, { t: knit(`b${i}`, R.rose[2], R.rose[3], w[4]), all: `${R.rose[i === 1 ? 3 : 2]}/plain` }); }, 5.8);
  });
  k.part('spot:w_food', () => k.at(0, TABLE, 0, () => {
    k.box(151, 0, 114.4, 16, 0.4, 10, { t: knit('cloth', w[4], R.rose[3], R.rose[2]), all: `${R.rose[2]}/flat` });
    k.cyl(156, 0.4, 119, 2.6, 2.6, 8, 12, `${R.red[1]}/plain`, { top: null }); k.cyl(156, 3.4, 119, 2.68, 2.68, 1.6, 12, `${w[4]}/flat`, { top: null }); k.cyl(156, 8.4, 119, 2.8, 2.3, 2, 12, `${s[3]}/plain`, { top: `${s[4]}/flat` });
    k.cyl(162.6, 0.4, 119, 3, 2.4, 2.2, 10, `${s[4]}/plain`, { top: `${w[4]}/flat` }); k.rod([163.8, 0.7, 122.6], [167, 0.7, 121], 0.3, `${s[3]}/flat`);
  }));
}
function wheelchair(k) {
  const n = R.navy; at(k, 31, 151, 0.45, () => {
    for (const q of [-1, 1]) { k.at(q * 6.4, 6, -1, { rz: Math.PI / 2 }, () => { k.cyl(0, -0.6, 0, 6.2, 6.2, 1.2, 16, C.ink, { top: `${R.white[2]}/flat` }); k.cyl(0, 0.62, 0, 4.9, 4.9, 0.1, 14, `${n[0]}/flat`); k.cyl(0, 0.74, 0, 1.4, 1.4, 0.2, 8, `${R.white[3]}/flat`); }); k.box(q * 5 - 0.6, 0, 5.4, 1.2, 2.8, 2.8, C.ink); k.box(q * 5.6 - 0.7, 10.6, -3.6, 1.4, 1, 7.8, `${R.white[1]}/plain`); k.box(q * 5.2 - 0.6, 17.4, -7, 1.2, 1.1, 3, C.ink); k.box(q * 3 - 1.8, 1.8, 6.4, 3.6, 0.7, 2.8, C.steel); }
    k.box(-5.2, 6.6, -4, 10.4, 1.4, 9.4, { t: `${n[1]}/plain`, all: `${n[0]}/plain` }); k.box(-5.2, 8, -5.2, 10.4, 10.2, 1.4, { t: `${R.floor[2]}/plain`, f: `${n[1]}/plain`, all: `${n[0]}/plain` });
  });
}

export function buildWardA(k) { walls(k); left(k); right(k); }

export const LOOK_A = {
  name: '302호', yaw: 0, pitch: 38, ppu: 1.9, target: [160, 0, 87], walls: ['wallL', 'wallR'],
  toon: { edge: 2.2, tint: 0.62, steps: [[0.17, [0.14, 0.18, 0.31]], [0.44, [0.38, 0.47, 0.54]], [0.72, [0.32, 0.42, 0.53]], [1.2, [0.66, 0.7, 0.74]], [9, [1.04, 1.0, 0.94]]] },
  hemi: ['#bcc6cb', '#4a4e5c', 3.2], front: ['#ffffff', 0], fill: [0.5, 0.56, 0.6],
  // 세기가 거리에 따라 줄지 않는 등(decay 0)만 쓴다 → 빛의 가장자리가 도트답게 딱 끊긴다
  lights: [
    { kind: 'sun', name: 'day', color: '#b4d8f0', power: 5.4, from: [-0.25, 0.6, -0.76], shadow: { size: 4096, soft: 0, by: ['room', 'cast', 'ceiling'] } },      // 창으로 드는 푸른 아침 빛 (주된 빛)
    { kind: 'sun', color: '#b4d8f0', power: 3, from: [-0.1, 0.46, -0.8], shadow: { size: 4096, soft: 0, by: ['window', 'cast', 'ceiling'] } },                      // 그 둘레로 한 단계 약하게 번진 빛
    { kind: 'spot', color: '#ffa51e', power: 2.3, pos: [50, 58, 112], aim: [50, 16, 66], angle: 0.52, blur: 0, decay: 0 },                                          // 내 머리맡 등: 바깥 고리
    { kind: 'spot', color: '#ffbe50', power: 2.6, pos: [50, 58, 112], aim: [50, 15, 68], angle: 0.36, blur: 0, decay: 0 },                                          // 안쪽 고리
    { kind: 'spot', color: '#ffe2ae', power: 1.8, pos: [298, 70, 73], aim: [298, 0, 73], angle: 0.22, blur: 0, decay: 0 },                                         // 문 앞: 복도에서 새는 빛. 나가는 길을 알려 준다
  ],
  palette: Object.values(RAMP).flat(),
  grade: { uExposure: 1, uContrast: 1.04, uSat: 1, uVig: 0, uBloom: 0, uAO: 0.8, uLevels: 32, uChroma: 72, uDither: 0 },
};
export const LIFE_A = { dust: [], rhythm: { rain: flip(4, 8), pulse: flip(4, 4) } };
