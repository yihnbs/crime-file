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

/**
 * 어둑한 방의 도트 규칙 (병실·복도). 등을 진짜로 달고, 빛을 쉰여섯 칸으로 잘게 끊어서 불빛 둘레에 고리가 안 생긴다.
 * 색표에 묶지 않는다 (palette: null): 노란 등, 푸른 창, 초록 화면의 빛이 바닥과 벽에 그대로 남아야 하기 때문이다. 물건의 바탕색은 그대로 RAMP 에서 고른다
 */
const STEPS = Array.from({ length: 56 }, (_, i) => 0.05 * 1.06 ** i);   // 밝기 0.05 ~ 1.2 를 잘게
export const DUSK = { edge: 2.2, tint: 0.9, steps: STEPS.map((t, i) => { const v = t * 0.95; const u = i / 55; return [i === 55 ? 99 : t, [v * (0.84 + u * 0.18), v * (0.93 + u * 0.08), v * (1.1 - u * 0.1)]]; }) };
export const DUSK_GRADE = { uExposure: 1, uContrast: 1.1, uSat: 1.02, uVig: 0.22, uBloom: 0.34, uAO: 0.8, uLevels: 40, uChroma: 72, uDither: 0.6 };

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
/** 먹구름 낀 어두운 아침의 창밖 (0~3 네 장을 돌린다). 날이 어두워 앞 건물들이 불을 켜 두었다 */
export const storm = (n) => P(`t_storm_${n}`, (g, w, h) => {
  const f = R.floor; g.r(0, 0, w, h, f[4]); g.r(0, 0, w, h * 0.2, f[3]); for (let x = -8; x < w; x += 58) { g.r(x, h * 0.2, 40, 3, f[3]); g.r(x + 12, h * 0.2 + 3, 20, 2, f[3]); g.r(x + 30, h * 0.36, 34, 2, f[5]); }
  const lit = (x, y) => (x * 7 + y * 13) % 11;
  for (const [x, ww, q] of [[0, 30, 0.5], [34, 24, 0.36], [62, 40, 0.62], [108, 22, 0.42], [134, 34, 0.56], [172, 26, 0.36], [202, 38, 0.6], [244, 30, 0.44]]) { const y0 = Math.round(h * (1 - q)); g.r(x, y0, ww, h, f[2]); g.r(x, y0, ww, 1, f[3]); for (let y = y0 + 5, j = 0; y < h - 6; y += 7, j++) for (let u = x + 4, i = 0; u < x + ww - 5; u += 7, i++) g.r(u, y, 3, 3, lit(x + i, j) < 3 ? R.gold[lit(x + i, j) ? 1 : 2] : f[1]); }
  for (const [x, ww, q] of [[12, 34, 0.24], [80, 46, 0.3], [150, 30, 0.22], [226, 44, 0.28]]) { const y0 = Math.round(h * (1 - q)); g.r(x, y0, ww, h, f[1]); g.r(x, y0, ww, 1, f[2]); for (let u = x + 5, i = 0; u < x + ww - 6; u += 9, i++) if ((i + x) % 3 === 0) g.r(u, y0 + 6, 4, 4, R.gold[1]); }
  const rnd = (i) => { const v = Math.sin(i * 78.233) * 43758.5453; return v - Math.floor(v); };
  for (let i = 0; i < 60; i++) { const x = rnd(i) * (w - 4); const y = (rnd(i + 90) * h + n * (h / 4)) % h; const l = 5 + ((i * 3) % 6); g.r(x + 1, y, 1, l, R.white[4]); g.r(x, y + l, 1, l - 2, f[5]); }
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

/** 바닥 타일. r: 칠하는 함수(g.r 이거나 어떤 모양 안쪽에만 칠하는 것), 색 셋은 줄눈·타일·밝은 자국. 몇 장에만 닳은 자국이 있다 */
export const tiling = (r, w, h, [a, b, hi]) => {
  const nx = 16; const nz = 7;
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const x0 = Math.round((i * w) / nx); const x1 = Math.round(((i + 1) * w) / nx); const y0 = Math.round((j * h) / nz); const y1 = Math.round(((j + 1) * h) / nz);
    r(x0, y0, x1 - x0, y1 - y0, b); r(x0, y1 - 1, x1 - x0, 1, a); r(x1 - 1, y0, 1, y1 - y0, a);
    const k = (i * 7 + j * 11) % 13;                                    // 점을 흩뿌리지 않고 두세 칸씩 묶는다
    if (k === 0) { r(x0 + 22, y0 + 18, 10, 1, a); r(x0 + 28, y0 + 19, 9, 1, a); } if (k === 5) { r(x1 - 14, y1 - 9, 6, 1, a); r(x1 - 10, y1 - 8, 5, 1, a); } if (k === 9) r(x0 + 40, y0 + 9, 7, 1, hi); if (k === 3) r(x0 + 3, y0 + 2, 12, 1, hi);
  }
};
/** 바닥 앞쪽 턱 */
export const ledge = P('t_ledge', (g, w, h) => { const f = R.floor; g.r(0, 0, w, h, R.ink[1]); g.r(0, 0, w, 3, f[2]); g.r(0, 3, w, 6, R.ink[0]); g.r(0, 9, w, 1, f[0]); g.r(0, h - 4, w, 4, R.ink[0]); });
/**
 * 병원 벽: 아래쪽은 짙은 판, 위쪽은 밝은 벽. 바닥에서 잰 높이로 그려서 조각난 벽끼리 이어진다. id: 방마다 다른 이름
 * scratches: 긁힌 자국 [x, 높이, 길이, 기울기], chips: 칠이 벗겨진 자리 [x, 높이, 폭]
 */
export const hospital = (id, scratches, chips) => (y0, H, X0, W) => P(`t_wall_${id}_${y0}_${H}_${X0}_${W}`, (g, w, h) => {
  const Y = (u) => Math.round(((y0 + H - u) / H) * h); const X = (u) => Math.round(((u - X0) / W) * w); const [d, c, b, m, a] = R.wall;
  const row = (u0, u1, col) => g.r(0, Y(u1), w, Y(u0) - Y(u1), col); row(-1, 60, a); row(52, 60, m); row(51.2, 52, a);
  row(0, 14, c); row(14, 14.7, d); row(14.7, 17, b); row(17, 17.7, m);
  for (let u = Math.ceil(X0 / 16) * 16; u < X0 + W; u += 16) { const n = Math.max(0, Y(3) - Y(13.4)); g.r(X(u), Y(13.4), 1, n, d); g.r(X(u) + 1, Y(13.4), 1, n, b); }
  for (const [u, v, n, dy] of scratches) for (let i = 0; i < n; i++) g.r(X(u) + i * 3, Y(v) + Math.round(i * dy), 3, 1, i % 4 === 2 ? b : m);
  for (const [u, v, n] of chips) { g.r(X(u), Y(v), n, 2, m); g.r(X(u) + 1, Y(v) + 2, n - 3, 1, m); }
});

// ------------------------------------------------------------------ 병실·복도 앞쪽 가장자리에 놓는 것들. 모두 z 177 뒤(막힌 줄)에만 있고 낮아서 사람을 거의 안 가린다
/** 걷어 낸 앞벽의 밑동과 손잡이. x0~x1 */
export const rail = (k, x0, x1) => {
  k.box(x0, 0, 178.6, x1 - x0, 3.4, 3.4, { t: `${R.wall[1]}/plain`, f: `${R.wall[0]}/plain`, all: `${R.wall[0]}/plain` });
  for (let x = x0 + 6; x < x1 - 2; x += 36) k.box(x, 3.4, 179.6, 1.2, 5, 1.2, C.steel); k.box(x0 + 2, 8.2, 179.2, x1 - x0 - 4, 1.4, 1.6, { t: `${R.wood[4]}/plain`, f: `${R.wood[3]}/plain`, all: `${R.wood[2]}/plain` });
};
// 맨 앞줄 물건은 윗면이 높이 8 을 넘지 않는다. 바로 뒤에 선 사람의 허리 아래만 가리게
const cartFace = P('t_cart', (g, w, h) => {
  const s = R.white; frame(g, w, h, s[3], s[5], s[1]); const tag = [R.red[2], R.gold[1], R.teal[3]];
  for (let i = 0; i < 3; i++) { const x = 3 + Math.round((i * (w - 6)) / 3); const ww = Math.round((w - 6) / 3) - 2; const hh = h - 7; g.r(x, 3, ww, hh, s[4]); g.r(x, 3 + hh, ww, 1, s[1]); g.r(x + ww, 3, 1, hh, s[2]); g.r(x + 3, 5, 7, 4, tag[i]); g.r(x + ww - 14, 6, 10, 2, s[0]); }
});
/** 약 싣는 낮은 수레: 서랍 셋, 윗판에 약컵 쟁반과 구급상자 */
export const cart = (k, x) => {
  const s = R.white; for (const q of [x + 1.6, x + 26]) k.cyl(q, 0, 181, 1, 1, 1.2, 8, C.ink);
  k.box(x, 1.2, 177.4, 28, 4.3, 5, { f: cartFace, t: null, all: C.side }); k.box(x - 0.6, 5.5, 177, 29.2, 0.7, 5.8, { t: `${s[3]}/plain`, f: `${s[5]}/plain`, all: C.side }); k.box(x + 28, 3.4, 178, 2.4, 0.9, 3.6, C.steel);
  k.at(0, 6.2, 0, () => {
    k.box(x + 1.4, 0, 178, 11.4, 0.5, 4, { t: `${R.teal[2]}/plain`, all: `${R.teal[1]}/plain` }); for (let i = 0; i < 4; i++) k.cyl(x + 3 + i * 2.7, 0.5, 180 + (i & 1) * 0.6, 0.8, 1, 1, 7, C.shell, { top: `${[R.red[2], s[5], R.gold[1], R.beam[1]][i]}/flat` });
    k.box(x + 14.6, 0, 178.8, 5.6, 0.8, 3, { f: `${s[4]}/plain`, t: `${s[5]}/plain`, all: C.side }); k.box(x + 22, 0, 179.2, 5, 1.8, 2.6, { f: `${s[5]}/plain`, t: `${R.beam[2]}/plain`, all: C.side }); k.box(x + 23.6, 0.6, 181.82, 1.8, 0.6, 0.1, `${R.red[1]}/flat`); k.box(x + 24.2, 0.1, 181.82, 0.6, 1.6, 0.1, `${R.red[1]}/flat`);
  });
};
/** 낮은 방열기와 그 위에서 말리는 수건 */
export const heater = (k, x, w, towel) => {
  const s = R.white; k.box(x, 0.8, 178.8, w, 6, 2.6, { t: `${s[4]}/plain`, f: `${s[2]}/plain`, all: C.side }); for (let i = x + 1.4; i < x + w - 1.6; i += 2.7) k.box(i, 1.3, 181.4, 1.5, 4.9, 0.5, { f: `${s[4]}/flat`, all: `${s[2]}/flat` });
  if (towel) { k.box(x + w * 0.5, 6.8, 178.6, 11, 0.5, 3.5, `${towel[1]}/plain`); k.box(x + w * 0.5, 2.4, 182, 11, 4.8, 0.4, { f: `${towel[0]}/plain`, all: `${towel[1]}/plain` }); k.box(x + w * 0.5, 3.6, 182.4, 11, 0.8, 0.1, `${towel[2]}/flat`); }
};
/** 가운데가 볼록하고 네 귀가 가라앉은 베개. (x, y, z) 는 왼쪽-아래-뒤 */
export const pillow = (k, x, y, z, w, d) => { const f = (u, v) => [x + u * w, y + 3.4 * ((1 - (2 * u - 1) ** 6) * (1 - (2 * v - 1) ** 4)) ** 0.5, z + v * d]; k.cloth(16, 12, f, (u, v) => (v > 0.86 ? R.white[2] : v > 0.72 ? R.white[3] : Math.abs(u - 0.5) < 0.2 && Math.abs(v - 0.42) < 0.13 ? R.white[3] : R.white[4])); };
