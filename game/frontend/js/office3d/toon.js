// 병실·복도가 같이 쓰는 도트 규칙: 색표, 빛의 단계, 두 방에 똑같이 나오는 그림. 규칙은 design/맵_도트_규칙.md
import { P } from './art.js';

/** 색표 48개. 재질마다 어두운 색 → 밝은 색 */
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
export const PALETTE = Object.values(RAMP).flat();
const R = RAMP;
export const C = { steel: `${R.white[3]}/metal`, dsteel: `${R.white[1]}/plain`, shell: `${R.white[4]}/plain`, side: `${R.white[3]}/plain`, cab: `${R.white[3]}/plain`, cabTop: `${R.white[4]}/plain`, ink: `${R.ink[1]}/flat` };

/** LOOK 의 toon 칸. 외곽선은 앞 물건의 어두운 색, 빛은 다섯 단계로 끊는다. 셋째(보통 빛)에서 색표의 색이 거의 그대로 나온다 */
export const TOON = { edge: 2.2, tint: 0.62, steps: [[0.17, [0.26, 0.34, 0.5]], [0.44, [0.48, 0.58, 0.72]], [0.72, [0.76, 0.84, 0.94]], [1.2, [1.02, 1.1, 1.18]], [9, [1.32, 1.28, 1.16]]] };
export const GRADE = { uExposure: 1, uContrast: 1.04, uSat: 1, uVig: 0, uBloom: 0, uAO: 0.8, uLevels: 32, uChroma: 72, uDither: 0 };

// 그림 도구. 점 하나 = 화면 1280×720 의 한 칸
/** 다각형을 계단 모서리로 칠한다 */
export const fill = (g, pts, c) => { const ys = pts.map((p) => p[1]); for (let y = Math.ceil(Math.min(...ys)); y <= Math.max(...ys); y++) { const xs = []; pts.forEach(([ax, ay], i) => { const [bx, by] = pts[(i + 1) % pts.length]; if (ay > y !== by > y) xs.push(ax + ((y - ay) * (bx - ax)) / (by - ay)); }); xs.sort((a, b) => a - b); for (let i = 0; i + 1 < xs.length; i += 2) g.r(Math.round(xs[i]), y, Math.round(xs[i + 1]) - Math.round(xs[i]), 1, c); } };
export const frame = (g, w, h, base, hi, lo) => { g.r(0, 0, w, h, base); g.r(0, 0, w, 1, hi); g.r(0, 0, 1, h, hi); g.r(w - 1, 0, 1, h, lo); g.r(0, h - 1, w, 1, lo); };

/** 비 오는 창밖 (0~3 네 장을 돌린다) */
export const rain = (n) => P(`t_rain_${n}`, (g, w, h) => {
  const [, sky, pale] = R.beam; g.r(0, 0, w, h, pale); g.r(0, 0, w, h * 0.3, sky); for (let x = 0; x < w; x += 46) g.r(x + ((x * 3) % 17), h * 0.3, 26, 3, sky);   // 구름 밑동은 덩어리로
  const far = [[0, 30, 0.5], [34, 24, 0.36], [62, 40, 0.58], [108, 22, 0.42], [134, 34, 0.54], [172, 26, 0.34], [202, 38, 0.52], [244, 30, 0.44]];
  for (const [x, ww, q] of far) { g.r(x, h * (1 - q), ww, h * q, R.floor[4]); g.r(x, h * (1 - q), ww, 1, R.floor[5]); for (let y = h * (1 - q) + 5; y < h - 6; y += 7) for (let u = x + 4; u < x + ww - 5; u += 7) g.r(u, y, 3, 3, R.floor[3]); }
  for (const [x, ww, q] of [[12, 34, 0.24], [80, 46, 0.3], [150, 30, 0.22], [226, 44, 0.28]]) { g.r(x, h * (1 - q), ww, h * q, R.floor[3]); g.r(x, h * (1 - q), ww, 1, R.floor[4]); }
  const rnd = (i) => { const v = Math.sin(i * 78.233) * 43758.5453; return v - Math.floor(v); };
  for (let i = 0; i < 44; i++) { const x = rnd(i) * (w - 4); const y = (rnd(i + 90) * h + n * (h / 4)) % h; const l = 5 + ((i * 3) % 5); g.r(x + 1, y, 1, l, R.white[5]); g.r(x, y + l, 1, l - 2, R.white[4]); }
});
/** 302호 문. 병실 안팎이 같은 문이다 */
export const door = P('t_door', (g, w, h) => {
  const [, d, c, b, a] = R.wood; const s = R.white; frame(g, w, h, b, a, c); g.r(1, h - 34, w - 2, 33, s[2]); g.r(1, h - 34, w - 2, 1, s[4]); g.r(1, h - 4, w - 2, 3, s[1]);
  g.r(18, 16, 22, 60, d); g.r(20, 18, 18, 56, R.beam[2]); fill(g, [[20, 60], [38, 34], [38, 46], [20, 73]], s[5]); g.r(20, 18, 18, 2, R.beam[1]);
  g.r(w - 17, 44, 6, 42, s[1]); g.r(w - 17, 44, 4, 41, s[4]); g.r(w - 17, 44, 2, 40, s[5]); for (const [x, y, l] of [[46, 96, 8], [44, 99, 5], [10, 92, 6]]) g.r(x, y, l, 1, c);
});
/** 바퀴 달린 다리 n 개 */
export const legs = (k, n, r) => { for (let i = 0; i < n; i++) k.at(0, 0, 0, { ry: (i * 6.283) / n + 0.4 }, () => { k.box(0, 0.8, -0.5, r, 0.9, 1, C.dsteel); k.box(r - 0.8, 0, -0.7, 1.4, 1.4, 1.4, C.ink); }); };
/** 큼직한 잎 몇 장. 자잘한 잎을 흩뿌리지 않아서 윤곽으로 읽힌다 */
export const fern = (k, x, y, z, list) => { for (const [dx, dy, r, i] of list) k.ball(x + dx, y + dy, z, r, r * 0.8, 1, R.leaf[i], { seg: 8, rows: 6 }); };
