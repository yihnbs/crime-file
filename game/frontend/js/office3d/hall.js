// 3층 복도 모델. 가구 좌표는 js/witness/places.js 의 hall 과 맞췄다 (x→x, y→z). 그리는 규칙: design/맵_도트_규칙.md
// 왼쪽이 302호 문, 가운데가 간호사실, 오른쪽 끝 창으로 비 오는 아침이 보인다. 벽과 바닥은 병실(ward.js)에서 이어진다.
import { P, line, glyphs, write } from './art.js';
import { at, blink } from './office.js';
import { shell, doorway } from './parts.js';
import { flip } from './alive.js';
import { RAMP, PALETTE, TOON, GRADE, C, fill, frame, rain, door } from './toon.js';

const R = RAMP;
const COUNTER = 16.4;      // 간호사실 카운터 윗면
const SEAT = 7.4;          // 대기 의자 앉는 면

/** 조사 지점과 나가는 곳의 안내 글씨가 붙는 자리 [x, 높이, z] */
export const ANCHOR = { h_station: [192, 48, 58], h_vending: [257.5, 43, 62], h_board: [97.5, 48.4, 58], h_clock: [132, 47.6, 58], h_floor: [130, 9, 150], ward: [36, 43.6, 58] };

// ------------------------------------------------------------------ 그림 (점 하나 = 화면 1280×720 의 한 칸)
const tiles = P('h_tiles', (g, w, h) => {
  const nx = 16; const nz = 7; const [, a, b, hi] = R.floor;
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const x0 = Math.round((i * w) / nx); const x1 = Math.round(((i + 1) * w) / nx); const y0 = Math.round((j * h) / nz); const y1 = Math.round(((j + 1) * h) / nz);
    g.r(x0, y0, x1 - x0, y1 - y0, b); g.r(x0, y1 - 1, x1 - x0, 1, a); g.r(x1 - 1, y0, 1, y1 - y0, a); g.r(x0 + 2, y0 + 1, 9, 1, hi); g.r(x0 + 1, y0 + 2, 1, 5, hi);
    const k = (i * 5 + j * 9) % 14; if (k === 0) { g.r(x0 + 22, y0 + 18, 10, 1, a); g.r(x0 + 28, y0 + 19, 9, 1, a); } if (k === 6) { g.r(x1 - 14, y1 - 9, 6, 1, a); g.r(x1 - 10, y1 - 8, 5, 1, a); }
  }
  // 길잡이 띠 아래로 이동 침대 바퀴가 끌린 자국
  for (const [x, y, n] of [[262, 210, 5], [274, 214, 4], [300, 196, 4]]) for (let i = 0; i < n; i++) g.r(x + i * 7, y - i, 7, 1, a);
});
const ledge = P('h_ledge', (g, w, h) => { const f = R.floor; g.r(0, 0, w, h, R.ink[1]); g.r(0, 0, w, 3, f[2]); g.r(0, 3, w, 6, R.ink[0]); g.r(0, 9, w, 1, f[0]); g.r(0, h - 4, w, 4, R.ink[0]); });
/** 병실과 같은 벽: 아래쪽은 짙은 판, 위쪽은 밝은 벽. 바닥에서 잰 높이로 그려서 조각난 벽끼리 이어진다 */
const wall = (y0, H, X0, W) => P(`h_wall_${y0}_${H}_${X0}_${W}`, (g, w, h) => {
  const Y = (u) => Math.round(((y0 + H - u) / H) * h); const X = (u) => Math.round(((u - X0) / W) * w); const [d, c, b, a] = R.wall;
  const row = (u0, u1, col) => g.r(0, Y(u1), w, Y(u0) - Y(u1), col); row(-1, 60, a); row(52, 60, b); row(51.2, 52, a);
  row(0, 14, c); row(14, 14.7, d); row(14.7, 17, b); row(17, 17.7, a);
  for (let u = Math.ceil(X0 / 16) * 16; u < X0 + W; u += 16) { const n = Math.max(0, Y(3) - Y(13.4)); g.r(X(u), Y(13.4), 1, n, d); g.r(X(u) + 1, Y(13.4), 1, n, b); }
  // 이동 침대가 부딪쳐 긁힌 자국, 칠이 벗겨진 자리
  const scratch = (u, v, n, dy) => { for (let i = 0; i < n; i++) g.r(X(u) + i * 3, Y(v) + Math.round(i * dy), 3, 1, i % 4 === 2 ? b : a); };
  scratch(8, 10, 6, 0.4); scratch(10, 8.2, 8, 0.4); scratch(70, 8.4, 8, 0.2); scratch(78, 7, 5, 0.3); scratch(287, 9, 6, -0.4);
  for (const [u, v, n] of [[11, 31, 6], [62, 40, 5], [271, 38, 5]]) { g.r(X(u), Y(v), n, 2, b); g.r(X(u) + 1, Y(v) + 2, n - 3, 1, b); }
});
/** 두 배로 키운 도트 글씨 간판. 글자 크기에 맞춰 폭과 높이가 정해진다 */
function sign(k, cx, z, on, str) {
  const t = glyphs(str, 'mid'); const w = t.w * 2 + 16; const h = t.h * 2 + 8; const [fx, fy] = k.atlas.density.f; const W = w / fx; const H = h / fy;
  const art = P(`h_sign_${str}`, (g, a, b) => { g.r(0, 0, a, b, R.teal[0]); g.r(1, 1, a - 2, b - 2, R.teal[1]); g.r(1, 1, a - 2, 1, R.teal[3]); write(g, str, (a - t.w * 2) >> 1, (b - t.h * 2) >> 1, R.white[5], 'mid', 2); });
  k.box(cx - W / 2, on, z, W, H, 0.8, { f: art, all: `${R.teal[0]}/flat` }, { glow: { f: 0.8 }, snap: true }); k.signs.push({ at: [cx, on, z], half: w / 2, h });
}
/** 복도 게시판: 면회 안내, 낙상 주의, 손 씻기 */
const board = P('h_board', (g, w, h) => {
  const s = R.white; const o = R.wood; frame(g, w, h, o[2], o[4], o[1]); g.r(3, 3, w - 6, h - 6, o[1]); g.r(4, 4, w - 8, h - 8, o[3]);
  const page = (x, y, ww, hh, c, lo) => { g.r(x + 1, y + hh, ww, 1, o[2]); g.r(x, y, ww, hh, c); g.r(x, y + hh - 1, ww, 1, lo); g.r(x + (ww >> 1) - 1, y - 1, 3, 3, R.red[1]); };
  const title = (x, y, ww, str, c) => { const t = glyphs(str, 'mid'); write(g, str, x + ((ww - t.w * 2) >> 1), y, c, 'mid', 2); return y + t.h * 2 + 5; };
  const rows = (x, y, end, list, c) => { for (let i = 0; y < end; y += 5, i++) g.r(x, y, list[i % list.length], 2, c); };
  page(8, 8, 58, h - 16, s[5], s[3]); rows(14, title(8, 13, 58, '면회', R.navy[1]), h - 13, [44, 38, 44, 26], s[2]);
  const bw = w - 80; page(72, 7, bw, 43, R.gold[2], R.gold[1]); rows(80, title(72, 12, bw, '낙상 주의', R.red[1]), 47, [bw - 18, bw - 46], R.wood[2]);
  page(72, 55, 52, h - 62, R.beam[2], s[2]); fill(g, [[80, 58], [84, 64], [84, 68], [76, 68], [76, 64]], R.navy[1]); rows(90, 60, h - 11, [28, 22], R.floor[2]);
  page(130, 55, w - 138, h - 62, R.rose[3], R.rose[2]); rows(136, 60, h - 11, [w - 152, w - 164, w - 156], R.rose[1]);
});
const clock = (hh, mm) => P(`h_clock_${hh}_${mm}`, (g, w, h) => {
  const s = R.white; const n = R.ink[1]; const cx = (w - 1) / 2; const cy = (h - 1) / 2; g.r(0, 0, w, h, R.floor[0]); g.r(0, 0, w, 1, R.floor[3]); g.r(0, h - 1, w, 1, R.ink[0]);
  const r = Math.min(w, h) / 2 - 2; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const q = Math.hypot(x - cx, y - cy); if (q <= r) g.r(x, y, 1, 1, q > r - 1.4 ? s[2] : s[5]); }
  for (let i = 0; i < 12; i++) { const a = (i / 12) * 6.2832; const t = i % 3 ? 1 : 2; g.r(cx + Math.sin(a) * (r - 4) - (t - 1) / 2, cy - Math.cos(a) * (r - 4) - (t - 1) / 2, t, t, i % 3 ? s[1] : n); }
  const A = (((hh % 12) + mm / 60) / 12) * 6.2832; const B = (mm / 60) * 6.2832;
  line(g, cx - 0.5, cy - 0.5, cx - 0.5 + Math.sin(A) * r * 0.5, cy - 0.5 - Math.cos(A) * r * 0.5, n, 3); line(g, cx, cy, cx + Math.sin(B) * r * 0.76, cy - Math.cos(B) * r * 0.76, n, 2); g.r(cx - 0.5, cy - 0.5, 2, 2, R.red[1]);
});
/** 간호사실 앞판: 밝은 판에 청록 띠 */
const counter = P('h_counter', (g, w, h) => {
  const [, s1, s2, s3, s4, s5] = R.white; const [, d, c, b] = R.teal; g.r(0, 0, w, h, s4); g.r(0, 0, w, 1, s5); g.r(0, 14, w, 7, c); g.r(0, 14, w, 1, b); g.r(0, 20, w, 1, d);
  for (let i = 1; i < 4; i++) { const x = Math.round((i * w) / 4); g.r(x, 1, 1, h - 6, s2); g.r(x + 1, 1, 1, h - 6, s5); } g.r(0, h - 6, w, 6, s1); g.r(0, h - 6, w, 1, s2);
  for (const [x, y, l] of [[58, h - 13, 9], [62, h - 11, 6], [214, h - 12, 8], [300, h - 15, 6]]) g.r(x, y, l, 1, s3);
});
const files = (key, list) => P(`h_files_${key}`, (g, w, h) => { g.r(0, 0, w, h, R.ink[1]); let x = 1; for (let i = 0; x < w - 4; i++) { const [q, lo] = list[i % list.length]; const t = Math.min(6 + ((i * 3) % 4), w - 1 - x); const y = (i * 5) % 7 === 3 ? 3 : 0; g.r(x, y, t, h - y, q); g.r(x + t - 1, y, 1, h - y, lo); g.r(x + 1, y + 5, t - 3, 4, R.white[5]); x += t; } });
const chart = P('h_chart', (g, w, h) => { const s = R.white; g.r(0, 0, w, h, R.navy[1]); g.r(2, 1, w - 4, h - 3, s[5]); const m = w >> 1; g.r(m, 0, 1, h, s[1]); for (let y = 3; y < h - 3; y += 3) { g.r(4, y, m - 7, 1, s[1]); g.r(m + 3, y, m - 7 - (y % 2) * 3, 1, y === 3 ? R.red[1] : s[1]); } });
const ledger = P('h_ledger', (g, w, h) => { const s = R.white; g.r(0, 0, w, h, R.wood[2]); g.r(2, 2, w - 4, h - 3, s[5]); for (let y = 5; y < h - 2; y += 3) g.r(4, y, w - 8, 1, s[2]); g.r((w >> 1) - 5, 0, 10, 2, s[1]); });
const screen = P('h_screen', (g, w, h) => { frame(g, w, h, R.ink[1], R.floor[2], R.ink[0]); g.r(2, 2, w - 4, h - 5, R.floor[0]); fill(g, [[8, h - 3], [22, 2], [30, 2], [16, h - 3]], R.floor[1]); });
/** 자판기 앞면: 환한 진열창에 음료 세 줄, 오른쪽에 돈 넣는 곳, 아래에 꺼내는 곳 */
const vend = P('h_vend', (g, w, h) => {
  const [n0, n1] = R.navy; const s = R.white; frame(g, w, h, n1, R.floor[4], n0); const W = w - 24; const H = Math.round(h * 0.56);
  g.r(4, 5, W + 2, H + 2, R.ink[1]); g.r(5, 6, W, H, s[5]); const cans = [[R.red[1], R.red[2]], [R.wood[1], R.wood[3]], [R.gold[1], R.gold[2]], [R.teal[1], R.teal[2]]];
  for (let j = 0; j < 3; j++) { const y = 6 + Math.round(((j + 1) * H) / 3); g.r(5, y - 6, W, 6, R.beam[1]); g.r(5, y - 6, W, 1, s[2]); for (let i = 0; i * 9 + 14 < W; i++) { const [lo, hi] = cans[(i + j) % 4]; const x = 9 + i * 9; const t = j === 1 ? 11 : 14; g.r(x, y - 6 - t, 6, t, lo); g.r(x, y - 6 - t, 2, t, hi); g.r(x + 1, y - 7 - t, 4, 1, s[1]); g.r(x + 1, y - 4, 4, 2, i === 3 && j === 0 ? R.red[1] : R.leaf[2]); } }
  const x = w - 15; g.r(x, 6, 11, H, n0); g.r(x + 2, 10, 7, 5, R.ink[0]); g.r(x + 3, 12, 4, 1, R.beam[0]); g.r(x + 2, 22, 7, 9, s[2]); g.r(x + 5, 24, 1, 5, R.ink[0]); g.r(x + 2, 38, 7, 3, R.ink[0]); g.r(x + 2, 41, 7, 1, s[2]);
  const y = Math.round(h * 0.74); g.r(6, y, w - 12, 17, n0); g.r(8, y + 2, w - 16, 13, R.ink[0]); g.r(8, y + 2, w - 16, 5, R.floor[1]); g.r(8, y + 7, w - 16, 1, R.floor[3]); g.r(1, h - 5, w - 2, 4, R.ink[1]);
});
const caution = P('h_caution', (g, w, h) => {
  const [c, b, a] = R.gold; const n = R.ink[1]; frame(g, w, h, b, a, c); const m = w >> 1; for (let i = 0; i < 9; i++) g.r(m - i, 4 + i, i * 2 + 1, 1, n); g.r(m - 7, 12, 15, 1, a); g.r(m, 7, 1, 3, a); g.r(m, 11, 1, 1, a);
  g.r(5, 17, w - 10, 2, n); g.r(7, 21, w - 14, 2, n); g.r(1, h - 3, w - 2, 2, c);
});
/** 보온병 가방 앞면: 누벼 놓은 천에 지퍼 한 줄, 노란 이름표 */
const lunch = P('h_lunch', (g, w, h) => {
  const [n0, n1] = R.navy; const f = R.floor; g.r(0, 0, w, h, n1); g.r(0, 0, 2, h, f[2]); g.r(w - 2, 0, 2, h, n0); g.r(0, h - 2, w, 2, n0);
  g.r(1, 2, w - 2, 2, f[3]); for (let x = 3; x < w - 3; x += 4) g.r(x, 2, 2, 2, n0); for (const x of [9, w - 10]) for (let y = 7; y < h - 3; y += 4) g.r(x, y, 1, 2, f[2]);
  g.r((w >> 1) - 5, 9, 10, 6, R.gold[1]); g.r((w >> 1) - 5, 9, 10, 1, R.gold[2]);
});
const chairBack = P('h_back', (g, w, h) => { const [d, c, b, a] = R.teal; frame(g, w, h, b, a, c); g.r(8, 7, w - 16, 1, c); g.r(8, 8, w - 16, 1, a); g.r(0, h - 3, w, 3, d); });
const chairSeat = P('h_seat', (g, w, h) => { const [, c, b, a] = R.teal; g.r(0, 0, w, h, b); g.r(0, 0, w, 3, c); g.r(6, h - 7, w - 12, 1, a); g.r(0, h - 2, w, 2, a); });
const sheetTop = P('h_mattress', (g, w, h) => { const s = R.white; g.r(0, 0, w, h, s[4]); g.r(0, 0, w, 1, s[3]); g.r(0, h - 1, w, 1, s[5]); for (const [x, y, l] of [[54, 9, 24], [62, 14, 18], [70, 24, 26], [58, 29, 14]]) { g.r(x, y, l, 1, s[3]); g.r(x + 3, y + 1, l - 5, 1, s[5]); } });
const blanket = P('h_blanket', (g, w, h) => { const [d, c, b, a] = R.teal; g.r(0, 0, w, h, b); g.r(0, 0, 9, h, a); g.r(9, 0, 1, h, d); for (const x of [26, 44]) { g.r(x, 3, 1, h - 6, c); g.r(x + 1, 3, 1, h - 6, a); } });

// ------------------------------------------------------------------ 바닥에 납작하게 깔리는 것
/** 도트 한 줄씩 깐다. spans(z) → [[x0, x1], …]. 화면의 줄에 맞춰 잘라서 가장자리가 계단으로 끊긴다 */
function rows(k, z0, z1, y, c, spans, glow = 0) {
  const n = k.atlas.density.t[1]; const m = k.atlas.density.t[0]; const q = (x) => Math.round(x * m) / m;
  for (let i = Math.floor(z0 * n); i < z1 * n; i++) { const a = i / n; const b = (i + 1) / n; k.hold((a + b) / 2, () => { for (const [x0, x1] of spans((a + b) / 2)) if (q(x1) > q(x0)) k.quad([q(x0), y, b], [q(x1), y, b], [q(x1), y, a], [q(x0), y, a], null, c, glow); }); }
}
/** 타원 여러 개가 합쳐진 물웅덩이. 한 줄의 겹치는 구간은 하나로 잇는다 */
const pool = (list, d) => (z) => {
  const s = list.map(([x, c, rx, rz]) => { const t = 1 - ((z - c) / (rz + d * 1.6)) ** 2; return t > 0 ? [x - (rx + d) * Math.sqrt(t), x + (rx + d) * Math.sqrt(t)] : null; }).filter(Boolean).sort((a, b) => a[0] - b[0]);
  return s.reduce((o, [a, b]) => { const l = o.at(-1); if (l && a <= l[1]) l[1] = Math.max(l[1], b); else o.push([a, b]); return o; }, []);
};
/** 끊긴 가로줄들 [x0, x1, z0, z1] */
const bars = (list) => (z) => list.filter(([, , a, b]) => z >= a && z < b).map(([x0, x1]) => [x0, x1]);

/** 신발 밑창. (u 옆, v 앞이 -) 자리의 색: 젖은 바탕 위에 무늬가 밝게 뜬다. kind: 'wave' 물결무늬 / 'bars' 굵은 줄 셋 */
function sole(u, v, kind) {
  const toe = (u / 2) ** 2 + ((v + 1.5) / 3) ** 2 <= 1; const heel = (u / 1.5) ** 2 + ((v - 3.1) / 1.5) ** 2 <= 1; if (!toe && !heel) return null; if (heel) return R.floor[5];
  const q = kind === 'bars' ? (v + 4.4) / 2.1 : (v + 4.5 + Math.abs(((u + 9) % 2) - 1) * 1.1) / 1.6; return ((q % 1) + 1) % 1 < (kind === 'bars' ? 0.62 : 0.5) ? R.floor[5] : R.floor[3];
}
/** 젖은 신발 자국 하나를 화면의 점에 맞춰 찍는다. (x,z) 가 가운데, ry 가 가는 쪽 */
function print(k, x, z, ry, kind, left) {
  const [m, n] = k.atlas.density.t; const c = Math.cos(ry); const s = Math.sin(ry); const o = left ? -2 : 2; const cx = x + o * c; const cz = z - o * s;
  for (let i = Math.floor((cz - 5) * n); i < (cz + 5) * n; i++) {
    const b = (i + 1) / n; const a = i / n; let from = 0; let last = null;
    k.hold((a + b) / 2, () => { for (let j = Math.floor((cx - 5) * m); j <= (cx + 5) * m + 1; j++) { const dx = (j + 0.5) / m - cx; const dz = (i + 0.5) / n - cz; const p = sole(dx * c - dz * s, dx * s + dz * c, kind); if (p === last) continue; if (last) k.quad([from / m, 0.12, b], [j / m, 0.12, b], [j / m, 0.12, a], [from / m, 0.12, a], null, last); from = j; last = p; } });
  }
}
/** 자국 한 줄: 점들을 잇는 길을 따라 왼발 오른발을 번갈아 찍는다 */
function trail(k, pts, kind, step = 7.5) {
  let n = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, az] = pts[i]; const [bx, bz] = pts[i + 1]; const len = Math.hypot(bx - ax, bz - az); const ry = Math.atan2(-(bx - ax), -(bz - az));
    for (let d = i ? step : 0; d <= len; d += step) { print(k, ax + ((bx - ax) * d) / len, az + ((bz - az) * d) / len, ry, kind, n & 1); n++; }
  }
}

/** 빛만 막는 얇은 판 (화면에는 안 보인다). 그림을 안 쓰니까 크기가 커도 그림판 자리를 안 먹는다 */
const lid = (k, x0, x1, y, z0, z1) => k.quad([x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0], null, '#000000', 0, true);

// ------------------------------------------------------------------ 벽에 붙은 것
function walls(k) {
  const s = R.white;
  shell(k, { slab: ledge, floor: tiles, wall, base: R.wall[4], skirt: R.wall[1], holes: [[150, 234], [278, 312]], sill: [17, 46], under: R.floor[0], edge: `${R.floor[1]}/plain` });
  // 형광등 빛이 떨어지는 자리만 네모나게 뚫은 뚜껑: 302호 문 앞, 게시판에서 간호사실까지
  k.part('lid', () => {
    const B = (x0, x1, a, b) => lid(k, x0, x1, LID, a, b); let x = -60;
    for (const [a, b, top, floor] of POOLS) { B(x, a, -80, 320); B(a, b, -80, 57 + (LID - top) * SLOPE); B(a, b, floor + LID * SLOPE, 320); x = b; } B(x, 380, -80, 320);
  });
  // 가구 밑의 그늘. 병실처럼 오른쪽·앞쪽으로 조금만 나온다
  k.part('decal:shade', () => {
    rows(k, 57, 175, 0.03, R.floor[1], bars([[147, 239.6, 65, 67], [268, 270, 59, 66.4], [173, 255.6, 132, 147.6], [23, 70, 156, 168.4], [102, 109.6, 140, 146]]));
    for (const [x, z, rx, rz] of [[302.4, 161, 7, 5.6], [161, 71.4, 3.8, 3.2], [274.6, 61.2, 3.6, 3]]) rows(k, z - rz, z + rz, 0.03, R.floor[1], pool([[x, z, rx, rz]], 0));
  });
  // 창에서 드는 푸른 아침 빛: 유리 네 장이 바닥에 비스듬히 떨어진다. 타일 줄눈은 비워서 그대로 보이게 한다
  k.part('decal:day', () => rows(k, 78, 111, 0.04, R.floor[3], (z) => {
    const q = (z - 56) / 1.233; const px = 1 / k.atlas.density.t[0]; if (q < 18.4 || q > 44 || (q > 30 && q < 32.6) || (z - 57) % (123 / 7) > 123 / 7 - 0.43) return [];
    return [[279, 294], [296, 311]].flatMap(([a, b]) => { const l = a - q / 2; const r = b - q / 2; const cut = Math.floor(r / 20) * 20; return cut > l ? [[l, cut - px], [cut, r]] : [[l, r]]; });
  }, 0.43));
  // 바닥의 길잡이 띠
  k.part('decal:guide', () => { k.box(0, 0, 108.6, 320, 0.05, 2.4, { t: `${R.teal[2]}/flat`, all: null }); k.box(0, 0, 111.4, 320, 0.05, 0.9, { t: `${R.teal[3]}/flat`, all: null }); });
  for (let i = 0; i < 4; i++) blink(k, 'rain', () => k.box(278, 17, 54.6, 34, 29, 0.05, { f: rain(i), all: null }, { glow: { f: 0.94 } }));
  k.part('room', () => {
    k.box(275.6, 15.2, 55, 38.8, 1.8, 5.4, { t: `${s[5]}/plain`, all: `${s[3]}/plain` });
    for (const x of [277, 294, 311]) k.box(x, 17, 56, 2, 29, 1.4, `${s[4]}/plain`); k.box(277, 44.6, 56, 36, 1.8, 1.4, `${s[4]}/plain`); k.box(279, 30.6, 56, 32, 1.8, 1.2, `${s[3]}/plain`);
    // 302호 문과 번호판
    doorway(k, 24, 24, 42, door, { frame: `${s[2]}/plain` }); sign(k, 36, 57.2, 44.6, '302');
    k.box(53, 22, 57, 2.4, 5.4, 1.8, C.shell); k.box(53.4, 21, 57.6, 1.4, 1, 1, `${R.teal[3]}/flat`);                      // 손 소독제
    // 벽 손잡이
    for (let x = 60; x < 146; x += 20.5) k.box(x, 11.4, 57, 1.2, 1.4, 2.2, C.dsteel); k.box(56, 12.2, 58.8, 90, 1.7, 1.4, { f: `${R.wood[3]}/plain`, t: `${R.wood[4]}/plain`, all: `${R.wood[2]}/plain` });
    // 게시판 위 형광등의 몸통. 켜진 관은 아래 blink:tube
    k.box(84, 53.6, 57, 58, 2.4, 3, { f: `${s[2]}/plain`, t: `${s[3]}/plain`, all: `${s[1]}/plain` }); k.box(86, 52.2, 57.6, 54, 1.6, 1.8, `${s[3]}/flat`);
    // 비상벨과 우산꽂이. 젖은 우산 둘
    k.box(239.8, 28.6, 57, 4.4, 5, 0.8, `${s[4]}/plain`); k.box(240.8, 29.6, 57.8, 2.4, 2.8, 0.6, `${R.red[1]}/plain`); blink(k, 'ready', () => k.box(241.4, 34.6, 57.2, 1.4, 1.4, 0.9, `${R.red[2]}/flat`, { glow: 0.9 }));
    at(k, 273.6, 60.4, 0, () => {
      k.cyl(0, 0, 0, 2.3, 2.8, 7, 9, C.side, { top: C.ink });
      for (const [q, c, lo] of [[1, R.floor[2], R.navy[0]], [-1, R.red[1], R.red[0]]]) k.at(q * 0.9, 4, 0, { rz: q * -0.16 }, () => { k.cyl(0, 0, 0, 0.8, 1.7, 8.6, 8, `${c}/plain`, { top: `${lo}/flat` }); k.box(-1.7, 6.6, 1.2, 3.4, 0.9, 0.5, `${lo}/flat`); k.box(-0.4, 8.6, -0.4, 0.8, 4.4, 0.8, `${R.wood[3]}/flat`); k.box(q > 0 ? -0.4 : -2, 12.6, -0.4, 2.4, 0.9, 0.8, `${R.wood[3]}/flat`); k.box(q > 0 ? 1.3 : -2, 11.4, -0.4, 0.7, 1.4, 0.8, `${R.wood[3]}/flat`); });
    });
  });
  blink(k, 'tube', () => k.box(86.2, 52.3, 59.5, 53.6, 1.4, 0.1, { f: `${s[5]}/flat`, all: null }, { glow: { f: 1 } }));
  k.part('spot:h_board', () => k.box(72, 20, 57, 51, 27, 0.9, { f: board, all: `${R.wood[1]}/plain` }, { snap: true }));
  k.part('spot:h_clock', () => k.box(126, 33, 57, 12, 14, 1.2, { f: clock(9, 20), all: `${R.floor[0]}/plain` }, { snap: true }));
}

function station(k) {
  const s = R.white; const shelf = [[R.navy[1], R.navy[0]], [R.teal[2], R.teal[1]], [s[4], s[2]], [R.rose[2], R.rose[1]], [s[3], s[1]], [R.gold[1], R.gold[0]]];
  k.part('room', () => {
    // 간호사실 안: 뒷벽 선반의 차트철, 안쪽 책상
    k.box(144, 0, 26, 96, 34, 4, { f: `${R.wall[4]}/flat`, t: null, all: `${R.wall[2]}/flat` }, { glow: { f: 0.5 } }); k.box(144, -1, 30, 96, 1, 24, `${R.floor[1]}/flat`);
    k.box(152, 17.4, 30, 80, 0.9, 5.6, { f: `${R.wood[2]}/plain`, t: `${R.wood[3]}/plain`, all: `${R.wood[2]}/plain` });
    k.at(0, 18.3, 0, () => { for (const [x, w, h, key, o] of [[155, 30, 7.6, 'a', 0], [200, 27, 7.2, 'b', 2]]) k.box(x, 0, 30, w, h, 4.6, { f: files(key, [...shelf.slice(o), ...shelf.slice(0, o)]), t: `${s[4]}/flat`, all: `${s[2]}/plain` }); k.box(188, 0, 31, 8, 5, 3.6, { f: `${R.wood[3]}/plain`, all: `${R.wood[2]}/plain` }); });
    k.box(156, 0, 36, 70, 12.4, 12, { t: `${s[4]}/plain`, all: `${s[2]}/plain` });
    k.at(0, 12.4, 0, () => {
      at(k, 176, 41.4, 0, () => { k.box(-3, 0, -1.6, 6, 0.6, 3.4, C.ink); k.box(-0.8, 0.6, -1.2, 1.6, 4, 0.7, C.dsteel); k.box(-7, 3, -0.6, 14, 9, 1, { f: screen, all: C.ink }); k.box(4, 9.4, 0.42, 2.2, 2.2, 0.1, `${R.gold[2]}/flat`); });   // 꺼진 모니터에 붙인 쪽지
      at(k, 198, 42, 0.12, () => { for (let i = 0; i < 3; i++) k.box(-3.6 + (i & 1) * 0.4, i * 0.8, -3.4, 7.2, 0.7, 6.8, { t: `${s[5]}/plain`, all: `${s[2]}/flat` }); });
      at(k, 210, 43, 0, () => { k.cyl(0, 0, 0, 1.5, 1.6, 3, 8, `${R.rose[3]}/plain`, { top: `${R.wood[0]}/flat` }); k.box(1.4, 0.8, -0.4, 1.2, 1.5, 0.8, `${R.rose[2]}/flat`); }); k.box(216, 0, 39, 6, 4.4, 4, { f: `${s[3]}/plain`, t: `${s[4]}/plain`, all: `${s[2]}/plain` });
    });
    // 창구 테두리
    for (const x of [148, 234]) k.box(x, 17, 56.6, 2, 29, 1.2, `${s[4]}/plain`); k.box(148, 45.4, 56.6, 88, 1.6, 1.2, `${s[4]}/plain`);
  });
  k.part('spot:h_station', () => {
    k.box(146, 0, 57, 92, COUNTER, 8, { f: counter, t: `${s[4]}/plain`, all: C.side }); k.box(145.4, COUNTER, 56.6, 93.2, 0.9, 9, { f: `${s[3]}/plain`, t: `${s[4]}/plain`, all: C.side });
    k.at(0, COUNTER + 0.9, 0, () => {
      at(k, 188, 61.2, 0, () => k.box(-5.6, 0, -3.4, 11.2, 0.5, 6.8, { t: chart, all: `${R.navy[1]}/flat` })); k.rod([195.4, 0.3, 63], [200, 0.3, 61.4], 0.35, `${R.navy[1]}/flat`);                        // 펼쳐 둔 차트
      k.cyl(154, 0, 61, 1.4, 1.4, 3, 8, C.dsteel, { top: C.ink }); for (const [dx, c] of [[-0.5, R.navy[1]], [0.6, R.red[1]]]) k.rod([154 + dx, 2.6, 61], [154 + dx * 2.6, 6, 60.6], 0.35, `${c}/flat`);
      k.cyl(163, 0, 62, 1.1, 1.4, 3, 8, C.shell, { top: `${R.wood[1]}/flat` });                                                                                      // 종이컵
      k.box(223, 0, 59, 3.6, 4.6, 3.4, { f: C.shell, all: C.side }); k.box(223, 1.6, 62.42, 3.6, 1.4, 0.1, `${R.teal[2]}/flat`); k.box(224.3, 4.6, 60.2, 1, 1.4, 1, `${R.teal[3]}/flat`);   // 손 소독제
      k.box(206, 0, 58.6, 10, 0.5, 6, { t: ledger, all: `${R.wood[2]}/flat` });                                                                                           // 방문객 명부
    });
    sign(k, 192, 57.2, 47, '간호사실');
  });
  k.part('spot:h_vending', () => {
    k.box(247, 0, 57.4, 21, 41, 7.4, { f: vend, t: `${R.floor[4]}/plain`, all: `${R.navy[0]}/plain` }, { glow: { f: 0.72 } }); k.box(246.7, 41, 57.1, 21.6, 0.9, 8, { f: `${R.floor[3]}/flat`, t: `${R.floor[4]}/plain`, all: `${R.navy[0]}/flat` });
    blink(k, 'ready', () => k.box(264.8, 25.4, 64.82, 1, 1, 0.1, `${R.beam[0]}/flat`, { glow: 0.9 }));
  });
  // 젖은 바닥에 비친 자판기 불빛: 안에서 밖으로 세 단계, 멀어질수록 가로로 끊긴다
  k.part('decal:shine', () => {
    rows(k, 65, 92, 0.04, R.white[2], bars([[247, 268, 65.4, 69.8], [248.4, 266.6, 69.8, 72.4], [250, 268, 73.2, 75.4], [247.6, 263, 76.4, 78], [252, 265.4, 79.2, 80.6], [250.4, 259, 82.2, 83.4], [256, 263, 85.4, 86.4]]));
    rows(k, 65, 84, 0.06, R.beam[1], bars([[249, 264.6, 65.4, 68.6], [250.6, 263, 69.8, 71.2], [252.4, 265, 73.2, 74.4], [251, 258.6, 76.4, 77.2], [255, 261, 79.2, 80]])); rows(k, 65, 76, 0.08, R.beam[2], bars([[250.4, 263, 65.4, 67], [252, 259.6, 69.8, 70.4], [256, 262.4, 73.2, 73.8]]));
  });
}

function hall(k) {
  const s = R.white; const t = R.teal;
  k.part('room', () => {
    // 대기 의자 넷: 이쪽을 보고 앉는다
    k.box(171, 3.6, 134, 82, 1.4, 1.6, C.dsteel); for (const x of [174, 211, 248]) { k.box(x, 0, 131, 1.6, 3.6, 12, C.dsteel); k.box(x - 2, 0, 142, 5.6, 0.9, 1.6, C.dsteel); }
    for (let i = 0; i < 4; i++) {
      const x = 171.4 + i * 20.6; k.box(x, 5, 131.6, 19, SEAT - 5, 11.4, { t: chairSeat, f: `${t[1]}/plain`, all: `${t[1]}/plain` });
      k.box(x, SEAT, 129.6, 19, 9.4, 1.8, { f: chairBack, t: `${t[3]}/flat`, all: `${t[1]}/plain` }); k.box(x + 1.4, SEAT + 9.4, 129.6, 16.2, 1.2, 1.8, { f: `${t[2]}/flat`, t: `${t[3]}/flat`, all: `${t[1]}/flat` });
    }
    // 왼쪽 아래 이동 침대: 큰 바퀴, 내려온 난간, 개어 둔 담요
    at(k, 43, 160, 0, () => {
      for (const x of [-20, 18.4]) for (const z of [-6, 5]) { k.box(x, 2.4, z, 1.6, 8, 1.6, C.steel); k.at(x + 0.8, 1.7, z + 1.8, { rx: Math.PI / 2 }, () => { k.cyl(0, -0.6, 0, 1.8, 1.8, 1.2, 10, C.ink, { top: C.ink }); k.cyl(0, 0.6, 0, 0.8, 0.8, 0.1, 8, C.steel); }); }
      k.box(-19.6, 5.4, -5.6, 39.4, 1, 11.4, C.dsteel); k.box(-24, 10.2, -8, 48, 1.8, 16, { f: `${s[2]}/plain`, all: `${s[1]}/plain` }); k.box(-23, 12, -7.4, 46, 3, 14.8, { t: sheetTop, f: `${s[4]}/plain`, all: C.side });
      k.box(-21.4, 15, -5.4, 11, 2.2, 10.8, { t: `${s[5]}/plain`, f: `${s[3]}/plain`, all: C.side }); k.box(5, 15, -6.6, 15, 1.6, 13.4, { t: blanket, f: `${t[1]}/plain`, all: `${t[1]}/plain` });
      for (const x of [-24.6, 23.4]) k.box(x, 11, -7.4, 1.2, 8.6, 14.8, C.steel); for (const x of [-15, -5, 5, 15]) k.box(x, 12, 8, 0.9, 4.6, 0.6, C.steel); k.box(-16, 16.4, 8, 33, 1, 0.8, { f: `${s[4]}/flat`, t: `${s[5]}/flat`, all: C.side });
    });
    // 화분: 큼직한 잎 여덟 장
    at(k, 301, 160, 0, () => {
      k.cyl(0, 0, 0, 4.4, 5.8, 8.8, 12, C.side, { top: null }); k.cyl(0, 8.8, 0, 6.3, 6.3, 1.4, 12, C.shell, { top: `${R.wood[0]}/flat` });
      for (const [x, y, a, r, i] of [[-6.4, 15.6, 0.9, 4.6, 0], [6.6, 15, -0.9, 4.6, 0], [-3.4, 20.6, 0.45, 5, 0], [3.8, 21, -0.4, 5, 1], [-6, 18.8, 1.1, 4, 1], [6.4, 18.6, -1.1, 4, 2], [0, 24, 0, 4.6, 1], [-1.6, 16.2, 0.3, 4.4, 2], [3, 15.2, -0.7, 3.8, 1]]) {
        k.rod([0, 9, 0], [x * 0.7, y - 1.6, 0], 0.35, `${R.leaf[0]}/flat`); k.at(x, y, i * 0.7, { rz: a }, () => { k.ball(0, 0, 0, r * 0.48, r, 0.8, R.leaf[i], { seg: 10, rows: 8 }); k.box(-0.15, -r * 0.8, 0.8, 0.3, r * 1.5, 0.1, `${R.leaf[Math.min(2, i + 1)]}/flat`); });
      }
    });
    k.cyl(160, 0, 70.6, 2.6, 3.2, 7, 10, C.side, { top: C.ink });                           // 휴지통
  });
  // 셋째 자리의 보온병 가방. 2장부터 있다
  k.part('spot:h_bag', () => at(k, 222.6, 137.6, 0, () => {
    const n = R.navy; k.box(-4.8, 0, -2.6, 9.6, 7, 5.2, { f: lunch, t: `${R.floor[2]}/plain`, all: `${n[0]}/plain` }, { glow: { f: 0.6 } }); k.box(-4, 7, -1.9, 8, 0.9, 3.8, { f: `${R.floor[2]}/flat`, t: `${R.floor[3]}/flat`, all: `${n[0]}/flat` });
    k.rod([-2.6, 7.8, 0], [-2, 10, 0], 0.45, `${n[1]}/flat`); k.rod([2.6, 7.8, 0], [2, 10, 0], 0.45, `${n[1]}/flat`); k.box(-2.4, 9.8, -0.5, 4.8, 1, 1, { f: `${n[1]}/flat`, t: `${R.floor[3]}/flat`, all: `${n[0]}/flat` });
  }, SEAT));
  // 젖은 바닥과 미끄럼 주의 판
  k.part('spot:h_floor', () => {
    const W = [[128, 148.4, 19, 4.6], [112, 150, 10, 3], [145, 149.6, 9, 3.2], [134, 144.6, 9, 2.6]]; const drops = [[154.6, 152, 1.6, 0.9], [99.6, 153.4, 1.5, 0.8]];
    rows(k, 141, 155, 0.05, R.beam[1], pool([...W, ...drops], 0.4)); rows(k, 141, 155, 0.08, R.floor[4], pool(W, -0.5)); rows(k, 143, 153, 0.11, R.white[4], bars([[120, 131, 146, 146.8], [124, 128, 147.6, 148.3], [138, 146, 149.4, 150.2], [110, 116, 150.6, 151.3], [133, 137, 144.4, 145]]));
    at(k, 104, 141, 0, () => { k.at(0, 0, -2.4, { rx: 0.2 }, () => k.box(-3.4, 0, -0.5, 6.8, 11, 0.5, `${R.gold[0]}/plain`)); k.at(0, 0, 2.2, { rx: -0.2 }, () => k.box(-3.6, 0, -0.5, 7.2, 11.4, 0.5, { f: caution, all: `${R.gold[0]}/plain` }, { glow: { f: 0.6 } })); });
  });
  // 4장: 마르면서 떠오른 신발 자국. 물결무늬는 302호 쪽으로, 세 줄짜리는 의자 앞에서 끝난다
  k.part('decal:prints', () => {
    trail(k, [[122, 143], [96, 118], [60, 92], [40, 70]], 'wave');
    trail(k, [[142, 152], [176, 156], [208, 153], [221, 148.6]], 'bars');
  });
}

export function buildHall(k) { walls(k); station(k); hall(k); }

const DOWN = [0, 0.62, 0.78];                                   // 형광등 빛이 오는 쪽: 앞쪽 천장에서 벽으로
const SLOPE = DOWN[2] / DOWN[1]; const LID = 64;              // 뚜껑의 높이. 빛은 한 칸 내려갈 때마다 SLOPE 만큼 벽 쪽으로 간다
const POOLS = [[22, 50, 43.4, 74], [68, 178, 51.2, 68], [178, 206.2, 56.4, 68], [206.2, 241, 51.2, 68]];   // 빛이 떨어지는 자리 [왼쪽, 오른쪽, 벽에서 어느 높이까지, 바닥에서 어디까지]. 셋째는 간호사실 팻말까지 닿는다
export const LOOK = {
  name: '3층 복도', yaw: 0, pitch: 38, ppu: 1.9, target: [160, 0, 87], walls: ['wallL', 'wallR'],
  toon: TOON,
  hemi: ['#bcc6cb', '#4a4e5c', 3.2], front: ['#ffffff', 0], fill: [0.5, 0.56, 0.6],
  // 세기가 거리에 따라 줄지 않는 등만 쓴다 → 빛의 가장자리가 도트답게 딱 끊긴다
  lights: [
    { kind: 'sun', name: 'tube', color: '#fff0d0', power: 2, from: DOWN, shadow: { size: 4096, soft: 0, by: ['lid'] } },                                         // 형광등: 조사할 물건이 있는 벽만 네모나게 밝힌다
  ],
  palette: PALETTE,
  grade: GRADE,
};

/** 비, 12초에 한 번 두 번 깜빡하는 형광등 관 (둘 사이가 0.5초라 번쩍이지 않는다). alive.js */
export const LIFE = { dust: [], rhythm: { rain: flip(4, 8), tube: (t) => { const c = Math.floor(t * 8) % 96; return c !== 40 && c !== 44; } } };
