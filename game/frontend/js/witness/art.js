// 기억 수첩의 그림: 모은 것 하나마다 한 장 (208×132). 받아 둔 장면 그림에서 오려 내거나, 도트로 찍거나, 그 말을 한 사람의 얼굴을 쓴다.
// 아직 떠오르지 않은 기억이 새지 않게, 오려 낼 때는 그 물건만 보이는 자리를 고른다
import { BUST, artOf } from '../busts.js';
import { store } from '../api.js';

const W = 208; const H = 132;
const load = (() => { const c = {}; return (src) => (c[src] ||= (async () => { const im = new Image(); im.src = src; await im.decode(); return im; })()); })();
const C = { k: '#04060f', n: '#0f1736', N: '#1b2752', e: '#31427a', d: '#56639a', b: '#8ea8e2', B: '#cfd6e8', w: '#fffdf6', i: '#f1ede2', s: '#cfc7b4', g: '#a89f8d', G: '#7d8cb8', o: '#b9824a', O: '#7c5330', y: '#ffe9a8', Y: '#ffd95e', r: '#a8263f', v: '#24465a', V: '#5f93a5' };
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];

/** 장면 그림에서 오려 낼 자리 [그림, 왼쪽, 위] */
const CUT = { BRUISE: ['end_bruise', 168, 176], BUTTON: ['m5', 318, 60], SLEEVE: ['m5', 60, 200], RAIL: ['m1', 340, 170], CLOTHES: ['m2', 60, 180] };
/** 말로 들은 것: 누가 한 말인가 */
const SAID = { FIGHT: 'sunja', NWA: 'sunja', BREATH: 'doyun' };

// 도트 한 칸 = 그림 두 점. r(색, x, y, 가로, 세로)
const phone = (r, x, y) => { r('k', x - 17, y - 27, 34, 54); r('d', x - 17, y - 27, 1, 54); r('N', x - 15, y - 23, 30, 44); r('d', x - 4, y - 25, 8); };
const say = (r, x, y, w, mine) => { r(mine ? 'Y' : 'B', x, y, w, 5); r(mine ? 'O' : 'd', x + 2, y + 2, w - 5); };
const DRAW = {
  KEY(r) { for (const [c, o] of [['O', 1], ['o', 0]]) { r(c, 26, 22 + o, 16, 3); r(c, 26, 37 + o, 16, 3); r(c, 23, 25 + o, 3, 12); r(c, 42, 25 + o, 3, 12); r(c, 45, 29 + o, 36, 4); r(c, 68, 33 + o, 4, 7); r(c, 75, 33 + o, 4, 5); } r('y', 27, 22, 12); r('y', 46, 29, 32); r('i', 12, 40, 13, 17); r('s', 12, 56, 13); r('k', 17, 43, 3, 3); r('r', 14, 49, 9, 2); r('g', 14, 53, 7); r('G', 20, 36, 4, 5); },
  PATCH(r) { r('k', 24, 13, 58, 42); r('s', 22, 11, 58, 42); r('i', 22, 11, 58, 2); r('g', 22, 51, 58, 2); for (let y = 17; y < 50; y += 5) for (let x = 27 + (y % 2) * 2; x < 78; x += 5) r('g', x, y); r('w', 22, 11, 9, 3); r('w', 22, 11, 4, 7); r('v', 31, 22, 40, 20); r('s', 31, 22, 40, 20); r('g', 33, 31, 36); },
  HAIRTIE(r) { const ring = (x, y, c) => { for (let a = 0; a < 48; a++) { const t = (a / 48) * 6.283; r(c, Math.round(x + Math.cos(t) * 21 + (a % 2)), Math.round(y + Math.sin(t) * 14), 5, 5); } }; ring(50, 31, 'k'); ring(49, 29, 'r'); for (let a = 0; a < 16; a++) { const t = (a / 16) * 6.283; r('y', Math.round(50 + Math.cos(t) * 21), Math.round(30 + Math.sin(t) * 14), 1, 2); } },
  GATE(r) { r('k', 20, 5, 66, 58); r('i', 18, 3, 66, 58); r('w', 18, 3, 66); r('N', 22, 7, 30, 4); for (let j = 0; j < 7; j++) { r('d', 22, 16 + j * 6, 13, 2); r('g', 40, 16 + j * 6, 14, 2); r(j % 2 ? 'r' : 'e', 62, 16 + j * 6, 8, 2); r('s', 22, 19 + j * 6, 57); } },
  MSG(r) { phone(r, 52, 33); r('d', 43, 14, 18, 2); say(r, 50, 38, 15, true); r('G', 44, 41, 4); },
  FOUND(r) { for (let k = 0; k < 9; k++) r('v', (k * 23) % 100, 8 + ((k * 17) % 54), 9); phone(r, 52, 36); r('B', 37, 13, 30, 44); r('w', 39, 15, 10, 40); for (const [x, y] of [[44, 18], [46, 21], [48, 25], [47, 29], [51, 32], [55, 34], [58, 39], [52, 22], [56, 20]]) r('d', x, y, 2, 3); for (const [x, y] of [[31, 24], [74, 30], [70, 52], [33, 50]]) { r('V', x, y, 2); r('V', x, y + 1); } },
  RESTORE(r) { phone(r, 28, 33); for (let j = 0; j < 4; j++) say(r, 15, 14 + j * 8, 18 + ((j * 7) % 9), j === 3); r('i', 54, 6, 42, 54); r('w', 54, 6, 42); r('s', 54, 59, 42); for (let j = 0; j < 8; j++) { r('d', 58, 11 + j * 6, 9, 2); r(j === 3 ? 'r' : 'g', 70, 11 + j * 6, 12 + ((j * 5) % 11), 2); } },
  FOOT(r) {     // 왼쪽 둘은 물결무늬, 오른쪽 둘은 굵은 줄 셋
    const sole = (x, y, bars) => { r('v', x, y + 3, 14, 20); r('v', x + 2, y, 10, 3); r('v', x + 2, y + 23, 10, 5); if (bars) for (const k of [5, 11, 17]) r('k', x + 1, y + k, 12, 3); else for (let k = 0; k < 6; k++) for (let i = 0; i < 6; i++) r('k', x + 1 + i * 2, y + 4 + k * 3 + (i % 2), 2); };
    sole(10, 32, false); sole(29, 8, false); sole(60, 32, true); sole(80, 8, true);
  },
  SCREW(r) { r('k', 14, 12, 44, 48); r('B', 12, 10, 44, 48); r('b', 12, 10, 44, 10); r('r', 16, 13, 20, 4); r('G', 12, 57, 44); const screw = (x, y) => { r('k', x, y, 8, 3); r('w', x, y, 7, 2); r('k', x + 2, y, 3); r('d', x + 2, y + 3, 4, 13); r('w', x + 2, y + 3, 1, 13); for (let k = 0; k < 6; k++) r('k', x + 3, y + 4 + k * 2, 3); }; for (const x of [16, 26, 36, 46]) screw(x, 30); r('O', 66, 8, 9, 22); r('o', 66, 8, 4, 22); r('G', 69, 30, 3, 26); r('B', 69, 30, 1, 26); r('i', 80, 28, 18, 34); r('w', 80, 28, 18); for (let j = 0; j < 6; j++) r('g', 83, 33 + j * 4, 6 + ((j * 5) % 7)); },
};

function paint(id, g) {
  g.imageSmoothingEnabled = false;
  const r = (c, x, y, w = 1, h = 1) => { g.fillStyle = C[c]; g.fillRect(x * 2, y * 2, w * 2, h * 2); };
  for (let j = 0; j < H / 2; j++) for (let i = 0; i < W / 2; i++) r(['n', 'N', 'v'][Math.max(0, Math.min(2, (2 - Math.hypot((i - 52) / 46, (j - 33) / 30) * 1.7 + B4[(j & 3) * 4 + (i & 3)] / 16) | 0))], i, j);
  if (DRAW[id]) { DRAW[id](r); return; }
  if (CUT[id]) { const [src, x, y] = CUT[id]; load(`assets/witness/${src}.png`).then((im) => g.drawImage(im, x, y, W, H, 0, 0, W, H)).catch(() => {}); return; }
  if (SAID[id]) face(g, SAID[id], id === 'BREATH' ? 1 : 0);
}
function face(g, who, f = 0) { who = artOf(who); const [w] = BUST[who]; load(`assets/bust_${who}.png`).then((im) => g.drawImage(im, f * w, 0, w, H, (W - w) / 2, 6, w, H)).catch(() => {}); }

/** 그림 한 장. 캔버스는 볼 때마다 새로 만든다 (여러 군데에 동시에 걸 수 있게) */
export function picture(id) {
  const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d'); const m = store.state.clues.find((k) => k.id === id);
  if (m?.kind === 'memory') { g.imageSmoothingEnabled = false; load(`assets/witness/${m.art}.png`).then((im) => { const h = 360; const w = (h * W) / H; g.imageSmoothingEnabled = true; g.drawImage(im, (640 - w) / 2, 0, w, h, 0, 0, W, H); }).catch(() => {}); } else paint(id, g);
  return c;
}
/** 말한 사람의 얼굴 (작게). 증언 앞에 붙인다 */
export function head(who) {
  const size = 44;
  const c = document.createElement('canvas'); c.width = c.height = size; const g = c.getContext('2d'); g.imageSmoothingEnabled = false;
  load(`assets/spr_${artOf(who)}_fine.png`).then((im) => g.drawImage(im, 30 - size / 2, who === 'kid' ? 17 : 2, size, size, 0, 0, size, size)).catch(() => {}); return c;
}
