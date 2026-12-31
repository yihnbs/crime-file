import { BUST, FACE } from '../busts.js';
import { Cam2D, hold } from '../cam2d.js';
import { Fade } from '../lens.js';
import { settings } from '../settings.js';

export { BUST };
// 심문실 (형사 1인칭). 640×360 좌표로 그리고 1280×720 화면에 2배로 보여 준다.
// 천장 등 하나, 핀 조명 아래 용의자, 앞쪽에 형사의 책상. 표정은 bust_<id>.png 4프레임.

// design/art_v2/sprites_ai.py convert_bust 결과 크기 (assets/bust_meta.json 과 같다)
// 감정 → 표정 프레임 (0 보통, 1 불안, 2 식은땀, 3 화남·당황)

const W = 640;
const H = 360;
const TABLE_Y = 236;                     // 테이블 윗면 (용의자 가슴이 여기서 잘린다)
const LAMP = { x: 320, y: 22 };
const CLOCK = { x: 484, y: 62 };
const VP = [320, 128];                   // 소실점
const BACK = { l: 104, r: 536, t: 34, b: 208 };   // 뒷벽
// 다가가는 구도. 형사 1인칭이라 용의자가 말할 때는 얼굴로 몸을 기울이고, 형사가 말할 때는 물러나 앉는다. up: 책상에서 볼 곳까지
const SHOT = {
  talk: { zoom: 3, up: 104, at: [0.5, 0.38], ms: 320 },
  close: { zoom: 4, up: 112, at: [0.5, 0.45], ms: 260 },
};

// ---------------------------------------------------------------- 도트 붓 (캔버스에 네모만 찍는다. 번지는 선이 없다)
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const bay = (x, y) => (BAYER[(y & 3) * 4 + (x & 3)] + 0.5) / 16;
function pen(g) {
  const r = (c, x, y, w = 1, h = 1) => { g.fillStyle = c; g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); };
  const poly = (c, pts) => {
    const ys = pts.map((p) => p[1]);
    for (let y = Math.floor(Math.min(...ys)); y < Math.max(...ys); y++) {
      const at = y + 0.5; const xs = [];
      pts.forEach(([ax, ay], i) => { const [bx, by] = pts[(i + 1) % pts.length]; if ((ay <= at) !== (by <= at)) xs.push(ax + ((at - ay) / (by - ay)) * (bx - ax)); });
      xs.sort((a, b) => a - b);
      for (let i = 0; i + 1 < xs.length; i += 2) r(c, Math.round(xs[i]), y, Math.max(1, Math.round(xs[i + 1]) - Math.round(xs[i])), 1);
    }
  };
  const line = (c, x0, y0, x1, y1, t = 1) => { const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0), 1); for (let i = 0; i <= n; i++) r(c, x0 + ((x1 - x0) * i) / n, y0 + ((y1 - y0) * i) / n, t, t); };
  const oval = (c, cx, cy, rx, ry = rx) => { for (let y = -ry; y <= ry; y++) { const w = Math.round(rx * Math.sqrt(Math.max(0, 1 - (y / (ry + 0.4)) ** 2))); r(c, cx - w, cy + y, w * 2 + 1, 1); } };
  /** 도트를 성기게 뿌려 색을 섞는다. k = 덮는 정도 0~1 */
  const mist = (c, x, y, w, h, k) => { for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) if (bay(i, j) < k) r(c, i, j); };
  return { r, poly, line, oval, mist };
}
/** 늘 같은 얼룩이 나오는 난수 */
const seeded = (n) => () => { n = (n * 16807) % 2147483647; return n / 2147483647; };

/** 빛을 계단으로 입힌다: 점마다 밝기(light)를 곱하고, 계단 사이는 도트를 섞는다 */
function shadeDots(g, w, h, light, step = 0.11) {
  const img = g.getImageData(0, 0, w, h); const d = img.data;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y * w + x) * 4; if (!d[i + 3]) continue;
    const k = Math.floor(light(x, y) / step + bay(x, y)) * step;
    d[i] = Math.min(255, d[i] * k); d[i + 1] = Math.min(255, d[i + 1] * k); d[i + 2] = Math.min(255, d[i + 2] * k);
  }
  g.putImageData(img, 0, 0);
}

/** 뒷벽의 점 (x, y) 를 지나 앞으로 뻗은 모서리선이 화면의 x = X 에서 닿는 높이 */
const ray = (x, y, X) => VP[1] + ((y - VP[1]) * (X - VP[0])) / (x - VP[0]);

function paintRoom(g) {
  const p = pen(g); const rnd = seeded(77); const { l, r: rr, t, b } = BACK;
  // 천장
  p.r('#171a24', 0, 0, W, H);
  for (let x = l - 16; x <= rr + 16; x += 58) p.line('#11131b', x, t, VP[0] + (x - VP[0]) * 2.6, VP[1] + (t - VP[1]) * 2.6);
  p.r('#11131b', 0, 12, W, 1);
  // 바닥: 낡은 비닐 타일
  p.poly('#2b2a30', [[0, ray(l, b, 0)], [l, b], [rr, b], [W, ray(rr, b, W)], [W, H], [0, H]]);
  for (let x = l - 40; x <= rr + 40; x += 48) p.line('#1d1c22', x, b, VP[0] + (x - VP[0]) * 3, VP[1] + (b - VP[1]) * 3);
  for (const y of [b + 8, b + 20, b + 38, b + 66, b + 110]) p.r('#1d1c22', 0, y, W, 1);
  for (let i = 0; i < 500; i++) p.r(rnd() < 0.5 ? '#35333a' : '#222127', rnd() * W, b + rnd() * (H - b));
  // 옆벽: 콘크리트 블록. 가로 줄눈은 소실점으로, 세로 줄눈은 가까울수록 넓게
  for (const [cx, X, main, joint, hi] of [[l, 0, '#2a2f3d', '#1b1f2a', '#323848'], [rr, W, '#282c39', '#191d27', '#303544']]) {
    p.poly(main, [[X, ray(cx, t, X)], [cx, t], [cx, b], [X, ray(cx, b, X)]]);
    const dir = X ? 1 : -1; const cols = [cx, cx + dir * 26, cx + dir * 60, cx + dir * 104, X];
    const rows = 7;
    for (let j = 1; j < rows; j++) { const y = t + ((b - t) * j) / rows; p.line(joint, cx, y, X, ray(cx, y, X)); p.line(hi, cx, y + 1, X, ray(cx, y, X) + 1); }
    for (let j = 0; j < rows; j++) cols.slice(1, -1).forEach((x, i) => {
      if ((i + j) % 2) return; const y0 = ray(cx, t + ((b - t) * j) / rows, x); const y1 = ray(cx, t + ((b - t) * (j + 1)) / rows, x); p.line(joint, x, y0, x, y1);
    });
    // 천장·바닥 모서리와 걸레받이
    p.line('#0d0f15', cx, t, X, ray(cx, t, X), 2); p.poly('#15171f', [[X, ray(cx, b - 9, X)], [cx, b - 9], [cx, b], [X, ray(cx, b, X)]]); p.line('#3a4052', cx, b - 9, X, ray(cx, b - 9, X));
  }
  // 뒷벽: 칠한 블록
  p.r('#343a4b', l, t, rr - l, b - t);
  for (let j = 0, y = t; y < b - 10; j++, y += 24) {
    p.r('#2a2f3e', l, y, rr - l, 1); p.r('#3b4255', l, y + 1, rr - l, 1);
    for (let x = l + (j % 2 ? 30 : 6); x < rr; x += 56) { p.r('#2a2f3e', x, y + 1, 1, 23); p.r('#394053', x + 1, y + 2, 1, 22); }
  }
  for (let i = 0; i < 900; i++) p.r(['#2f3545', '#3a4154', '#313748'][(rnd() * 3) | 0], l + rnd() * (rr - l), t + rnd() * (b - t), rnd() < 0.2 ? 2 : 1, 1);
  // 얼룩: 천장에서 흘러내린 물 자국, 바닥 쪽의 때
  for (const [x, y, len, w] of [[212, t, 44, 9], [428, t, 70, 6], [116, 164, 34, 14], [404, t, 26, 4]]) {
    for (let j = 0; j < len; j++) { const ww = Math.max(1, Math.round(w * (1 - j / len) + rnd() * 2)); p.mist('#282d39', Math.round(x - ww / 2 + Math.sin(j / 7) * 2), y + j, ww, 1, 0.55); }
    p.r('#2a2f3b', x, y + len, 1, 7);
  }
  for (const [x, y, rx, ry] of [[200, 188, 22, 9], [452, 46, 26, 7], [528, 180, 12, 16], [136, 186, 16, 8]]) for (let j = -ry; j <= ry; j++) for (let i = -rx; i <= rx; i++) { const d = (i / rx) ** 2 + (j / ry) ** 2; if (d < 1 && bay(x + i, y + j) < 0.6 * (1 - d)) p.r('#262a35', x + i, y + j); }
  // 금 간 자리
  let cx0 = 426; let cy0 = b - 12; for (let i = 0; i < 30; i++) { p.r('#1f2330', cx0, cy0); cy0 -= 1; cx0 += rnd() < 0.3 ? -1 : rnd() < 0.15 ? 1 : 0; }
  // 모서리: 천장, 걸레받이, 두 귀퉁이
  p.r('#0d0f15', l, t - 1, rr - l, 2); p.r('#222634', l, t + 1, rr - l, 3);
  p.r('#171a23', l, b - 9, rr - l, 9); p.r('#434a5e', l, b - 9, rr - l, 1); p.r('#0b0c11', l, b - 1, rr - l, 2);
  p.r('#171a24', l - 1, t, 2, b - t); p.r('#171a24', rr - 1, t, 2, b - t); p.r('#3a4154', l + 1, t + 4, 1, b - t - 13);

  mirror(p, 114, 82, 92, 78);
  door(p, 446, 80, 70, b - 80);
  // 환풍구
  p.r('#12141b', 146, 44, 50, 22); p.r('#4a5164', 146, 44, 50, 1); p.r('#353b4b', 147, 45, 48, 20);
  for (let y = 48; y < 63; y += 4) { p.r('#0b0c11', 150, y, 42, 2); p.r('#4a5164', 150, y + 2, 42, 1); }
  for (const [x, y] of [[148, 46], [193, 46], [148, 63], [193, 63]]) p.r('#7a8296', x, y);
  p.mist('#262a35', 152, 66, 36, 8, 0.4);
  // CCTV: 왼쪽 위 귀퉁이에서 내려다본다
  p.r('#0d0f15', 106, 36, 10, 6); p.line('#565d72', 111, 41, 118, 46, 3);
  p.poly('#737b90', [[114, 43], [134, 50], [130, 60], [111, 52]]); p.line('#a3aabd', 115, 43, 133, 50); p.line('#474d60', 112, 52, 129, 59, 2);
  p.oval('#171a23', 131, 55, 4, 5); p.oval('#05060a', 131, 55, 2, 3); p.r('#7f93b8', 130, 53);
  p.line('#0d0f15', 108, 40, 108, 74); p.line('#0d0f15', 108, 74, 104, 78);
  // 오른쪽 옆벽: 분전함과 배관
  p.poly('#3a4051', [[570, 92], [596, 82], [596, 136], [570, 130]]); p.line('#545b70', 570, 92, 596, 82); p.line('#151822', 596, 82, 596, 136, 2); p.line('#151822', 570, 130, 596, 136); p.r('#12141b', 576, 108, 2, 8); p.poly('#c9a54a', [[583, 98], [589, 108], [578, 109]]); p.r('#1a1a20', 583, 102, 1, 4);
  p.line('#454c60', 583, 84, 578, 8, 3); p.line('#1b1e29', 586, 83, 581, 8); p.line('#454c60', 583, 136, 588, 226, 3);
  // 왼쪽 옆벽: 인터폰
  p.poly('#373d4e', [[48, 108], [70, 112], [70, 146], [48, 150]]); p.line('#545b70', 48, 108, 70, 112); for (let y = 116; y < 132; y += 4) p.line('#151822', 52, y - 1, 66, y + 1); p.r('#8a3d42', 58, 138, 3, 3); p.line('#0d0f15', 58, 108, 56, 26);

  // 벽 시계 (바늘은 씬에서 그린다)
  p.oval('#1a1d27', CLOCK.x + 2, CLOCK.y + 2, 14); p.oval('#555c70', CLOCK.x, CLOCK.y, 14); p.oval('#828a9e', CLOCK.x - 1, CLOCK.y - 1, 12); p.oval('#c9ccd4', CLOCK.x, CLOCK.y, 11);
  for (let i = 0; i < 12; i++) { const a = (i / 12) * Math.PI * 2; p.r(i % 3 ? '#8a8f9e' : '#2a2836', CLOCK.x + Math.sin(a) * 9, CLOCK.y - Math.cos(a) * 9); }

  // 천장에서 내려온 등: 전선, 갓, 테두리
  for (let y = 0; y < LAMP.y - 11; y++) p.r('#07080c', LAMP.x - 1 + Math.round(Math.sin(y / 3) * 0.6), y, 2, 1);
  p.r('#4a5062', LAMP.x - 4, LAMP.y - 13, 8, 4);
  p.poly('#262b3a', [[LAMP.x - 8, LAMP.y - 10], [LAMP.x + 8, LAMP.y - 10], [LAMP.x + 27, LAMP.y + 4], [LAMP.x - 27, LAMP.y + 4]]);
  p.line('#545c73', LAMP.x - 8, LAMP.y - 10, LAMP.x - 26, LAMP.y + 3); p.r('#3d4357', LAMP.x - 8, LAMP.y - 10, 16, 1);
  p.r('#6a7188', LAMP.x - 27, LAMP.y + 3, 54, 2); p.r('#c9b27a', LAMP.x - 22, LAMP.y + 5, 44, 1);
}

/** 매직미러: 두꺼운 철 테두리 안의 검은 유리. 이쪽 방의 등과 용의자의 뒷모습이 흐리게 비친다 */
function mirror(p, x, y, w, h) {
  p.r('#141720', x - 6, y - 6, w + 12, h + 12); p.r('#5a6278', x - 6, y - 6, w + 12, 2); p.r('#474e62', x - 6, y - 4, 2, h + 8); p.r('#3a4052', x - 4, y - 4, w + 8, h + 8); p.r('#0a0c12', x - 2, y - 2, w + 4, h + 4);
  p.r('#141b2b', x, y, w, h);
  p.mist('#1a2336', x, y, w, h >> 1, 0.5); p.mist('#0f1522', x, y + h - 22, w, 22, 0.6);
  // 비친 것: 맞은편 벽 모서리, 등, 뒤통수와 어깨
  p.r('#222c42', x, y + h - 26, w, 1); p.r('#1e2739', x + 18, y, 1, h - 26);
  p.r('#2b364f', x + 60, y, 1, 14); p.poly('#2b364f', [[x + 56, y + 14], [x + 65, y + 14], [x + 72, y + 19], [x + 49, y + 19]]); p.r('#8f97a8', x + 57, y + 19, 7, 1); p.mist('#263149', x + 46, y + 20, 30, 12, 0.35);
  p.oval('#222b40', x + 62, y + 46, 11, 13); p.poly('#222b40', [[x + 40, y + h], [x + 46, y + 64], [x + 56, y + 58], [x + 68, y + 58], [x + 80, y + 64], [x + 86, y + h]]); p.r('#34415e', x + 54, y + 36, 14, 1); p.r('#34415e', x + 72, y + 40, 1, 9);
  // 유리에 걸친 빗면 광
  for (const [dx, ww, k] of [[8, 7, 0.45], [20, 2, 0.5]]) for (let j = 0; j < h; j++) p.mist('#3a486a', Math.round(x + dx + (h - j) * 0.42), y + j, ww, 1, k);
  p.r('#7d88a4', x - 6, y + h + 6, w + 12, 2); p.r('#20232f', x - 4, y + h + 8, w + 8, 4);    // 아래 턱
}

/** 철문: 문틀, 눌러 찍은 판, 철망 낀 작은 창, 손잡이, 배식구, 경첩 */
function door(p, x, y, w, h) {
  p.r('#12141c', x - 7, y - 7, w + 14, h + 7); p.r('#565e74', x - 7, y - 7, w + 14, 2); p.r('#454c60', x - 7, y - 5, 2, h + 5); p.r('#353b4c', x - 5, y - 5, w + 10, h + 5); p.r('#090a0f', x - 1, y - 1, w + 2, h + 1);
  p.r('#414a5c', x, y, w, h); p.r('#525c70', x, y, w, 1); p.r('#505a6e', x, y, 1, h); p.r('#2b3140', x + w - 2, y, 2, h);
  for (const [py, ph] of [[46, 36], [88, 30]]) { p.r('#2d3342', x + 9, y + py, w - 18, ph); p.r('#566074', x + 10, y + py + ph - 1, w - 19, 1); p.r('#3c4455', x + 11, y + py + 2, w - 22, ph - 4); }
  // 작은 창
  p.r('#1a1d27', x + 20, y + 10, 30, 26); p.r('#596276', x + 20, y + 35, 30, 1); p.r('#0b101c', x + 23, y + 13, 24, 20);
  p.mist('#1c2944', x + 23, y + 13, 24, 9, 0.5); for (let i = -20; i < 24; i += 7) for (let j = 0; j < 20; j++) { for (const dx of [i + j, i + 20 - j]) if (dx >= 0 && dx < 24) p.r('#26304a', x + 23 + dx, y + 13 + j); }
  p.line('#6f7fa6', x + 25, y + 27, x + 33, y + 15);
  // 손잡이와 자물쇠
  p.r('#1c1f2a', x + 5, y + 76, 8, 20); p.r('#98a0b4', x + 7, y + 80, 4, 4); p.r('#d5d9e4', x + 7, y + 80, 2, 1); p.r('#aab1c4', x + 9, y + 81, 12, 2); p.r('#5a6175', x + 9, y + 83, 12, 1); p.oval('#0a0b10', x + 9, y + 91, 1, 2);
  // 배식구, 경첩, 리벳, 긁힌 자국
  p.r('#1c1f2a', x + 24, y + 90, 22, 5); p.r('#6b7489', x + 24, y + 95, 22, 1);
  for (const hy of [14, 62, 108]) { p.r('#1c1f2a', x + w - 4, y + hy, 6, 12); p.r('#7a8298', x + w - 3, y + hy + 1, 2, 10); }
  for (let i = 0; i < 6; i++) { p.r('#687186', x + 4 + i * 12, y + 4); p.r('#687186', x + 4 + i * 12, y + h - 6); }
  p.line('#566074', x + 16, y + 118, x + 27, y + 114); p.line('#566074', x + 40, y + 120, x + 52, y + 121); p.mist('#2b3140', x, y + h - 8, w, 8, 0.45);
}

function paintChair(g) {
  const p = pen(g); const L = 226; const R = 414; const top = 106;
  for (const x of [L, R - 9]) { p.r('#0c0d13', x - 1, top + 5, 11, TABLE_Y - top + 10); p.r('#4b5266', x, top + 6, 9, TABLE_Y - top + 9); p.r('#747d94', x + 2, top + 6, 2, TABLE_Y - top + 9); p.r('#2c3140', x + 6, top + 6, 3, TABLE_Y - top + 9); }
  p.poly('#0c0d13', [[L + 3, top - 1], [R - 3, top - 1], [R + 1, top + 4], [R + 1, top + 22], [L - 1, top + 22], [L - 1, top + 4]]);
  p.poly('#4b5266', [[L + 4, top], [R - 4, top], [R, top + 4], [R, top + 21], [L, top + 21], [L, top + 4]]); p.r('#8a93aa', L + 5, top + 1, R - L - 10, 2); p.r('#30364a', L, top + 17, R - L, 4);
  for (const y of [top + 62]) { p.r('#0c0d13', L + 8, y - 1, R - L - 16, 14); p.r('#3b4153', L + 8, y, R - L - 16, 12); p.r('#5f677d', L + 8, y, R - L - 16, 2); }
  for (const x of [L + 4, R - 6]) for (const y of [top + 9, top + 67]) { p.r('#a4acc0', x, y, 2, 2); p.r('#151822', x, y + 2, 2, 1); }
}

/** 책상 앞뒤 모서리: 뒤 (50~590, TABLE_Y), 앞 (20~620, EDGE) */
const EDGE = 306;
function paintTable(g) {
  const p = pen(g); const rnd = seeded(31);
  // 책상 밑 그늘과 다리
  p.mist('#07070b', 0, EDGE + 6, W, H - EDGE - 6, 0.72);
  for (const x of [46, 578]) { p.r('#0b0c11', x - 1, EDGE, 18, H - EDGE); p.r('#3a4052', x, EDGE, 16, H - EDGE); p.r('#596177', x + 2, EDGE, 3, H - EDGE); p.r('#222634', x + 11, EDGE, 5, H - EDGE); }
  // 윗판
  p.poly('#4a505f', [[52, TABLE_Y], [W - 52, TABLE_Y], [W - 20, EDGE], [20, EDGE]]);
  for (let y = TABLE_Y + 2; y < EDGE; y += 2) for (let i = 0; i < 26; i++) { const half = 268 + ((y - TABLE_Y) / (EDGE - TABLE_Y)) * 32; p.r(rnd() < 0.5 ? '#525968' : '#434957', 320 - half + rnd() * half * 2 - 4, y, 3 + rnd() * 9, 1); }
  // 긁힌 자국
  for (const [x, y, x1, y1] of [[96, 281, 132, 270], [104, 284, 122, 279], [236, 291, 300, 297], [372, 250, 394, 262], [380, 248, 404, 255], [470, 283, 540, 276], [300, 242, 322, 241], [180, 296, 196, 288]]) { p.line('#737b8c', x, y, x1, y1); p.line('#30353f', x, y + 1, x1, y1 + 1); }
  // 컵이 남긴 자국
  for (let a = 0; a < 46; a++) { const t = (a / 52) * Math.PI * 2; p.r('#3a332f', 390 + Math.cos(t) * 11, 286 + Math.sin(t) * 4); }
  // 뒤 모서리, 옆 모서리, 앞 모서리의 두께
  p.r('#8c95a9', 52, TABLE_Y, W - 104, 1); p.r('#646c7e', 52, TABLE_Y + 1, W - 104, 2);
  p.line('#7b8498', 52, TABLE_Y, 20, EDGE, 2); p.line('#20242e', W - 53, TABLE_Y, W - 21, EDGE, 2);
  p.r('#aab3c6', 20, EDGE, W - 40, 2); p.r('#596175', 20, EDGE + 2, W - 40, 8); p.r('#3b4151', 20, EDGE + 7, W - 40, 3); p.r('#090a0e', 20, EDGE + 10, W - 40, 3);
  for (let x = 32; x < W - 24; x += 48) { p.r('#c2c9da', x, EDGE + 4, 2, 2); p.r('#242834', x, EDGE + 6, 2, 1); }

  const shadow = (pts) => { const xs = pts.map((v) => v[0]); const ys = pts.map((v) => v[1]); const c = document.createElement('canvas'); c.width = W; c.height = H; const q = c.getContext('2d'); pen(q).poly('#000', pts); const d = q.getImageData(0, 0, W, H).data; for (let y = Math.min(...ys); y < Math.max(...ys); y++) for (let x = Math.min(...xs); x < Math.max(...xs); x++) if (d[(y * W + x) * 4 + 3] && bay(x, y) < 0.66) p.r('#171a22', x, y); };
  // 서류철
  shadow([[150, 248], [240, 248], [246, 277], [146, 277]]);
  p.poly('#8c6c3c', [[147, 245], [170, 245], [175, 241], [196, 241], [200, 245], [236, 245], [242, 272], [142, 272]]);
  p.poly('#e8e0cc', [[152, 246], [232, 245], [236, 268], [148, 269]]); p.line('#b9b09c', 152, 247, 231, 246); p.line('#b9b09c', 151, 250, 232, 249);
  p.poly('#c29b5c', [[145, 250], [238, 249], [242, 272], [142, 272]]); p.line('#e0bd7e', 145, 250, 237, 249); p.r('#9b7a44', 142, 272, 101, 3); p.r('#b23a34', 214, 253, 18, 7); p.r('#e8897c', 214, 253, 18, 1);
  p.line('#8c6c3c', 156, 266, 190, 265); p.line('#d9dde8', 160, 243, 160, 253); p.line('#d9dde8', 163, 243, 163, 253); p.r('#d9dde8', 160, 242, 4, 1);
  // 사진: 비스듬히 놓였다. 밤의 건물
  shadow([[266, 251], [308, 248], [312, 275], [270, 279]]);
  p.poly('#e9e7e0', [[262, 248], [304, 245], [308, 271], [266, 275]]); p.poly('#2f3a55', [[266, 251], [301, 249], [304, 266], [269, 269]]);
  p.poly('#141a2b', [[272, 268], [272, 257], [281, 256], [281, 260], [288, 259], [287, 253], [297, 252], [299, 267]]); for (const [x, y] of [[275, 260], [278, 263], [290, 256], [294, 260], [291, 263]]) p.r('#e9c46a', x, y, 2, 1);
  p.line('#a8a69e', 266, 275, 308, 271);
  // 녹음기: 윗면과 앞면, 릴 창, 스피커, 단추
  shadow([[410, 250], [472, 250], [478, 276], [412, 276]]);
  p.poly('#4a4f5e', [[410, 243], [464, 243], [468, 260], [406, 260]]); p.r('#7b8397', 410, 243, 54, 1); p.r('#242734', 406, 260, 62, 11); p.r('#5b6275', 406, 260, 62, 1); p.r('#0c0d12', 406, 271, 62, 2);
  p.r('#11131a', 413, 247, 30, 10); for (const x of [420, 436]) { p.oval('#8a90a2', x, 251, 4, 3); p.oval('#2a2d3a', x, 251, 2, 1); p.r('#d5d9e4', x, 251); } p.line('#6b4a3a', 424, 254, 432, 254);
  for (let x = 447; x < 463; x += 3) p.r('#161821', x, 248, 1, 9);
  for (let i = 0; i < 4; i++) { p.r(i === 0 ? '#b8434a' : '#9aa1b4', 411 + i * 9, 263, 7, 4); p.r('#12141b', 411 + i * 9, 267, 7, 1); }
  // 마이크 선
  p.line('#101117', 406, 266, 392, 268); p.line('#101117', 392, 268, 380, 260); p.line('#101117', 380, 260, 376, 250);
  p.oval('#101117', 374, 252, 8, 3); p.r('#3a3f4e', 369, 250, 11, 2); p.r('#101117', 373, 244, 2, 7); p.oval('#2a2e3a', 374, 242, 4, 3); p.r('#7b8397', 372, 240, 3, 1);
  // 종이컵: 아래가 좁고, 말린 테두리와 골판 띠
  shadow([[500, 268], [530, 265], [534, 273], [504, 276]]);
  p.poly('#e4dccb', [[492, 241], [520, 241], [516, 273], [496, 273]]); p.poly('#c4baa6', [[512, 242], [520, 241], [516, 273], [510, 273]]); p.poly('#f6f1e4', [[495, 244], [498, 244], [500, 271], [498, 271]]);
  p.poly('#9a6b48', [[494, 251], [519, 251], [517, 263], [496, 263]]); p.poly('#7c5234', [[512, 251], [519, 251], [517, 263], [510, 263]]);
  p.oval('#f6f1e4', 506, 241, 15, 4); p.oval('#8a8272', 506, 241, 12, 3); p.oval('#3b2418', 506, 242, 11, 2); p.r('#8a6244', 500, 241, 5, 1);
  p.oval('#cfc7b4', 506, 273, 10, 1);
}

/** 형사가 꺼내 놓은 캔커피 n개 */
function paintCans(p, n) {
  for (let i = 0; i < n; i++) {
    const x = 334 + (i % 4) * 18 + (i > 3 ? 9 : 0); const y = 240 + (i % 2) * 5 + (i > 3 ? 12 : 0);
    p.mist('#171a22', x + 3, y + 23, 17, 4, 0.66);
    p.r('#5a3420', x, y + 1, 13, 23); p.r('#7a4a2a', x + 1, y + 1, 9, 23); p.r('#b8825a', x + 3, y + 1, 2, 23);
    p.r('#e9dcc0', x, y + 8, 13, 8); p.r('#c9b994', x + 10, y + 8, 3, 8); p.oval('#7a4a2a', x + 6, y + 12, 2, 2);
    p.r('#8a90a4', x + 1, y - 1, 11, 2); p.r('#d5d9e4', x + 2, y - 2, 9, 2); p.r('#6b7186', x + 5, y - 2, 4, 1); p.r('#8a90a4', x + 1, y + 24, 11, 1);
  }
}

/** 등에서 퍼지는 빛줄기와 바닥·책상의 빛 웅덩이: 더하기로 얹는 도트 알갱이. 계단식 */
function paintCone(g) {
  const img = g.createImageData(W, H); const d = img.data; const top = LAMP.y + 6;
  for (let y = top; y < TABLE_Y; y++) for (let x = 0; x < W; x++) {
    const k = (y - top) / (TABLE_Y - top); const u = Math.abs(x - LAMP.x) / (22 + k * 172); if (u >= 1) continue;
    const v = Math.min(1, (1 - u) * 2.2) * (1 - k * 0.7);
    const a = Math.floor(v * 4 + bay(x, y)) * 0.028; if (!a) continue;
    d.set([255, 232, 180, Math.round(a * 255)], (y * W + x) * 4);
  }
  g.putImageData(img, 0, 0);
}
function paintPool(g) {
  const img = g.createImageData(W, H); const d = img.data;
  for (let y = TABLE_Y; y < EDGE; y++) for (let x = 0; x < W; x++) {
    const v = 1 - Math.hypot((x - 320) / 200, (y - 254) / 46); if (v <= 0) continue;
    const a = Math.floor(v * 3.4 + bay(x, y)) * 0.05; if (!a) continue;
    d.set([255, 232, 180, Math.round(a * 255)], (y * W + x) * 4);
  }
  g.putImageData(img, 0, 0);
}
/** 가장자리 어둠: 얼굴에서 멀수록 한 계단씩 */
function paintVignette(g) {
  const img = g.createImageData(W, H); const d = img.data;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const v = Math.max(0, Math.hypot((x - 320) / 320, (y - 158) / 300) - 0.45);
    const a = Math.min(0.82, Math.floor(v * 6 + bay(x, y)) * 0.15); if (!a) continue;
    d.set([2, 2, 7, Math.round(a * 255)], (y * W + x) * 4);
  }
  g.putImageData(img, 0, 0);
}
/** 벽·바닥의 밝기: 등 아래가 가장 밝고 멀수록 어둡다 */
const roomLight = (x, y) => {
  const wall = Math.max(0, 1 - Math.hypot((x - 320) / 250, (y - 96) / 175));
  const floor = y > BACK.b ? Math.max(0, 1 - Math.hypot((x - 320) / 260, (y - 232) / 70)) : 0;
  return 0.5 + 0.72 * wall + 0.5 * floor - (y < BACK.t ? 0.14 : 0);
};

export default class InterroScene extends Phaser.Scene {
  constructor() { super('interro'); }

  init(data) { this.npc = data.npc; this.desk = data.desk ?? {}; }

  preload() {
    const [fw, fh] = BUST[this.npc];
    this.load.spritesheet(`bust_${this.npc}`, `assets/bust_${this.npc}.png`, { frameWidth: fw, frameHeight: fh });
  }

  create() {
    this.cam = new Cam2D(this.cameras.main, 2, [W, H]); this.dark = new Fade(); hold(this, false);
    this.cameras.main.setBackgroundColor('#07070d');
    this.room();
    this.stamp('it_chair', paintChair, 5);
    this.suspect = this.add.sprite(W / 2, TABLE_Y + 4, `bust_${this.npc}`, 0).setOrigin(0.5, 1).setDepth(10);
    this.lamp();
    this.table();
    this.stamp('it_vignette', paintVignette, 50);
    // 모순 조명: 벽과 의자, 책상이 꺼지고 얼굴만 남는다
    this.shades = [this.add.rectangle(W / 2, H / 2, W, H, 0x020207).setDepth(6), this.add.rectangle(W / 2, (TABLE_Y + H) / 2, W, H - TABLE_Y, 0x020207).setDepth(40)].map((r) => r.setAlpha(0));
    // 숨쉬기: 2초마다 1px
    this.time.addEvent({ delay: 1100, loop: true, callback: () => { this.suspect.y = TABLE_Y + 4 + (this.suspect.y === TABLE_Y + 4 ? 1 : 0); } });
  }

  // ---------------------------------------------------------------- 방
  /** 코드로 찍은 도트 그림 한 장(640×360). 한 번 찍어 두고 다음 심문에도 쓴다 */
  stamp(key, paint, depth) {
    if (!this.textures.exists(key)) { const t = this.textures.createCanvas(key, W, H); paint(t.getContext()); t.refresh(); }
    return this.add.image(0, 0, key).setOrigin(0).setDepth(depth);
  }

  room() {
    this.stamp('it_room', (g) => { paintRoom(g); shadeDots(g, W, H, roomLight); }, 0);
    // 거울 뒤에서 누가 보고 있을지도: 아주 가끔 깜빡이는 빨간 점
    const eye = this.add.rectangle(194, 92, 2, 2, 0xff4444).setDepth(1).setAlpha(0);
    this.time.addEvent({ delay: 7000, loop: true, callback: () => this.tweens.add({ targets: eye, alpha: 0.6, yoyo: true, duration: 300 }) });
    // 녹화 중인 CCTV
    const cctv = this.add.rectangle(122, 50, 2, 2, 0xff4040).setDepth(1);
    this.time.addEvent({ delay: 900, loop: true, callback: () => cctv.setVisible(!cctv.visible) });
    // 시계 바늘: 그때그때의 시각
    const g = this.add.graphics().setDepth(1); const [hh, mm] = this.desk.clock ?? [3, 0];
    const hand = (turn, len, c) => { const a = turn * Math.PI * 2; g.fillStyle(c); for (let i = 0; i <= len; i++) g.fillRect(Math.round(CLOCK.x + Math.sin(a) * i), Math.round(CLOCK.y - Math.cos(a) * i), 1, 1); };
    hand(((hh % 12) + mm / 60) / 12, 6, 0x1a1622); hand(mm / 60, 9, 0x2a2836); g.fillStyle(0xb8434a).fillRect(CLOCK.x, CLOCK.y, 1, 1);
    this.bulb = this.add.ellipse(LAMP.x, LAMP.y + 7, 20, 5, 0xfff3c8).setDepth(2);
  }

  lamp() {
    // 핀 조명: 얼굴이 뿌옇지 않게 용의자 뒤에 둔다
    const cone = this.stamp('it_cone', paintCone, 9).setBlendMode(Phaser.BlendModes.ADD);
    this.cone = cone;
    // 깜빡임
    this.time.addEvent({
      delay: 4200, loop: true,
      callback: () => {
        if (Math.random() < 0.5 || this.dark.goal) return;                 // 모순 조명과 겹치지 않게
        this.tweens.add({ targets: [cone, this.bulb], alpha: 0.35, duration: 60, yoyo: true, repeat: Phaser.Math.Between(1, 3) });
      },
    });
    // 빛 속 먼지
    for (let i = 0; i < 18; i++) {
      const y = Phaser.Math.Between(60, TABLE_Y);
      const spread = ((y - LAMP.y) / (TABLE_Y - LAMP.y)) * 120;
      const m = this.add.rectangle(LAMP.x + Phaser.Math.Between(-spread, spread), y, 1, 1, 0xfff6d8).setDepth(21).setAlpha(0);
      this.tweens.add({
        targets: m, y: y - Phaser.Math.Between(10, 30), x: m.x + Phaser.Math.Between(-8, 8),
        alpha: { from: 0, to: 0.6 }, duration: Phaser.Math.Between(2600, 5200), yoyo: true, repeat: -1,
        delay: Phaser.Math.Between(0, 3000), ease: 'Sine.inOut',
      });
    }
  }

  table() {
    this.stamp('it_table', (g) => { paintTable(g); shadeDots(g, W, H, (x, y) => 0.55 + 0.6 * Math.max(0, 1 - Math.hypot((x - 320) / 330, (y - 246) / 130))); }, 30);
    this.pool = this.stamp('it_pool', paintPool, 31).setBlendMode(Phaser.BlendModes.ADD);
    // 캔커피 (개수가 그때그때 다르다)
    const key = `it_cans_${this.desk.cans ?? 0}`;
    if (this.desk.cans) this.stamp(key, (g) => paintCans(pen(g), this.desk.cans), 30);
    this.rec = this.add.rectangle(460, 245, 3, 3, 0xff3b3b).setDepth(32);
    this.tweens.add({ targets: this.rec, alpha: 0.2, duration: 700, yoyo: true, repeat: -1 });
    // 컵에서 오르는 김
    for (let i = 0; i < 4; i++) {
      const s = this.add.rectangle(500 + i * 4, 236, 1, 3, 0xffffff, 0.4).setDepth(33);
      this.tweens.add({ targets: s, y: 214, x: s.x + (i % 2 ? 3 : -3), alpha: 0, duration: 1800, repeat: -1, delay: i * 450, ease: 'Sine.inOut' });
    }
  }

  update(_t, delta) {
    if (this.frozen) return; const dt = Math.min(delta / 1000, 0.1); this.cam.step(dt); if (!this.dark.step(dt)) return;
    const k = this.dark.v; this.shades[0].setAlpha(0.74 * k); this.shades[1].setAlpha(0.55 * k);
    const out = this.dark.goal === 1 && k < 0.5;                                 // 켜질 때는 등이 한 번 꺼졌다가 들어온다
    this.suspect.setTint(out ? 0x3a3a48 : 0xffffff); this.cone.setVisible(!out).setAlpha(1 - 0.6 * k); this.bulb.setVisible(!out).setAlpha(1);   // 켜져도 얼굴이 하얗게 뜨지 않게 약하게
  }

  // ---------------------------------------------------------------- 대화가 부르는 것 (js/stage.js 머리말)
  focus(id, shot = 'talk') {
    const s = SHOT[shot]; if (id !== this.npc) return id === 'me' ? this.release() : Promise.resolve();
    return this.cam.focus(() => [W / 2, TABLE_Y + 4 - s.up], s.zoom, s.at, [0, 0, 60], s.ms);
  }
  release(ms = 320) { return this.cam.release(ms); }
  freeze(on) { hold(this, on); }
  light(name) {
    const on = name === 'shock'; const ms = on ? 180 : 320; if (on) this.setEmotion('shocked'); this.tweens.killTweensOf([this.cone, this.bulb]); this.dark.to(on ? 1 : 0, ms);
    return new Promise((r) => { setTimeout(r, ms); });
  }
  shake(power = 1, ms = 340) {
    this.cam.shake(16 * power * settings.get('shake'), ms);
    return new Promise((r) => { setTimeout(r, ms); });
  }

  setEmotion(emotion) {
    const f = FACE[emotion] ?? 0;
    if (this.suspect.frame.name !== f) {
      this.suspect.setFrame(f);
      // 표정이 바뀔 때 몸이 움찔
      this.tweens.add({ targets: this.suspect, x: W / 2 + (f ? 2 : 0), duration: 60, yoyo: true });
    }
  }
}
