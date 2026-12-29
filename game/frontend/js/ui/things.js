// 증거 사진 속 물건. 이름에 든 흔한 낱말로 고른다 → 어느 사건에나 쓴다. 모르는 물건이면 null (그때는 현장 배경에서 오려 낸다, board_art.js)
// 도트 한 칸 = 사진 도트 두 점. 물건은 가운데(x) 바닥(y)에 놓이고, 뒤에는 플래시가 닿은 천과 눈금자가 깔린다
import { re } from '../i18n.js';
const C = { k: '#0a0e20', n: '#22315f', d: '#56639a', b: '#8ea8e2', B: '#cfd6e8', w: '#fffdf6', i: '#f1ede2', s: '#cfc7b4', g: '#a89f8d', G: '#7d8cb8', o: '#b9824a', O: '#7c5330', y: '#ffe9a8', r: '#a8263f' };
/** 다각형을 도트로 (번지는 가장자리 없이) */
const poly = (g, color, pts) => {
  const ys = pts.map((p) => p[1]); g.fillStyle = C[color];
  for (let y = Math.floor(Math.min(...ys)); y < Math.max(...ys); y++) { const at = y + 0.5; const xs = []; pts.forEach(([ax, ay], i) => { const [bx, by] = pts[(i + 1) % pts.length]; if ((ay <= at) !== (by <= at)) xs.push(ax + ((at - ay) / (by - ay)) * (bx - ax)); }); xs.sort((a, b) => a - b); for (let i = 0; i + 1 < xs.length; i += 2) { const a = Math.round(xs[i]); g.fillRect(a, y, Math.max(1, Math.round(xs[i + 1]) - a), 1); } }
};
const DRAW = {
  /** 유리 트로피. 깨졌으면 위가 부러지고 조각이 흩어진다 */
  trophy(g, r, x, y, broken) {
    r('k', x - 13, y - 7, 26, 7); r('n', x - 12, y - 6, 24, 5); r('d', x - 12, y - 6, 24); r('i', x - 6, y - 5, 12, 3); r('g', x - 4, y - 4, 8);
    const t = broken ? [[x - 8, y - 23], [x - 4, y - 19], [x - 1, y - 25], [x + 3, y - 18], [x + 7, y - 21]] : [[x - 7, y - 26], [x, y - 31], [x + 7, y - 26]];
    poly(g, 'b', [[x - 9, y - 7], ...t, [x + 9, y - 7]]); poly(g, 'B', [[x - 9, y - 7], t[0], t[1], [x - 3, y - 7]]); poly(g, 'G', [[x + 4, y - 7], broken ? t[3] : [x + 3, y - 28], t.at(-1), [x + 9, y - 7]]);
    r('w', x - 7, y - 18, 1, 9); r('w', x - 6, y - 12, 1, 4); r('d', x + 1, y - 16, 1, 8);
    if (broken) { poly(g, 'B', [[x + 15, y], [x + 18, y - 9], [x + 24, y]]); poly(g, 'b', [[x + 18, y - 9], [x + 24, y], [x + 20, y]]); poly(g, 'B', [[x - 25, y], [x - 20, y - 6], [x - 17, y]]); r('w', x + 17, y - 6, 1, 4); r('w', x - 21, y - 4); r('b', x + 27, y - 2, 2); r('B', x - 29, y - 1, 2); r('B', x - 15, y - 1); }
  },
  /** 복권·표: 번호가 찍힌 종이 */
  ticket(g, r, x, y) { r('k', x - 17, y - 25, 37, 25); r('i', x - 18, y - 26, 36, 25); r('w', x - 18, y - 26, 36); r('s', x - 18, y - 3, 36, 2); r('n', x - 15, y - 23, 17, 3); r('g', x + 5, y - 23, 10); r('g', x + 5, y - 21, 7); for (let j = 0; j < 3; j++) for (let k = 0; k < 6; k++) r((j * 5 + k * 3) % 4 === 1 ? 'r' : 'G', x - 15 + k * 5, y - 17 + j * 4, 3, 2); r('k', x + 15, y - 17, 1, 11); },
  phone(g, r, x, y) { r('k', x - 9, y - 30, 18, 30); r('d', x - 9, y - 30, 1, 30); r('n', x - 7, y - 26, 14, 21); r('b', x - 7, y - 26, 14, 8); r('B', x - 5, y - 23, 7); r('B', x - 5, y - 21, 4); r('w', x - 5, y - 15, 10, 2); r('G', x - 5, y - 11, 8); r('G', x - 5, y - 9, 6); r('d', x - 2, y - 3, 4); r('d', x - 2, y - 28, 4); },
  key(g, r, x, y) { for (const [c, o] of [['O', 1], ['o', 0]]) { r(c, x - 18, y - 19 + o, 11, 2); r(c, x - 18, y - 10 + o, 11, 2); r(c, x - 20, y - 17 + o, 2, 7); r(c, x - 7, y - 17 + o, 2, 7); r(c, x - 5, y - 15 + o, 25, 3); r(c, x + 11, y - 12 + o, 3, 5); r(c, x + 16, y - 12 + o, 3, 4); } r('y', x - 17, y - 19, 8); r('y', x - 4, y - 15, 22); },
  knife(g, r, x, y) { poly(g, 'B', [[x - 26, y - 11], [x - 18, y - 17], [x + 7, y - 17], [x + 7, y - 9], [x - 20, y - 9]]); poly(g, 'G', [[x - 26, y - 11], [x + 7, y - 12], [x + 7, y - 9], [x - 20, y - 9]]); r('w', x - 17, y - 17, 23); r('k', x + 7, y - 18, 3, 11); r('O', x + 10, y - 17, 17, 8); r('o', x + 10, y - 17, 17, 2); for (const k of [13, 18, 23]) r('y', x + k, y - 13); },
  cup(g, r, x, y) { r('k', x - 10, y - 22, 20, 22); r('i', x - 9, y - 21, 18, 20); r('w', x - 9, y - 21, 3, 20); r('s', x + 5, y - 21, 4, 20); r('O', x - 7, y - 20, 14, 2); r('k', x + 10, y - 17, 6, 2); r('k', x + 14, y - 15, 2, 7); r('k', x + 10, y - 8, 6, 2); r('n', x - 5, y - 13, 9, 5); },
};
const KNOWN = [['trophy', re('re.trophy')], ['ticket', re('re.ticket')], ['phone', re('re.phone')], ['knife', re('re.knife')], ['key', re('re.key')], ['cup', re('re.cup')]];
const B = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];

/** 이름에 맞는 물건 사진 (w×h 도트). 모르면 null */
export function thing(name, w, h) {
  const kind = KNOWN.find(([, re]) => re.test(name))?.[0]; if (!kind) return null; const x = w >> 1; const y = h - 5;
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); const r = (k, a, b, p = 1, q = 1) => { g.fillStyle = C[k]; g.fillRect(a, b, p, q); };
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const v = 2.6 - Math.hypot((i - x) / 26, (j - h * 0.55) / 20) * 1.5 + B[(j & 3) * 4 + (i & 3)] / 16; g.fillStyle = ['#0f1736', '#1b2752', '#2f3f78'][Math.max(0, Math.min(2, v | 0))]; g.fillRect(i, j, 1, 1); }
  for (let i = 3; i < w - 3; i++) r((i >> 2) % 2 ? 'i' : 'k', i, h - 3, 1, 2);
  g.fillStyle = 'rgba(4,6,15,.55)'; g.fillRect(x - 15, y - 1, 32, 2); DRAW[kind](g, r, x, y, re('re.broken').test(name)); return c;
}
