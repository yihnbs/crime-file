// 302호 병실 모델. 가구 좌표는 js/witness/places.js 의 ward 와 맞췄다 (x→x, y→z). 그리는 규칙: design/맵_도트_규칙.md
import { P, line, glyphs, write } from './art.js';
import { M, at, blink } from './office.js';
import { shell, doorway } from './parts.js';
import { flip } from './alive.js';
import { RAMP, DUSK, DUSK_GRADE, C, fill, frame, storm, door, legs, fern, tiling, ledge, hospital, rail, cart, heater, pillow } from './toon.js';

/** 조사 지점과 나가는 곳의 안내 글씨가 붙는 자리 [x, 높이, z] */
export const ANCHOR = { w_hand: [101, 47, 58], w_locker: [211.5, 45.5, 58], w_window: [158, 50.4, 58], w_monitor: [83, 31, 70], w_charger: [87, 17, 96], w_food: [158, 19, 118], hall: [298, 43.6, 58] };
const R = RAMP;
// 방의 빛이 푸르러서 그대로 칠하면 화면에서 한 칸 옆(풀색·보라)으로 넘어가는 색들. 이렇게 칠해야 색표의 floor 3, white 3, wood 2~4 로 나온다
const SUN = '#708fa0'; const WHITE = '#eeeada'; const WARM = ['#a87c5c', '#d6a272', '#f8d29c'];
const CAB = 13; const TABLE = 9;
// ------------------------------------------------------------------ 그림 (점 하나 = 화면 1280×720 의 한 칸)
/** 가구 밑의 그늘 [x0, z0, x1, z1]. 가구 모양을 따라 오른쪽·앞쪽으로 조금만 나온다 */
const SHADE = [[29, 57, 74, 107], [225, 57, 270, 107], [75, 80, 94, 100], [271, 80, 290, 100], [202, 57, 223.4, 65], [137, 113, 183, 129], [239, 147, 303, 164.4], [24, 147, 40, 156.5], [92.4, 57, 112, 62], [112.6, 58, 119.6, 63]];
const tiles = P('a_tiles', (g, w, h) => {
  const X = (x) => (x * w) / 320; const Z = (z) => ((z - 57) * h) / 123; const draw = (r, tone) => tiling(r, w, h, tone);
  /** 네모꼴 안쪽에만 그린다 (모서리는 계단) */
  const inside = (pts) => { const P2 = pts.map(([x, z]) => [X(x), Z(z)]); return (x, y, ww, hh, c) => { for (let v = y; v < y + hh; v++) { const xs = []; P2.forEach(([ax, ay], i) => { const [bx, by] = P2[(i + 1) % P2.length]; if (ay > v !== by > v) xs.push(ax + ((v - ay) * (bx - ax)) / (by - ay)); }); if (xs.length < 2) continue; const l = Math.max(x, Math.round(Math.min(...xs))); const r = Math.min(x + ww, Math.round(Math.max(...xs))); if (r > l) g.r(l, v, r - l, 1, c); } }; };
  const f = R.floor; draw(g.r, [f[1], f[2], f[3]]);
  for (const [x0, z0, x1, z1] of SHADE) draw(inside([[x0, z0], [x1 - 1.5, z0], [x1, z0 + 2], [x1, z1], [x0 + 1, z1]]), [f[0], f[1], f[1]]);
});
const wall = hospital('ward', [[113, 11, 5, 0.4], [116, 9.4, 7, 0.4], [275, 21.5, 6, -0.4], [12, 9, 5, 0.3]], [[8, 24, 5], [276, 33, 6]]);   // 침대와 휠체어가 부딪친 자국
const curtain = (side) => P(`a_curtain_${side}`, (g, w, h) => {
  const [, d, c, b, a] = R.wall; g.r(0, 0, w, h, b); const waist = Math.round(h * 0.62);
  for (let y = 0; y < h; y++) { const pinch = Math.max(0, 1 - Math.abs(y - waist) / (h * 0.3)); for (let i = 0; i < 5; i++) { const x = (i + 0.5) * (w / 5); const u = w / 2 + (x - w / 2) * (1 - pinch * 0.35); g.r(u - 2, y, 2, 1, c); g.r(u, y, 1, 1, d); g.r(u + 1, y, 2, 1, a); } }
  g.r(0, 0, w, 2, d); g.r(0, waist, w, 4, R.wood[3]); g.r(0, waist, w, 1, R.wood[4]); g.r(0, h - 1, w, 1, d);
});
/** 침대 둘레 커튼. 묶지 않고 반쯤 쳐 둔 것: 넓은 주름이 고르게 떨어진다 */
const drape = (key, n) => P(`a_drape_${key}`, (g, w, h) => {
  const [, , c, b, a] = R.wall; const hi = R.wall[5]; const mesh = Math.round(h * 0.16); g.r(0, 0, w, h, b);
  for (let i = 0; i < n; i++) { const x = Math.round((i * w) / n); const ww = Math.round(((i + 1) * w) / n) - x; g.r(x, 0, Math.ceil(ww * 0.3), h, a); g.r(x + 1, mesh, 1, h, hi); g.r(x + Math.round(ww * 0.62), 0, Math.ceil(ww * 0.24), h, c); g.r(x + ww - 2, 0, 2, h, R.wall[1]); g.r(x + Math.round(ww * 0.2), h - 3 + (i % 2), ww, 3, R.wall[1]); }
  for (let y = 2; y < mesh; y += 3) for (let x = (y % 2) * 2; x < w; x += 4) g.r(x, y, 2, 1, R.wall[2]); g.r(0, mesh, w, 1, c);     // 윗단의 그물
});
const speaker = P('a_radio', (g, w, h) => { const o = R.wood; frame(g, w, h, o[2], o[4], o[1]); g.r(3, 3, w * 0.5, h - 6, o[0]); for (let y = 4; y < h - 4; y += 2) g.r(4, y, w * 0.5 - 2, 1, o[2]); g.r(w * 0.62, 3, w * 0.3, 4, R.gold[2]); g.r(w * 0.7, 3, 1, 4, R.red[1]); g.r(w * 0.68, h - 7, 4, 4, R.white[4]); });
const wash = P('a_wash', (g, w, h) => { const s = R.white; frame(g, w, h, s[5], s[5], s[2]); g.r(2, 2, w - 4, 7, R.teal[2]); g.r(5, 5, w - 10, 1, s[5]); fill(g, [[w / 2, 13], [w / 2 + 7, 23], [w / 2 + 4, 29], [w / 2 - 4, 29], [w / 2 - 7, 23]], R.beam[1]); g.r(w / 2 - 3, 21, 2, 4, s[5]); for (let y = 33; y < h - 3; y += 4) g.r(5, y, w - 10 - ((y * 3) % 7), 1, s[1]); });
// ------------------------------------------------------------------ 침대 윗면
// 볼록한 이불과 베개를 화면에서 보이는 그대로 한 장에 그리고, 높이가 있는 면(relief)에 똑바로 비춘다. 그래서 점 하나가 화면의 한 칸이다
const Q = { x0: 0.2, x1: 43.8, z0: 61.7, z1: 103.3 };                       // 침대 왼쪽 끝에서 잰 x, 방의 z
const FOOT = 13.4; const SHEET = 11.6;
/** 높이. m: 내 자리 */
const heap = (m) => (x, z) => {
  const side = Math.min(x - Q.x0, Q.x1 - x); const px = Math.abs(x - 22) / 14.5; const pz = Math.abs(z - 68.2) / 5.6; const p = px < 1 && pz < 1 ? 3 * (1 - px ** 4) * (1 - pz ** (z < 68.2 ? 10 : 2)) : 0;
  const top = m ? 80 + (x / 44) * 9 : 76.5; const q = z > top ? Math.min(1, (z - top) / 2.4) : 0; const drop = Math.max(0, 1 - side / 3) ** 2 * 3.4 + Math.max(0, (z - 100) / 3.3) ** 2 * 2;
  return SHEET + p + q * (m ? 4.6 : 3.6) - q * drop;
};
function relief(k, X, m) {
  const { ppu, fine, pitch } = k.atlas.rig; const n = ppu * fine; const c = Math.cos(pitch); const s = Math.sin(pitch); const H = heap(m); const S = (y, z) => (z * s - y * c) * n;
  const top = S(SHEET + 4, Q.z0); const w = Math.round((Q.x1 - Q.x0) * n); const h = Math.ceil(S(SHEET, Q.z1) - top) + 8; const reg = k.atlas.art(`a_bedtop_${m}`, w, h, (g) => (m ? myBed : herBed)(g, w, h, (x) => Math.round((x - Q.x0) * n), (z, y) => Math.round(S(y, z) - top)));
  const uv = ([x, y, z]) => [reg.u0 + ((reg.u1 - reg.u0) * (x - X - Q.x0)) / (Q.x1 - Q.x0), reg.v1 - ((reg.v1 - reg.v0) * (S(y, z) - top)) / h]; const up = [[0, 1, 0], [0, 1, 0], [0, 1, 0]];
  const nu = 44; const nv = 52; const edge = (z) => (z > (m ? 82 : 76.5) ? 0 : 1.6);                                    // 요는 이불보다 좁다
  for (let j = 0; j < nv; j++) { const z0 = Q.z0 + ((Q.z1 - Q.z0) * j) / nv; const z1 = Q.z0 + ((Q.z1 - Q.z0) * (j + 1)) / nv; const e = edge(z0);
    for (let i = 0; i < nu; i++) { const V = (a, z) => { const x = Q.x0 + e + ((Q.x1 - Q.x0 - e * 2) * a) / nu; return [X + x, H(x, z), z]; }; const [a, b, d, f] = [V(i, z1), V(i + 1, z1), V(i + 1, z0), V(i, z0)]; k.tri(a, b, d, uv(a), uv(b), uv(d), null, 0, up); k.tri(a, d, f, uv(a), uv(d), uv(f), null, 0, up); } }
}
/** 모서리를 깎은 폭신한 베개 */
function puff(g, x, y, w, h, tilt, dent) {
  const [, s1, s2, s3, s4, s5] = R.white; const T = (u) => Math.round(tilt * (0.5 - u / w));
  for (let u = 0; u < w; u++) {
    const e = Math.min(u, w - 1 - u); const cut = e < 1 ? 5 : e < 2 ? 3 : e < 4 ? 2 : e < 8 ? 1 : 0; const y0 = y + T(u) + cut; const y1 = y + h + T(u) - cut; const V = (a, b, c) => g.r(x + u, a, 1, b - a, c);
    V(y0, y1, dent ? s5 : s4); if (dent) V(y1 - 11, y1 - 6, s4); V(y0 + 1, y0 + (e < 6 ? 3 : 7), s5); V(y1 - 7, y1 - 3, s3); V(y1 - 3, y1, s2); if (e < 3) V(y0 + 4, y1 - 3, s3); V(y0, y0 + 1, s2); V(y1 - 1, y1, s1); if (e === 0) V(y0, y1, s1); V(y1, y1 + 2, s3);
  }
  if (dent) { const cx = x + (w >> 1); const cy = y + (h >> 1) - 1; g.r(cx - 17, cy - 2, 30, 6, s3); g.r(cx - 13, cy - 4, 22, 2, s3); g.r(cx - 12, cy - 4, 18, 1, s2); g.r(cx - 12, cy + 4, 24, 1, s5); for (const [a, b, l] of [[-34, -3, 9], [-30, 1, 7], [22, 1, 10], [26, -4, 7]]) g.r(cx + a, cy + b, l, 1, s2); }
}
/** 요와 흰 시트 */
const sheetOn = (g, w, X, Y, base) => { const [, s1, s2, s3, s4, s5] = R.white; const a = X(Q.x0 + 1.6); const b = X(Q.x1 - 1.6); g.r(0, 0, w, 200, base); const y = Y(Q.z0, SHEET); g.r(a, y, b - a, 1, s5); g.r(a, y, 1, 200, s2); g.r(a + 1, y, 2, 200, s3); g.r(b - 4, y, 3, 200, s3); g.r(b - 1, y, 1, 200, s1); };
function myBed(g, w, h, X, Y) {
  const [, s1, s2, s3, s4, s5] = R.white; const [d, c, b, a] = R.teal; sheetOn(g, w, X, Y, s5);
  for (const [x, y, l] of [[46, 53, 20], [70, 57, 26], [92, 52, 22], [100, 62, 30], [118, 56, 18], [84, 67, 16]]) { g.r(x, y, l, 1, s2); g.r(x + 2, y + 1, l - 4, 1, s3); g.r(x + 4, y + 2, l - 6, 1, s5); }   // 누워 있던 자리의 주름
  puff(g, X(8), Y(63.2, SHEET + 2.6), X(36) - X(8), 33, 5, true);
  // 걷어 젖힌 이불: 도톰하게 말린 안감(밝은 쪽)과 그 아래로 흘러내린 자락
  const top = (x) => { const u = x / w; return Math.round(Y(80 + u * 9, SHEET + 4.2) + 4 * Math.sin(u * 7.5 + 0.6) - 2); }; const roll = (x) => Math.round(15 + 3 * Math.sin((x / w) * 9 + 1)); const end = Y(103.3, SHEET);
  const folds = [[10, 24, 5], [38, 54, 8], [70, 80, 7], [100, 116, 8], [134, 142, 6]];
  for (let x = 0; x < w; x++) {
    const t = top(x); const r = t + roll(x); const V = (y0, y1, col) => { if (y1 > y0) g.r(x, y0, 1, y1 - y0, col); }; V(t - 3, t - 1, s3); V(t - 1, t, d); V(t, r, a); V(t + 1, t + 4, s4); V(r - 5, r - 1, b); V(r - 1, r, d); V(r, h, b); V(r, r + 4, c);
    for (const [x0, x1, wide] of folds) for (let y = r + 4; y < h; y++) { const q = Math.min(1, (y - r - 4) / Math.max(1, end - r - 4)); const u = (x - (x0 + (x1 - x0) * q)) / (1.5 + wide * q); if (u > -1 && u < -0.35) g.r(x, y, 1, 1, a); else if (u >= -0.35 && u < 0.5) g.r(x, y, 1, 1, c); else if (u >= 0.5 && u < 0.75) g.r(x, y, 1, 1, d); }
    if (x < 3 || x > w - 4) V(t, h, x < 1 || x > w - 2 ? d : c);
  }
}
function herBed(g, w, h, X, Y) {
  const [, s1, s2, s3, s4, s5] = R.white; const [r0, r1, r2, r3] = R.rose; sheetOn(g, w, X, Y, s4);
  puff(g, X(8), Y(63.2, SHEET + 2.6), X(36) - X(8), 32, 0, false); for (let x = X(8) + 14; x < X(36) - 10; x += 16) { const y = Y(63.2, SHEET + 2.6) + 13; g.r(x + 1, y - 1, 3, 5, r3); g.r(x, y, 5, 3, r3); g.r(x + 1, y, 3, 3, r1); }
  const t = Y(76.5, SHEET + 2.6); const y0 = t + 13; const S = 16; const m = 1;
  // 조각마다 색 하나와 그 어두운 색. 가장자리로 갈수록 한 단 어둡게 해서 두툼하게 부푼 것으로 읽힌다
  const tone = [[WARM[2], WARM[1], WARM[0]], [r3, r2, r1], [r2, r1, r0]]; const bulge = (x) => Math.round(2.5 * Math.cos(((x - w / 2) / w) * Math.PI));
  for (let x = 0; x < w; x++) for (let y = y0; y < h; y++) {
    const v = y - y0 + bulge(x) - 2; const i = Math.floor((x + 1) / S); const j = Math.floor(v / S); const a = (x + 1) % S; const b = ((v % S) + S) % S; const edge = Math.min(x, w - 1 - x); const n = (i + j * 2 + 30) % 3; const T = tone[n];
    let lv = b > S - 4 || a > S - 3 ? 1 : 0; if (edge < 5) lv = Math.max(lv, 1); if (edge < 2) lv = 2;
    for (const [c0, c1] of [[34, 22], [104, 118]]) { const q = (y - y0) / (h - y0); const u = x - (c0 + (c1 - c0) * q); if (u > -1 && u < 1 + 8 * q) lv = Math.max(lv, 1); }   // 발치로 갈수록 넓어지는 접힘 둘
    let col = T[lv]; if (n === 0) { const p = a - 8; const q = b - 7; if (Math.abs(p) + Math.abs(q) < 4) col = r1; if (Math.abs(p) < 2 && Math.abs(q) < 2) col = R.gold[1]; } if (a === 0 || b === 0) col = lv ? r0 : r1; g.r(x, y, 1, 1, col);
  }
  g.r(0, t - 2, w, 2, s3); g.r(0, t, w, 13, s4); g.r(1, t, w - 2, 1, s5); g.r(1, t + 1, w - 2, 2, s5); g.r(0, t + 10, w, 3, s3); g.r(0, t + 13, w, 1, r0); g.r(0, t + 14, w, 2, r1); g.r(0, t, m, 13, s2); g.r(w - 1, t, 1, 13, s1); g.r(24, t + 6, 26, 1, s3); g.r(98, t + 7, 30, 1, s3);
}
const footboard = (name) => P(`a_foot_${name}`, (g, w, h) => {
  const [s0, s1, s2, s3, s4, s5] = R.white; frame(g, w, h, WHITE, s5, s1); g.r(6, 8, w - 12, h - 16, s2); g.r(7, 9, w - 14, h - 18, WHITE); g.r(7, h - 9, w - 14, 1, s4); g.r(0, h - 3, w, 2, s1);
  if (!name) return; const t = glyphs(name, 'mid'); const cw = t.w + 12; const x = (w - cw) >> 1; g.r(x - 1, 9, cw + 2, h - 17, s0); g.r(x, 10, cw, h - 19, s5); g.r(x + (cw >> 1) - 6, 7, 12, 4, s1); write(g, name, x + 6, 10 + ((h - 19 - t.h) >> 1), R.ink[1], 'mid');
});
const headboard = P('a_headboard', (g, w, h) => { const [, s1, s2, s3, s4, s5] = R.white; frame(g, w, h, WHITE, s5, s1); g.r(5, 5, w - 10, h, s2); g.r(6, 6, w - 12, h, s3); g.r(6, 6, w - 12, 1, s1); });
const headPanel = (on) => P(`a_head_${on}`, (g, w, h) => {
  const [s0, s1, s2, s3, s4, s5] = R.white; frame(g, w, h, s3, s5, s1); const x0 = (w - 96) >> 1; g.r(x0, 3, 96, 11, s1); g.r(x0 + 1, 4, 94, 9, s2);
  [R.red[1], R.beam[1], R.gold[1]].forEach((c, i) => { g.r(12 + i * 14, h - 10, 8, 6, s0); g.r(13 + i * 14, h - 9, 6, 4, c); }); for (const x of [w - 44, w - 26]) { g.r(x, h - 13, 13, 9, s1); g.r(x + 1, h - 12, 11, 7, s4); g.r(x + 3, h - 10, 2, 3, s0); g.r(x + 8, h - 10, 2, 3, s0); }
});
const locker = P('a_locker', (g, w, h) => {
  const [n0, n1] = R.navy; const [f0, f1, f2, f3, f4] = R.floor; g.r(0, 0, w, h, n0); const m = w >> 1;
  for (const [x, ww] of [[2, m - 3], [m + 1, w - m - 3]]) { g.r(x, 2, ww, h - 7, f2); g.r(x, 2, ww, 1, f4); g.r(x, 2, 1, h - 7, f3); g.r(x + ww - 1, 2, 1, h - 7, f0); for (const y of [10, 14, 18, h - 30, h - 26, h - 22]) { g.r(x + 7, y, ww - 14, 2, f0); g.r(x + 7, y + 2, ww - 14, 1, f3); } g.r(x + 7, 27, ww - 14, 9, R.white[4]); g.r(x + 9, 30, ww - 20, 1, f1); g.r(x + 9, 33, ww - 24, 1, f1); }
  for (const x of [m - 8, m + 5]) { g.r(x, h * 0.5, 3, 13, R.white[4]); g.r(x + 3, h * 0.5 + 1, 1, 13, f0); } g.r(0, h - 5, w, 5, n0); g.r(0, h - 5, w, 1, n1);
});
const mirror = P('a_mirror', (g, w, h) => { const [s0, , s2, s3, s4, s5] = R.white; frame(g, w, h, s3, s5, s0); g.r(3, 3, w - 6, h - 6, s0); g.r(4, 4, w - 8, h - 8, R.beam[1]); fill(g, [[4, h * 0.62], [w - 4, h * 0.34], [w - 4, h - 4], [4, h - 4]], R.floor[3]); fill(g, [[12, h - 4], [w - 22, 4], [w - 12, 4], [22, h - 4]], R.beam[2]); fill(g, [[27, h - 4], [w - 7, 4], [w - 4, 4], [w - 4, 9], [31, h - 4]], s4); g.r(4, 4, w - 8, 1, s2); });
const basin = P('a_basin', (g, w, h) => { const [, s1, s2, s3, s4, s5] = R.white; g.r(0, 0, w, h, s4); g.r(0, h - 1, w, 1, s5); g.r(8, 3, w - 16, h - 6, s1); g.r(6, 5, w - 12, h - 9, s1); g.r(8, 5, w - 16, h - 8, s2); g.r(14, h - 6, w - 28, 2, s3); g.r((w >> 1) - 2, h >> 1, 5, 2, R.ink[1]); });
const exit = P('a_exit', (g, w, h) => { g.r(0, 0, w, h, R.leaf[0]); g.r(1, 1, w - 2, h - 2, R.leaf[1]); const t = glyphs('EXIT', 'big'); write(g, 'EXIT', (w - t.w) >> 1, (h - t.h) >> 1, R.beam[0], 'big'); });
const drawer = (n) => P(`a_drawer_${n}`, (g, w, h) => { const [s0, s1, s2, s3, s4, s5] = R.white; g.r(0, 0, w, h, WHITE); for (let i = 0; i < n; i++) { const y = Math.round((i * h) / n); const y1 = Math.round(((i + 1) * h) / n); g.r(1, y, w - 2, 1, s5); g.r(1, y1 - 1, w - 2, 1, s1); g.r(w - 2, y, 1, y1 - y, s2); g.r(w * 0.32, y + 6, w * 0.36, 4, s0); g.r(w * 0.32, y + 6, w * 0.36, 2, s4); } });
const ecg = (n) => P(`a_ecg_${n}`, (g, w, h) => {
  const hi = R.beam[0]; g.r(0, 0, w, h, R.ink[1]); g.r(2, 2, w - 4, h - 4, R.ink[0]); for (let x = 9; x < w - 3; x += 8) g.r(x, 3, 1, h - 6, R.ink[1]); for (let y = 9; y < h - 3; y += 7) g.r(3, y, w - 6, 1, R.ink[1]);
  g.r(w - 13, 4, 8, 3, hi); g.r(4, h - 6, 9, 2, R.gold[1]); if (n < 0) return; const B = [0, 0, 0, 0, -1, -2, -1, 0, 0, 2, -9, -4, 5, 1, 0, 0, 0, -1, -3, -1, 0, 0, 0, 0]; const W = w - 8; const my = (h >> 1) + 2; const head = Math.round(((n + 0.5) / 4) * W); let last = my;
  for (let x = 0; x < W; x++) { const d = (head - x + W) % W; const y = my + B[x % B.length]; if (d < W * 0.82) g.r(4 + x, Math.min(y, last), 1, Math.abs(y - last) + 1, d < 3 ? R.white[5] : d < W * 0.5 ? hi : R.leaf[1]); last = y; }
});
const bag = P('a_iv', (g, w, h) => { const s = R.white; frame(g, w, h, s[4], s[5], s[1]); g.r(2, h * 0.42, w - 4, h * 0.52, R.beam[1]); g.r(2, h * 0.42, w - 4, 1, R.beam[2]); g.r(4, 5, w - 8, 4, R.navy[1]); });
const table = P('a_table', (g, w, h) => { const [c, b, a] = WARM; g.r(0, 0, w, h, b); for (const [x, y, l] of [[8, 5, 40], [70, 8, 52], [22, 14, 30], [104, 19, 44], [52, 24, 36]]) g.r(x, y, l, 1, c); g.r(12, 20, 26, 1, a); g.r(0, 0, w, 1, c); g.r(0, h - 1, w, 1, a); });
const paper = P('a_paper', (g, w, h) => { const s = R.white; g.r(0, 0, w, h, s[4]); g.r(2, 2, w - 4, 3, s[1]); for (let y = 7; y < h - 1; y += 3) { g.r(2, y, w * 0.4, 1, s[2]); g.r(w * 0.55, y, w * 0.36, 1, s[2]); } g.r(0, h - 1, w, 1, s[2]); });
const seat = P('a_seat', (g, w, h) => { const [d, c, b, a] = R.teal; g.r(0, 0, w, h, b); for (const q of [1 / 3, 2 / 3]) { g.r(w * q - 1, 0, 1, h, d); g.r(w * q, 0, 2, h, a); } g.r(0, 0, w, 1, c); g.r(0, h - 1, w, 1, a); g.r(w * 0.43, h * 0.55, 13, 1, c); g.r(w * 0.45, h * 0.55 + 2, 7, 1, c); });
const knit = (key, c, d, e) => P(`a_knit_${key}`, (g, w, h) => { g.r(0, 0, w, h, c); for (let y = 2; y < h; y += 6) g.r(0, y, w, 2, d); for (let x = 3; x < w - 2; x += 8) g.r(x, 5, 3, 1, e); });

// ------------------------------------------------------------------ 가구
function bed(k, x0, mine) {
  const X = x0 + 1; const s = R.white; const metal = { f: `${WHITE}/plain`, t: `${s[5]}/plain`, all: `${s[2]}/plain` };
  k.box(X + 1.4, 2, 60, 39.2, 21.4, 1.6, { f: headboard, t: `${s[5]}/plain`, all: `${s[2]}/plain` }); for (const q of [X, X + 40]) k.box(q, 0, 59.9, 2, 24.6, 1.8, metal);
  for (const x of [X + 1, X + 39]) for (const z of [62, 103]) k.box(x, 0, z, 2, 2.4, 2, C.ink);
  k.box(X + 0.4, 4.6, 61.6, 41.2, 3, 42, C.dsteel); k.box(X + 1, 7.6, 61.6, 40, SHEET - 7.8, 41.6, { t: null, all: C.side });
  relief(k, X - 1, mine);
  // 난간: 베개 옆으로 세운 손잡이
  for (const q of [X - 0.8, X + 41.4]) { for (const z of [69, 81]) k.box(q + 0.2, 5, z, 1, 12, 1, C.steel); k.box(q, 17, 68, 1.4, 1, 15, { t: `${s[4]}/plain`, all: `${s[2]}/plain` }); }
  k.box(X + 1.4, 2.2, 103.4, 39.2, FOOT - 2.2, 1.6, { f: footboard(mine ? '한여름' : ''), t: `${s[5]}/plain`, all: `${s[2]}/plain` }); for (const q of [X, X + 40]) k.box(q, 0.8, 103.3, 2, FOOT, 1.9, metal);
}
const cabinet = (k, x, fn) => { k.box(x, 0, 82, 17.4, CAB, 16, { f: drawer(2), t: C.cabTop, all: C.cab }); k.at(0, CAB, 0, fn); };
function walls(k) {
  const s = R.white;
  shell(k, { slab: ledge, floor: tiles, wall, base: R.wall[4], skirt: R.wall[1], holes: [[122, 194]], sill: [16, 48], under: R.floor[0], edge: `${R.floor[1]}/plain` });
  for (let i = 0; i < 4; i++) blink(k, 'rain', () => k.box(122, 16, 54.6, 72, 32, 0.05, { f: storm(i), all: null }, { glow: { f: 0.9 } }));
  k.part('spot:w_window', () => {
    k.box(119.6, 14.2, 55, 76.8, 1.8, 5.6, { t: `${s[5]}/plain`, all: `${s[3]}/plain` });
    for (const [x, w] of [[121, 2], [156.8, 2.4], [193, 2]]) k.box(x, 16, 56, w, 31, 1.4, `${s[4]}/plain`); k.box(121, 46.6, 56, 74, 1.8, 1.4, `${s[4]}/plain`); k.box(123, 31, 56.2, 70, 1, 0.8, `${s[3]}/plain`);
    at(k, 183, 58.2, 0, () => { k.cyl(0, 0, 0, 2.2, 3, 4, 10, `${R.wood[2]}/plain`, { top: `${R.wood[0]}/flat` }); fern(k, 0, 5, 0, [[-2.6, 0.6, 2, 0], [2.6, 0.4, 2, 0], [0, 1.6, 2.5, 1], [-1.4, 3.4, 1.8, 1], [1.7, 3, 1.7, 2]]); }, 16);
  });
  k.part('room', () => {
    k.box(112, 50, 57.4, 92, 1, 1.4, C.steel); for (const x of [113.4, 192.6]) k.box(x, 11, 58, 10, 39, 1.2, { f: curtain(x), all: `${R.wall[3]}/plain` });
    k.box(26, 30, 57, 48, 9, 1.4, { f: headPanel(true), all: C.side }, { glow: { f: 0.02 } }); k.box(38, 34.8, 58.4, 24, 2.6, 0.5, `${R.gold[2]}/flat`, { glow: 0.96 });
    k.box(222, 30, 57, 48, 9, 1.4, { f: headPanel(true), all: C.side }, { glow: { f: 0.02 } }); k.box(234, 34.8, 58.4, 24, 2.6, 0.5, `${R.gold[2]}/flat`, { glow: 0.96 });
    // 침대를 가리는 커튼: 반쯤 쳐 두었다
    for (const [x0, x1, x, w, n] of [[2, 77, 2.4, 23, 7], [218, 285, 270.6, 13.4, 4]]) { k.box(x0, 51, 57.6, x1 - x0, 0.8, 1, C.steel); k.box(x, 5, 58, w, 46, 1.4, { f: drape(x, n), all: `${R.wall[3]}/plain` }); }
    // 손 씻기 안내지, 세면대 위의 비누와 양치 컵
    k.box(78.4, 34, 57, 10.6, 15, 0.4, { f: wash, all: C.side }, { snap: true });
    k.cyl(94.4, 16.6, 61.6, 1, 1.2, 2.6, 7, `${R.beam[1]}/plain`, { top: `${R.beam[2]}/flat` }); k.rod([94.2, 18, 61.6], [93, 22.2, 61.2], 0.3, `${R.red[2]}/flat`); k.rod([94.6, 18, 61.6], [95.8, 22, 61.4], 0.3, `${R.teal[3]}/flat`); k.cyl(107.4, 16.6, 61.4, 1.3, 1.1, 3, 8, C.shell, { top: `${R.teal[2]}/flat` });
    // 창턱: 휴지 상자, 눕혀 둔 책
    k.box(126, 16, 56.8, 8, 3, 3.2, { f: `${R.rose[2]}/plain`, t: `${R.rose[3]}/plain`, all: `${R.rose[1]}/plain` }); k.box(128.6, 19, 57.6, 2.8, 1.8, 1.2, `${s[5]}/flat`);
    k.box(137.4, 16, 56.6, 8.6, 1.4, 3.4, { f: `${s[4]}/plain`, t: `${R.navy[1]}/plain`, all: `${R.navy[1]}/plain` }); k.box(138.2, 17.4, 56.8, 7.4, 1.3, 3, { f: `${s[4]}/plain`, t: `${R.gold[1]}/plain`, all: `${R.gold[0]}/plain` });
    // 사물함 위: 남는 담요 더미와 종이 상자
    for (const [y, c] of [[0, R.teal[2]], [2.4, s[4]], [4.8, R.teal[3]]]) k.box(203.4, 44.9 + y, 57.2, 9, 2.3, 5, `${c}/plain`); k.box(213, 44.9, 57.2, 7, 5.6, 5, { f: `${R.wood[3]}/plain`, t: `${R.wood[4]}/plain`, all: `${R.wood[2]}/plain` }); k.box(215.8, 44.9, 62.22, 1.4, 5.6, 0.1, `${R.wood[4]}/flat`);
    doorway(k, 286, 24, 42, door, { frame: `${s[3]}/plain`, glow: 0.25 }); k.box(286, 0, 57, 24, 42, 0.95, { f: door, all: null }, { glow: { f: 0.25 } });   // 걸레받이 앞에 한 겹 더 세워서 문짝이 바닥까지 온다
    k.box(290, 44.4, 57, 16, 7.4, 1, { f: exit, all: `${R.leaf[0]}/flat` }, { glow: { f: 0.9 }, snap: true });
    k.box(111, 20, 57, 2.4, 5.4, 1.8, C.shell); k.box(111.4, 19, 57.6, 1.4, 1, 1, `${R.teal[3]}/flat`);
    k.cyl(115, 0, 60.4, 2.4, 3, 6.6, 9, C.side, { top: C.ink });
    // 문 옆에 기대어 둔 젖은 우산
    at(k, 315.4, 58.6, 0, () => { k.at(0, 0, 0, { rz: 0.09 }, () => { k.cyl(0, 0.8, 0, 0.5, 1.9, 13, 7, `${R.navy[1]}/plain`, { top: `${R.navy[0]}/flat` }); k.box(-0.35, 13.8, -0.35, 0.7, 5, 0.7, `${R.wood[2]}/flat`); k.box(-0.35, 18.8, -0.35, 2.6, 0.8, 0.7, `${R.wood[2]}/flat`); }); });
  });
  k.part('decal:wet', () => { for (const [x, z, w, d] of [[314.2, 60.4, 1.4, 0.9], [316.4, 61.2, 0.9, 0.9], [313, 62, 0.8, 0.5]]) k.box(x, 0, z, w, 0.05, d, { t: `${R.floor[4]}/flat`, all: null }); });   // 우산 끝에서 떨어진 물방울
}

function left(k) {
  const s = R.white;
  k.part('room', () => {
    bed(k, 28, true);
    at(k, 18.5, 77, 0, () => {
      legs(k, 5, 5.6); k.box(-0.5, 0, -0.5, 1, 46, 1, C.steel); k.box(-3.6, 45.4, -0.4, 7.2, 0.9, 0.8, C.steel); for (const x of [-3.6, 2.8]) k.box(x, 43.8, -0.4, 0.8, 1.8, 0.8, C.steel);
      k.box(-5, 34.4, -0.7, 4.8, 9.2, 1.4, { f: bag, all: C.shell }); k.box(1, 21, -1.6, 5.8, 7.6, 3.2, C.shell); k.box(2, 24.6, 1.6, 3.8, 2.6, 0.1, `${R.beam[0]}/flat`, { glow: 0.7 }); k.box(2, 22.2, 1.6, 1, 1, 0.1, `${R.red[1]}/flat`);
    });
    k.rod([15.8, 34.4, 77], [16.6, 25, 77.6], 0.2, `${s[5]}/flat`); k.rod([16.6, 25, 77.6], [32, 15.6, 84], 0.2, `${s[5]}/flat`);
    cabinet(k, 74.6, () => {                                    // 내 자리: 컵 둘뿐
      k.cyl(77.6, 0, 87, 1.4, 1.2, 3.2, 8, C.shell, { top: `${R.beam[1]}/flat` });
      k.cyl(82.6, 0, 88.4, 0.9, 1.1, 1.3, 7, C.shell, { top: `${R.red[2]}/flat` });
    });
    // 침대 옆 산소통, 베개로 늘어진 호출 단추
    k.cyl(12, 0, 66, 2.6, 2.6, 17, 10, `${R.teal[2]}/plain`, { top: `${R.teal[3]}/flat` }); k.cyl(12, 17, 66, 1.2, 0.9, 2.4, 7, C.steel); k.box(11, 19.4, 65.4, 3.4, 1.2, 1.2, C.dsteel); k.cyl(12, 9, 66, 2.68, 2.68, 1, 10, `${s[4]}/flat`, { top: null });
    k.rod([68, 31, 58.6], [69.4, 20, 64], 0.22, `${s[5]}/flat`); k.rod([69.4, 20, 64], [66.4, 15.6, 73], 0.22, `${s[5]}/flat`); k.box(65.4, 15.2, 73, 1.8, 1, 3, C.shell); k.box(65.9, 16.2, 74, 0.9, 0.4, 0.9, `${R.red[2]}/flat`);
    for (const [x, z, r] of [[76.6, 107.6, 0.2], [80.4, 108.4, -0.1]]) at(k, x, z, r, () => { k.box(-1.2, 0, -2.6, 2.4, 0.6, 5.2, C.shell); k.box(-1.2, 0.6, -2.6, 2.4, 0.9, 2.4, `${R.teal[2]}/plain`); });
  });
  k.part('spot:w_monitor', () => at(k, 83, 69, 0, () => {
    legs(k, 4, 5.4); k.box(-0.6, 0, -0.6, 1.2, 19, 1.2, C.steel); k.box(-4, 13, -2.6, 8, 0.8, 5.2, C.steel);
    k.box(-7.2, 18.6, -2.8, 14.4, 11.8, 5, { f: `${s[1]}/plain`, t: `${s[4]}/plain`, all: `${s[2]}/plain` }); k.box(-6.4, 20, 2.2, 12.8, 9.6, 0.1, { f: ecg(-1), all: null }, { glow: { f: 0.9 } });
    k.rod([-7.2, 21, 1], [-11, 13, 5], 0.2, `${s[5]}/flat`);
  }));
  for (let i = 0; i < 4; i++) blink(k, 'pulse', () => at(k, 83, 69, 0, () => k.box(-6.4, 20, 2.34, 12.8, 9.6, 0.05, { f: ecg(i), all: null }, { glow: { f: 1 } })));
  // 충전선: 어댑터에서 나와 한 번 감겼다가 서랍장 모서리를 넘어 늘어지고, 끝에 단자가 달렸다
  k.part('spot:w_charger', () => {
    const cord = `${R.gold[1]}/flat`; const run = (pts) => { for (let i = 0; i < pts.length - 1; i++) k.rod(pts[i], pts[i + 1], 0.24, cord); }; const top = CAB + 0.3;
    k.box(86, CAB, 84, 3.6, 2, 3, { t: `${s[5]}/plain`, all: `${s[3]}/plain` });
    const loop = []; for (let i = 0; i <= 18; i++) { const t = -1.2 + (i / 18) * 7.6; loop.push([86.4 + Math.cos(t) * 2.9, top, 91.4 + Math.sin(t) * 2.7]); }
    run([[87.8, top, 87], ...loop, [89.7, top, 94], [89.9, top, 98.2]]);
    run([[89.9, top, 98.2], [90, 10.4, 98.2], [89.7, 8.2, 98.2], [89, 6.6, 98.2]]);
    k.box(88.1, 4, 98.1, 1.7, 2.8, 0.5, `${s[0]}/flat`); k.box(88.5, 2.8, 98.1, 0.9, 1.3, 0.4, `${s[4]}/flat`);
  });
  k.part('spot:w_hand', () => {
    k.box(93, 24, 57, 16, 22, 0.8, { f: mirror, all: C.dsteel }); k.box(91.6, 12, 57, 18.8, 4.6, 7, { t: basin, f: `${WHITE}/plain`, all: C.side }); k.box(99.4, 0, 57.4, 3.2, 12, 3, C.side);
    k.box(100.3, 16.6, 57.6, 1.4, 3, 1, C.steel); k.box(100.3, 19, 57.6, 1.4, 0.9, 3.4, C.steel);
  });
}

function right(k) {
  const s = R.white; const w = R.wood;
  k.part('spot:w_locker', () => { k.box(202, 0, 57, 19, 44, 6, { f: locker, t: `${R.floor[4]}/plain`, all: `${R.floor[1]}/plain` }); k.box(201.6, 44, 57, 19.8, 0.9, 6.4, `${R.floor[4]}/plain`); });
  k.part('room', () => {
    bed(k, 224, false);
    k.at(231, SHEET + 3.8, 95, { ry: -0.18 }, () => k.box(0, 0, -4, 13, 1.6, 8, { t: knit('shawl', R.teal[2], R.teal[3], R.gold[1]), all: `${R.teal[1]}/plain` }));   // 뜨다 만 목도리. 바늘 둘이 꽂혀 있고 실이 털실 뭉치로 이어진다
    k.at(0, SHEET + 5.4, 0, () => { k.rod([240.6, 0, 97.8], [250.6, 1.6, 91.4], 0.28, `${w[4]}/flat`); k.rod([241.6, 0.4, 94], [251.4, 1.8, 95.4], 0.28, `${w[4]}/flat`); k.rod([244, 0, 95], [253, 0, 97], 0.2, `${R.teal[3]}/flat`); k.ball(255, 1.2, 96, 2.9, 2.6, 2.6, R.teal[2], { seg: 10, rows: 7 }); k.ball(260, 0.8, 93, 2.4, 2.1, 2.2, R.gold[1], { seg: 10, rows: 7 }); for (const [x, y, c] of [[253.6, 2.6, R.teal[3]], [254.4, 1, R.teal[3]], [259, 1.6, R.gold[2]]]) k.box(x, y, 98.4 - (x > 257 ? 3 : 0), 2.6, 0.3, 0.3, `${c}/flat`); });
    // 할머니 서랍장: 과일 바구니, 포갠 반찬통, 컵. 살림이 넘친다
    cabinet(k, 270.6, () => {
      at(k, 276.4, 91.6, 0, () => {
        k.cyl(0, 0, 0, 3.8, 4.8, 3, 10, `${w[2]}/plain`, { top: `${w[1]}/flat` }); k.cyl(0, 2.6, 0, 5, 5, 0.8, 10, `${w[3]}/plain`, { top: null });
        for (const [x, z, y, c, r] of [[-2, -0.6, 2.6, R.gold[1], 2], [2, -1, 2.6, R.red[2], 2], [0, 1.4, 2.8, R.gold[1], 1.9], [0.2, -0.2, 5, R.gold[1], 1.7]]) k.ball(x, y + 0.8, z, r, r * 0.9, r, c, { seg: 9, rows: 7 });
      });
      for (const [y, c] of [[0, R.teal[3]], [2.6, R.rose[3]], [5.2, R.gold[2]]]) { k.box(281.8, y, 84.6, 5.4, 2, 5, `${s[5]}/plain`); k.box(281.5, y + 2, 84.3, 6, 0.7, 5.6, `${c}/plain`); }
      at(k, 284.4, 86.8, 0, () => { k.box(-3.8, 0, -1.4, 7.6, 4.8, 2.8, { f: speaker, t: `${w[3]}/plain`, all: `${w[1]}/plain` }); k.rod([2.8, 4.8, -0.6], [5.4, 11, -0.8], 0.22, `${s[4]}/flat`); }, 7.9);   // 반찬통 위에 올려 둔 라디오
      k.cyl(284, 0, 94, 1.5, 1.7, 2.8, 9, `${WARM[2]}/plain`, { top: `${w[1]}/flat` }); k.box(285.5, 0.7, 93.7, 1.2, 1.7, 0.6, `${WARM[2]}/plain`);   // 손잡이 컵
    });
    // 침대 난간에 널어 둔 수건, 침대 밑의 보따리와 털신
    k.box(256.6, FOOT, 103.2, 7, 0.5, 2.3, `${R.rose[3]}/plain`); k.box(256.6, 4.4, 105.02, 7, FOOT - 3.9, 0.5, { f: knit('towel', WHITE, R.rose[3], R.rose[2]), all: `${w[3]}/plain` });
    for (const [x, z, r] of [[272, 104.4, -0.2], [276, 105.2, 0.1]]) at(k, x, z, r, () => { k.box(-1.3, 0, -2.6, 2.6, 1.8, 5.2, `${R.rose[1]}/plain`); k.box(-1.3, 1.8, -0.4, 2.6, 0.6, 3, `${WARM[2]}/plain`); });
    at(k, 279, 70, 0, () => { k.cyl(0, 0, 0, 3.2, 3.2, 0.8, 9, C.dsteel); k.cyl(0, 0.8, 0, 0.9, 0.9, 6.4, 6, C.steel, { top: null }); k.cyl(0, 7.2, 0, 4.4, 4.4, 1.6, 12, `${R.teal[1]}/plain`, { top: `${R.teal[2]}/plain` }); });
    // 둥근 의자에 올려 둔 보따리, 벽에 기대 둔 목발 (발목을 다쳤다)
    at(k, 277, 70, 0, () => { k.ball(0, 3.2, 0, 5, 3.6, 4, R.rose[2], { seg: 10, rows: 8 }); k.box(-1, 6.2, -0.6, 2, 1.4, 1.6, `${R.rose[3]}/flat`); for (const q of [-1, 1]) k.at(q * 1.2, 6.8, 0.4, { rz: q * -0.9 }, () => k.box(-0.8, 0, -0.5, 1.6, 3.2, 1, `${R.rose[3]}/plain`)); }, 8.8);
    for (const q of [0, 4.4]) k.at(272.6 + q, 0, 61, { rz: -0.05 }, () => { k.box(-0.4, 0, 0, 0.8, 9, 0.8, C.ink); for (const e of [-1.5, 0.9]) k.box(e, 8, 0, 0.7, 23, 0.8, `${w[3]}/plain`); k.box(-1.7, 18, 0, 3.6, 0.9, 1, C.ink); k.box(-2.1, 31, -0.2, 4.4, 1.5, 1.3, `${R.navy[1]}/plain`); });
    // 낮은 탁자: 신문과 종이컵
    k.box(136, TABLE - 1.6, 112, 44, 1.6, 14, { t: table, all: `${w[2]}/plain` }); k.box(138.4, TABLE - 3.4, 113.4, 39.2, 1.8, 11.4, `${w[1]}/plain`); for (const x of [137.4, 177]) for (const z of [113, 123.4]) k.box(x, 0, z, 1.6, TABLE - 1.6, 1.6, `${w[1]}/plain`);
    k.at(0, TABLE, 0, () => { at(k, 144.6, 119, 0, () => k.box(-4, 0, -4, 8, 0.4, 8, { t: paper, all: `${s[2]}/flat` })); k.cyl(174, 0, 117.6, 1.2, 1.5, 3, 8, C.shell, { top: `${w[1]}/flat` });
      at(k, 143.4, 114.6, 0.1, () => { k.box(-4, 0, -1.6, 8, 0.7, 3.4, { t: `${R.rose[3]}/plain`, all: `${s[4]}/flat` }); k.box(-3.6, 0.7, -1.4, 7.6, 0.6, 3.2, { t: `${R.beam[1]}/plain`, all: `${s[4]}/flat` }); });                                      // 잡지 두 권
      for (const [x, z] of [[171, 121.8], [174, 122.4]]) k.ball(x, 1.2, z, 1.4, 1.2, 1.4, R.gold[1], { seg: 8, rows: 6 }); });                                  // 귤 둘
    wheelchair(k);
    // 보호자 간이침대: 베개와 개어 둔 담요
    k.box(238, 1.4, 146, 62, 4.4, 16, { t: seat, f: `${R.teal[1]}/plain`, all: `${R.teal[0]}/plain` }); for (const x of [240, 296]) for (const z of [148, 159]) k.box(x, 0, z, 2, 1.4, 2, C.ink);
pillow(k, 240.6, 5.8, 148.6, 13.4, 10);
    at(k, 288.6, 154, 0, () => { for (let i = 0; i < 3; i++) k.box(-7 + i * 0.3, i * 1.5, -4.8, 14 - i * 0.6, 1.4, 9.6, { t: knit(`b${i}`, R.rose[2], R.rose[3], w[4]), all: `${R.rose[i === 1 ? 3 : 2]}/plain` }); }, 5.8);
  });
  k.part('spot:w_food', () => k.at(0, TABLE, 0, () => {
    k.box(151, 0, 114.4, 16, 0.4, 10, { t: knit('cloth', WARM[2], R.rose[3], R.rose[2]), all: `${R.rose[2]}/flat` });
    k.cyl(156, 0.4, 119, 2.6, 2.6, 8, 12, `${R.red[1]}/plain`, { top: null }); k.cyl(156, 3.4, 119, 2.68, 2.68, 1.6, 12, `${w[4]}/flat`, { top: null }); k.cyl(156, 8.4, 119, 2.8, 2.3, 2, 12, `${s[3]}/plain`, { top: `${s[4]}/flat` });
    k.cyl(162.6, 0.4, 119, 3, 2.4, 2.2, 10, `${s[4]}/plain`, { top: `${w[4]}/flat` }); k.rod([163.8, 0.7, 122.6], [167, 0.7, 121], 0.3, `${s[3]}/flat`);
  }));
}
function wheelchair(k) {
  const n = R.navy; at(k, 31, 151, 0.45, () => {
    for (const q of [-1, 1]) { k.at(q * 6.4, 6, -1, { rz: Math.PI / 2 }, () => { k.cyl(0, -0.6, 0, 6.2, 6.2, 1.2, 16, C.ink, { top: `${R.white[2]}/flat` }); k.cyl(0, 0.62, 0, 4.9, 4.9, 0.1, 14, `${n[0]}/flat`); k.cyl(0, 0.74, 0, 1.4, 1.4, 0.2, 8, `${R.white[3]}/flat`); }); k.box(q * 5 - 0.6, 0, 5.4, 1.2, 2.8, 2.8, C.ink); k.box(q * 5.6 - 0.7, 10.6, -3.6, 1.4, 1, 7.8, `${R.white[1]}/plain`); k.box(q * 5.2 - 0.6, 17.4, -7, 1.2, 1.1, 3, C.ink); k.box(q * 3 - 1.8, 1.8, 6.4, 3.6, 0.7, 2.8, C.steel); }
    k.box(-5.2, 6.6, -4, 10.4, 1.4, 9.4, { t: `${n[1]}/plain`, all: `${n[0]}/plain` }); k.box(-4.4, 8, -2.8, 8.8, 1.4, 7, { t: `${R.teal[3]}/plain`, all: `${R.teal[2]}/plain` }); k.box(-4.2, 9.4, -2.6, 8.2, 1.2, 6.4, { t: `${R.white[4]}/plain`, all: `${R.white[2]}/plain` }); k.box(-5.2, 8, -5.2, 10.4, 10.2, 1.4, { t: `${R.floor[2]}/plain`, f: `${n[1]}/plain`, all: `${n[0]}/plain` });
  });
}

/** 화면 맨 앞: 걷어 낸 앞벽의 밑동에 붙은 것들 */
function front(k) {
  k.part('room', () => {
    rail(k, 0, 56); rail(k, 92, 150); rail(k, 190, 320); cart(k, 59); heater(k, 152, 36, [R.rose[3], R.rose[2], R.white[5]]);
    // 빨랫감을 담는 바구니
    k.box(8, 0, 177.4, 15, 5.6, 5.2, { f: knit('hamper', R.wood[3], R.wood[2], R.wood[4]), t: `${R.wood[1]}/flat`, all: `${R.wood[2]}/plain` }); k.cloth(12, 5, (u, v) => [8.4 + u * 14.4, 5.7 + Math.sin(u * 3.1) * 1.4 * Math.sin(v * 3.1) + Math.sin(u * 11) * 0.4, 177.6 + v * 5], (u) => (u < 0.45 ? R.white[4] : R.teal[3]));
  });
}
export function buildWard(k) { walls(k); left(k); right(k); front(k); }

export const LOOK = {
  name: '302호', yaw: 0, pitch: 38, ppu: 1.9, target: [160, 0, 87], walls: ['wallL', 'wallR'],
  toon: DUSK,
  hemi: ['#9fb0cc', '#343b56', 2.35], front: ['#a4b4d2', 0.5], fill: [0.46, 0.5, 0.6],
  lights: [
    // 비 오는 창에서 드는 푸른 빛. 창틀 모양대로 바닥 앞쪽까지 길게 깔린다
    { kind: 'sun', color: '#a9c6f2', power: 4.6, from: [-0.2, 0.37, -1], shadow: { size: 2048, soft: 1.2, by: ['window', 'ceiling', 'room', 'cast'] } },
    // 침대 머리맡 등 둘. 왼쪽(내 자리)이 더 밝다
    { kind: 'spot', color: '#ffcf8e', power: 520, pos: [50, 35, 61], aim: [50, 4, 88], angle: 0.95, blur: 0.9, decay: 1.45, shadow: { size: 1024, soft: 2 } },
    { kind: 'spot', color: '#ffc27c', power: 420, pos: [246, 35, 61], aim: [250, 4, 88], angle: 0.95, blur: 0.9, decay: 1.45, shadow: { size: 1024, soft: 2 } },
    { kind: 'point', color: '#5fe8a4', power: 34, pos: [83, 25, 80], reach: 44, decay: 1.3 },          // 심전도 화면
    { kind: 'point', color: '#58e8a8', power: 34, pos: [298, 46, 63], reach: 44, decay: 1.3 },         // 비상구 표지
    // 머리맡 등이 벽과 침대 둘레 바닥에 번진 빛
    { kind: 'point', color: '#ffc68a', power: 70, pos: [50, 45, 66], reach: 60, decay: 1.2 }, { kind: 'point', color: '#ffbd7c', power: 70, pos: [246, 45, 66], reach: 60, decay: 1.2 },
    { kind: 'point', color: '#ffc68a', power: 90, pos: [50, 36, 112], reach: 84, decay: 1.2 }, { kind: 'point', color: '#ffbd7c', power: 105, pos: [256, 36, 118], reach: 88, decay: 1.2 },
  ],
  palette: null,
  grade: DUSK_GRADE,
};
export const LIFE = { dust: [], rhythm: { rain: flip(4, 8), pulse: flip(4, 4) } };
