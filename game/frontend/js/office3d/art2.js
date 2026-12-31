// 로비·국밥집·병실·복도에 쓰는 도트 그림들. 쓰는 법은 art.js 와 같다: paint(g, w, h, rnd), w×h 는 그 면이 화면에서 차지하는 픽셀 수.
import { shade, rng } from './paint.js';
import { P, glyphs, write, mid, line } from './art.js';

const each = (n, size, fn) => { for (let i = 0; i < n; i++) fn(Math.round((i * size) / n), Math.round(((i + 1) * size) / n) - Math.round((i * size) / n), i); };
/** 세로로 한 글자씩 내려 쓴다 (화환 리본, 세로 간판) */
export const down = (g, str, cx, y, c, font = 'small', gap = 1) => { for (const ch of str) { if (ch !== ' ') { const t = glyphs(ch, font); write(g, ch, Math.round(cx - t.w / 2), y, c, font); } y += (font === 'small' ? 9 : 11) + gap; } return y; };

// ------------------------------------------------------------------ 바닥
/** 돌 타일 바닥. nx×nz 장, 두 가지 색이 번갈아 깔리고 결이 지나간다. inlay: 가운데를 두르는 어두운 띠 [x0, z0, x1, z1] (0~1) */
export const stone = (key, A, B, nx, nz, { vein = 0.5, joint = -0.26, inlay = null, band = '#3f4763' } = {}) => P(`stone_${key}`, (g, w, h, r) => {
  each(nz, h, (y0, th, j) => each(nx, w, (x0, tw, i) => {
    const c = (i + j) & 1 ? A : B; g.r(x0, y0, tw, th, c);
    for (let k = 0; k < tw * th * 0.035; k++) g.r(x0 + r() * tw, y0 + r() * th, 1, 1, shade(c, r() < 0.5 ? 0.08 : -0.1));
    if (r() < vein) { let x = x0 + r() * tw; let y = y0 + 1; const dir = r() < 0.5 ? 1 : -1; const tone = shade(c, r() < 0.6 ? 0.16 : -0.14); while (y < y0 + th - 1 && x > x0 + 1 && x < x0 + tw - 2) { const l = 1 + ((r() * 3) | 0); g.r(x, y, l, 1, tone); x += dir * l * (0.6 + r()); y += 1; } }
    g.r(x0, y0, tw, 1, shade(c, joint)); g.r(x0, y0, 1, th, shade(c, joint)); g.r(x0 + 1, y0 + 1, tw - 1, 1, shade(c, 0.07));
  }));
  if (inlay) { const [a, b, c, d] = inlay; const X0 = Math.round(a * w); const X1 = Math.round(c * w); const Y0 = Math.round(b * h); const Y1 = Math.round(d * h); for (const [x, y, ww, hh] of [[X0, Y0, X1 - X0, 2], [X0, Y1 - 2, X1 - X0, 2], [X0, Y0, 3, Y1 - Y0], [X1 - 3, Y0, 3, Y1 - Y0]]) { g.r(x, y, ww, hh, band); } g.r(X0, Y0, X1 - X0, 1, shade(band, 0.22)); }
});
/** 현관 발판 */
export const doormat = (c = '#3b3550', edge = '#6a6480') => P(`doormat_${c}`, (g, w, h, r) => { g.r(0, 0, w, h, edge); g.r(1, 1, w - 2, h - 2, c); for (let y = 2; y < h - 2; y += 2) for (let x = 2 + (y & 2 ? 1 : 0); x < w - 2; x += 3) g.r(x, y, 1, 1, shade(c, r() < 0.5 ? 0.14 : -0.2)); for (let i = 0; i < 9; i++) g.r(3 + r() * (w - 6), 2 + r() * (h - 4), 1, 1, '#dfe6f4'); });   // 묻어 들어온 눈

// ------------------------------------------------------------------ 벽
/** 판을 댄 벽: step 픽셀마다 세로 이음매, 허리께에 가로줄 하나 */
export const panels = (key, base, y0, H, step = 38, rail = 0.42) => P(`panels_${key}_${y0}_${H}`, (g, w, h, r) => {
  for (let y = 0; y < h; y++) { const wy = y0 + H * (1 - (y + 0.5) / h); g.r(0, y, w, 1, shade(base, -0.22 + 0.22 * Math.min(1, wy / 40))); }
  for (let i = 0; i < w * h * 0.01; i++) g.r(r() * w, r() * h, 1, 1, shade(base, r() < 0.5 ? 0.05 : -0.2));
  for (let x = step - 1; x < w; x += step) { g.r(x, 0, 1, h, shade(base, -0.34)); g.r(x + 1, 0, 1, h, shade(base, 0.08)); }
  const ry = Math.round(h * (1 - rail)); g.r(0, ry, w, 1, shade(base, -0.34)); g.r(0, ry + 1, w, 1, shade(base, 0.1));
});

// ------------------------------------------------------------------ 로비
export const liftDoor = P('liftDoor', (g, w, h, r) => {
  const c = '#8d96ae'; g.r(0, 0, w, h, '#2a3046'); g.r(2, 2, w - 4, h - 2, c);
  for (let i = 0; i < h * 0.5; i++) g.r(2, 2 + r() * (h - 3), w - 4, 1, shade(c, r() < 0.5 ? 0.06 : -0.06));     // 결이 난 스테인리스
  const m = w >> 1; g.r(m - 1, 2, 1, h - 2, shade(c, -0.5)); g.r(m, 2, 1, h - 2, shade(c, 0.22));
  g.r(2, 2, w - 4, 1, shade(c, 0.3)); g.r(2, 2, 1, h - 2, shade(c, 0.2)); g.r(w - 3, 2, 1, h - 2, shade(c, -0.3));
  for (const q of [0.3, 0.7]) g.r(Math.round(w * q), Math.round(h * 0.2), 1, Math.round(h * 0.6), shade(c, 0.14));   // 희미하게 비친 빛
  g.r(2, h - 3, w - 4, 3, shade(c, -0.4));
});
/** 층 표시등. 숫자만 주황색으로 켜져 있다 */
export const liftLamp = (str) => P(`liftLamp_${str}`, (g, w, h) => { g.r(0, 0, w, h, '#0d0f18'); g.r(0, 0, w, 1, '#3a4159'); mid(g, w, h + 1, str, '#ff9a4a', 'small'); });
export const callPanel = P('callPanel', (g, w, h) => { g.r(0, 0, w, h, '#aab3c7'); g.r(0, 0, w, 1, '#d7dcea'); g.r(w - 1, 0, 1, h, '#6d7590'); const x = (w >> 1) - 1; g.r(x, Math.round(h * 0.25), 2, 2, '#ffb25c'); g.r(x, Math.round(h * 0.6), 2, 2, '#3b4460'); });
export const directory = P('directory', (g, w, h, r) => { g.r(0, 0, w, h, '#1b2032'); g.r(0, 0, w, 1, '#59627e'); for (let y = 3; y < h - 1; y += 3) { g.r(2, y, 3, 1, '#d9b964'); g.r(7, y, 3 + r() * (w - 11), 1, y === 3 ? '#e8eefb' : '#8c96b2'); } });
export const mailbox = P('mailbox', (g, w, h, r) => {
  const c = '#7d8399'; g.r(0, 0, w, h, '#2a3046'); const nx = 4; const ny = 3;
  each(ny, h - 2, (y0, th, j) => each(nx, w - 2, (x0, tw, i) => {
    const X = x0 + 1; const Y = y0 + 1; g.r(X, Y, tw - 1, th - 1, c); g.r(X, Y, tw - 1, 1, shade(c, 0.22)); g.r(X, Y + th - 2, tw - 1, 1, shade(c, -0.3));
    g.r(X + 1, Y + 2, tw - 3, 1, '#20253a'); g.r(X + (tw >> 1) - 1, Y + th - 4, 2, 1, '#d5dbe8');           // 투입구, 번호표
    const full = i === 3 && j === 0;                                                                        // 12층 칸: 안 뜯은 봉투 세 통
    if (full) { for (let n = 0; n < 3; n++) { g.r(X + 1 + n, Y + 1 - (n & 1), tw - 4, 3, n === 1 ? '#f4efe0' : '#e4dcc6'); } g.r(X + 2, Y + 2, 2, 1, '#c9404a'); } else if (r() < 0.3) g.r(X + 2, Y + 1, tw - 5, 2, '#dfe2ea');
  }));
});
/** 로고 벽: 금색 글씨와 그 밑의 한 줄. 판은 어둡고 글씨만 빛난다 */
export const logoWall = P('logoWall', (g, w, h, r) => {
  const c = '#262a3d'; g.r(0, 0, w, h, c);
  for (let i = 0; i < w * h * 0.02; i++) g.r(r() * w, r() * h, 2 + r() * 5, 1, shade(c, r() < 0.5 ? 0.07 : -0.25));
  for (let x = 46; x < w; x += 47) g.r(x, 0, 1, h, shade(c, -0.4));
  g.r(0, 0, w, 1, shade(c, 0.22)); g.r(0, h - 1, w, 1, shade(c, -0.5));
  const t = glyphs('BRIDGEPAY', 'big'); const k = t.w * 2 + 16 <= w ? 2 : 1; const x = (w - t.w * k) >> 1; const y = Math.round(h * 0.18);
  write(g, 'BRIDGEPAY', x + 1, y + 1, '#5c4520', 'big', k); write(g, 'BRIDGEPAY', x, y, '#f2c766', 'big', k);
  for (const [a, b] of t.dots) if (b < 3) g.r(x + a * k, y + b * k, k, 1, '#ffeeb4');                                           // 글자 윗변에 걸린 빛
  const ly = y + t.h * k + 4; g.r(x, ly, t.w * k, 1, '#b8902f'); const s = glyphs('모두의 지갑을 잇다', 'mid'); if (ly + 4 + s.h < h - 2) write(g, '모두의 지갑을 잇다', (w - s.w) >> 1, ly + 4, '#e2cc94', 'mid');
});
export const exitSign = P('exitSign', (g, w, h) => {
  g.r(0, 0, w, h, '#1c8a5c'); g.r(0, 0, w, 1, '#7fe8b4'); g.r(0, h - 1, w, 1, '#0f5c3c'); const t = glyphs('EXIT', 'small');
  if (t.w + 2 <= w) mid(g, w, h + 1, 'EXIT', '#eafff4', 'small'); else { g.r(2, 2, w - 4, h - 4, '#eafff4'); g.r(3, 3, w - 6, h - 6, '#1c8a5c'); }
});
export const steelDoor = (c = '#5f7a78', note = '#efe3a4') => P(`steelDoor_${c}`, (g, w, h) => {
  g.r(0, 0, w, h, '#22283a'); g.r(2, 2, w - 4, h - 2, c); g.r(2, 2, w - 4, 1, shade(c, 0.25)); g.r(2, 2, 1, h - 2, shade(c, 0.18)); g.r(w - 3, 2, 1, h - 2, shade(c, -0.35));
  g.r(4, Math.round(h * 0.1), w - 8, Math.round(h * 0.34), shade(c, -0.1)); g.r(4, Math.round(h * 0.52), w - 8, Math.round(h * 0.38), shade(c, -0.1));
  g.r(w - 7, Math.round(h * 0.5), 3, 2, '#d5dbe7'); g.r(w - 7, Math.round(h * 0.5) + 2, 3, 1, '#3a4159');                        // 손잡이
  if (note) { const x = Math.round(w * 0.24); const y = Math.round(h * 0.2); g.r(x, y, 9, 7, note); g.r(x + 1, y + 2, 6, 1, '#8a7a3c'); g.r(x + 1, y + 4, 4, 1, '#8a7a3c'); g.r(x, y + 6, 9, 1, shade(note, -0.3)); }   // '12층까지 걸으면 50칼로리!' 스티커
});
/** 자판기 앞면. c: 몸통 색, cans: 진열된 캔 색들. 불 켜진 진열창, 버튼 줄, 동전 구멍, 꺼내는 곳 */
export const vendFront = (key, c, cans) => P(`vend_${key}`, (g, w, h, r) => {
  g.r(0, 0, w, h, c); g.r(0, 0, w, 1, shade(c, 0.3)); g.r(0, 0, 1, h, shade(c, 0.16)); g.r(w - 1, 0, 1, h, shade(c, -0.35)); g.r(0, h - 2, w, 2, shade(c, -0.45));
  const X = 2; const Y = 3; const W = w - 9; const H = Math.round(h * 0.56); g.r(X - 1, Y - 1, W + 2, H + 2, '#11131f'); g.r(X, Y, W, H, '#e9f1ff');
  const rows = 3; each(rows, H, (y0, th, j) => { g.r(X, Y + y0 + th - 2, W, 2, '#8792ad'); for (let x = X + 1; x < X + W - 2; x += 4) { const k = cans[((r() * cans.length) | 0 + j) % cans.length]; g.r(x, Y + y0 + Math.max(1, th - 7), 3, Math.min(5, th - 3), k); g.r(x, Y + y0 + Math.max(1, th - 7), 3, 1, shade(k, 0.35)); g.r(x, Y + y0 + th - 2, 1, 1, r() < 0.4 ? '#ff5a5a' : '#63e0a0'); } });
  const bx = w - 6; g.r(bx, Y, 4, H, shade(c, -0.3)); g.r(bx + 1, Y + 2, 2, 4, '#141826'); g.r(bx + 1, Y + 3, 2, 1, '#7fe0a4'); g.r(bx + 1, Y + 9, 2, 3, '#c9ced9'); g.r(bx + 1, Y + 15, 2, 2, '#141826');   // 금액 표시, 동전 구멍, 지폐 구멍
  const fy = Math.round(h * 0.76); g.r(3, fy, w - 8, Math.round(h * 0.12), '#141826'); g.r(3, fy, w - 8, 1, shade(c, -0.5)); g.r(4, fy + 1, w - 10, 1, '#2c3348');
});
/** 화환의 꽃 얼굴 (둥근 면에 입힌다): 둘레는 잎, 그 안에 큰 꽃송이가 두 겹으로 돌고 가운데에 한 송이 */
export const wreathFace = (key, cols) => P(`wreath_${key}`, (g, w, h, r) => {
  g.r(0, 0, w, h, '#2f5a47'); for (let i = 0; i < w * h * 0.3; i++) g.r(r() * w, r() * h, 1, 1, r() < 0.5 ? '#3f7359' : '#24483a');
  const bloom = (x, y, c, s) => { g.r(x - s, y - s + 1, s * 2 + 1, s * 2 - 1, c); g.r(x - s + 1, y - s, s * 2 - 1, s * 2 + 1, c); g.r(x - s + 1, y - s + 1, s, 1, shade(c, 0.3)); g.r(x, y, 1, 1, shade(c, -0.4)); };
  const ring = (q, n, s, off) => { for (let i = 0; i < n; i++) { const a = (i / n) * 6.283 + off; bloom(Math.round(w / 2 + Math.cos(a) * q * w / 2), Math.round(h / 2 + Math.sin(a) * q * h / 2), cols[i % cols.length], s); } };
  ring(0.7, 11, 2, 0.2); ring(0.36, 6, 2, 0.7); bloom(w >> 1, h >> 1, cols[0], 2);
});
/** 화환 리본: 큰 도트 글씨를 세로로. 아래 끝은 제비꼬리 */
export const ribbon = (str, c = '#f3eee2', ink = '#b8323c') => P(`ribbon_${str}_${c}`, (g, w, h) => {
  g.r(0, 0, w, h, c); g.r(0, 0, 1, h, shade(c, -0.3)); g.r(w - 1, 0, 1, h, shade(c, -0.3)); g.r(0, 0, w, 1, '#d9b964');
  const n = [...str].length; down(g, str, w / 2, Math.max(2, (h - 2 - (n * 12 - 1)) >> 1), ink, 'mid', 1);
  for (let i = 0; i < 2; i++) g.r((w >> 1) - 1 - i * 2, h - 2 + i, 2 + i * 4, 1, shade(c, -0.55));
});
/** 불 켜진 입간판: 윗줄은 작은 글씨, 아랫줄은 큰 글씨 */
export const lightbox = (a, b, { bg = '#f4ead2', ink = '#2a2338', hot = '#c9404a' } = {}) => P(`lightbox_${a}_${b}`, (g, w, h) => {
  g.r(0, 0, w, h, '#2a3046'); g.r(1, 1, w - 2, h - 2, bg); g.r(1, 1, w - 2, 1, '#ffffff'); const t = glyphs(a, 'mid'); write(g, a, (w - t.w) >> 1, 5, ink, 'mid');
  g.r(4, 8 + t.h, w - 8, 1, '#c9b27a'); const u = glyphs(b, 'big'); const k = u.w * 2 + 8 <= w ? 2 : 1; write(g, b, (w - u.w * k) >> 1, 12 + t.h, hot, 'big', k);
  const y = 16 + t.h + u.h * k; if (y + 4 < h) { for (let i = 0; i < 3 && y + i * 3 < h - 3; i++) g.r(6, y + i * 3, (w - 12) * (i === 2 ? 0.6 : 1), 1, '#9a917a'); }
});
/** 경비 책상의 CCTV 화면: 네 칸 (로비, 정문, 주차장 입구, 엘리베이터) */
export const cctv = P('cctv', (g, w, h, r) => {
  g.r(0, 0, w, h, '#0c0f18'); const mx = w >> 1; const my = h >> 1;
  const cell = (x, y, cw, ch, i) => { const b = ['#1b3d52', '#173447', '#1f4358', '#15303f'][i]; g.r(x, y, cw, ch, b); for (let k = 0; k < cw * ch * 0.12; k++) g.r(x + r() * cw, y + r() * ch, 1, 1, shade(b, r() < 0.5 ? 0.16 : -0.2));
    if (i === 0) { g.r(x + 1, y + ch - 3, cw - 2, 1, '#6fd3e8'); g.r(x + cw * 0.6, y + 1, 2, ch - 4, '#4fb0c8'); } if (i === 1) { g.r(x + cw * 0.3, y + 1, cw * 0.4, ch - 2, '#0f2633'); g.r(x + cw * 0.5 - 1, y + 1, 1, ch - 2, '#6fd3e8'); }
    if (i === 2) { for (let q = 0; q < 3; q++) g.r(x + 1 + q * 3, y + ch - 2 - q, cw - 2 - q * 3, 1, '#4fb0c8'); } if (i === 3) { g.r(x + 2, y + 1, cw * 0.3, ch - 2, '#6fd3e8'); g.r(x + cw * 0.55, y + 1, cw * 0.3, ch - 2, '#4fb0c8'); }
    g.r(x, y, 2, 1, '#ff5a5a'); };
  cell(1, 1, mx - 2, my - 2, 0); cell(mx + 1, 1, w - mx - 2, my - 2, 1); cell(1, my + 1, mx - 2, h - my - 2, 2); cell(mx + 1, my + 1, w - mx - 2, h - my - 2, 3);
});
export const radioFace = P('radioFace', (g, w, h) => { const c = '#6b4a3e'; g.r(0, 0, w, h, c); g.r(0, 0, w, 1, shade(c, 0.3)); g.r(0, h - 1, w, 1, shade(c, -0.4)); const sw = Math.round(w * 0.55); for (let y = 2; y < h - 1; y += 2) g.r(1, y, sw - 1, 1, '#2a2024'); g.r(sw + 1, 1, w - sw - 2, 2, '#ffe2a0'); g.r(sw + 2, 2, 1, 1, '#d8434d'); g.r(sw + 1, h - 3, 2, 2, '#c9ced9'); g.r(w - 3, h - 3, 2, 2, '#c9ced9'); });
export const logbook = P('logbook', (g, w, h) => { g.r(0, 0, w, h, '#30406a'); g.r(1, 1, w - 2, h - 2, '#e8e6df'); g.r(w >> 1, 0, 1, h, '#9a98a0'); for (let y = 2; y < h - 1; y += 2) { g.r(2, y, (w >> 1) - 3, 1, '#8f96ab'); g.r((w >> 1) + 2, y, (w >> 1) - 4, 1, y < h * 0.6 ? '#8f96ab' : '#d5d2c8'); } });
export const lotto = P('lotto', (g, w, h) => { g.r(0, 0, w, h, '#f2d75c'); g.r(0, 0, w, Math.max(1, h >> 2), '#d8434d'); for (let x = 1; x < w - 1; x += 2) g.r(x, h - 2, 1, 1, '#b9b3a0'); });
export const deskFront = (c = '#3a3550') => P(`deskFront_${c}`, (g, w, h, r) => {
  g.r(0, 0, w, h, c); for (let i = 0; i < h * 0.8; i++) g.r(r() * w * 0.6, r() * h, 4 + r() * w * 0.35, 1, shade(c, r() < 0.6 ? -0.1 : 0.07));
  g.r(0, 0, w, 1, shade(c, 0.3)); g.r(0, h - 2, w, 2, shade(c, -0.5)); g.r(0, Math.round(h * 0.38), w, 1, '#d9b964'); g.r(0, Math.round(h * 0.38) + 1, w, 1, '#7a6230');
  for (let x = Math.round(w / 3); x < w - 4; x += Math.round(w / 3)) g.r(x, 1, 1, h - 3, shade(c, -0.3));
});
export const heater = P('heater', (g, w, h) => { g.r(0, 0, w, h, '#3a3f52'); g.r(1, 1, w - 2, h - 3, '#1a1418'); for (let y = 2; y < h - 3; y += 2) g.r(2, y, w - 4, 1, y % 4 === 2 ? '#ffb45a' : '#ff6a3c'); g.r(0, h - 2, w, 2, '#262a3a'); });

// ------------------------------------------------------------------ 국밥집
/** 마루. 널 n 줄, 줄마다 길이가 다른 널이 이어진다 */
export const planks = (key, base, n = 9) => P(`planks_${key}`, (g, w, h, r) => {
  for (let j = 0; j < n; j++) {
    const y0 = Math.round((j * h) / n); const th = Math.round(((j + 1) * h) / n) - y0; let x = -((r() * 30) | 0);
    while (x < w) {
      const l = 30 + ((r() * 34) | 0); const c = shade(base, r() * 0.14 - 0.08); g.r(x, y0, l, th, c);
      for (let i = 0; i < l * 0.1; i++) g.r(x + r() * l, y0 + 1 + r() * (th - 1), 2 + r() * 7, 1, shade(c, r() < 0.6 ? -0.1 : 0.08));   // 나뭇결
      g.r(x + l - 1, y0, 1, th, shade(base, -0.38)); x += l;
    }
    g.r(0, y0, w, 1, shade(base, -0.3));
  }
});
/**
 * 아래는 나무 판(또는 짙은 띠), 위는 회벽. 바닥에서 잰 높이와 방에서의 x 로 그려서 조각난 벽끼리도 무늬가 이어진다.
 * rail: 아래 판이 끝나는 높이 · step: 판의 세로 이음매 간격 (0 이면 없음) · tile: 윗벽 타일 한 칸 (0 이면 민벽) · cap: 판 윗변 몰딩 색
 */
export const wainscot = (key, y0, H, x0 = 0, W = 328, { wall = '#c9bc9c', wood = '#74503a', rail = 21, step = 7, tile = 0, cap = null } = {}) => P(`wains_${key}_${y0}_${H}_${x0}_${W}`, (g, w, h, r) => {
  const row = (wy) => Math.round(h * (1 - (wy - y0) / H)); const col = (wx) => Math.round(((wx - x0) * w) / W); const top = Math.max(0, Math.min(h, row(rail)));   // 이 줄부터 아래가 판
  for (let y = 0; y < top; y++) { const wy = y0 + H * (1 - (y + 0.5) / h); g.r(0, y, w, 1, shade(wall, -0.2 + 0.2 * Math.min(1, wy / 44))); }
  for (let i = 0; i < w * top * 0.012; i++) g.r(r() * w, r() * top, 1, 1, shade(wall, r() < 0.5 ? 0.06 : -0.22));
  if (tile && top > 0) { for (let wy = rail + tile; wy < y0 + H; wy += tile) if (row(wy) > 0) g.r(0, row(wy), w, 1, shade(wall, -0.3)); for (let wx = Math.ceil(x0 / tile) * tile; wx < x0 + W; wx += tile) g.r(col(wx), 0, 1, top, shade(wall, -0.3)); }
  if (top >= h) return;
  for (let y = top; y < h; y++) { const wy = y0 + H * (1 - (y + 0.5) / h); g.r(0, y, w, 1, shade(wood, -0.16 + 0.2 * Math.max(0, wy / rail))); }
  if (step) for (let wx = Math.ceil(x0 / step) * step; wx < x0 + W; wx += step) { g.r(col(wx), top, 1, h - top, shade(wood, -0.42)); g.r(col(wx) + 1, top, 1, h - top, shade(wood, 0.1)); }
  for (let i = 0; i < w * (h - top) * 0.02; i++) g.r(r() * w, top + r() * (h - top), 1, 2 + r() * 4, shade(wood, r() < 0.6 ? -0.2 : 0.1));
  if (row(rail) >= 0 && row(rail) < h) { const c = cap || wood; g.r(0, top, w, 1, shade(c, 0.34)); g.r(0, top + 1, w, 1, shade(c, 0.12)); g.r(0, top + 2, w, 1, shade(c, -0.42)); }
});
/** 네모 타일 벽 */
export const tiles = (key, c, s = 6) => P(`tiles_${key}_${c}_${s}`, (g, w, h, r) => { g.r(0, 0, w, h, c); for (let y = 0; y < h; y += s) for (let x = 0; x < w; x += s) if (r() < 0.22) g.r(x, y, s, s, shade(c, r() < 0.5 ? 0.07 : -0.09)); for (let y = s - 1; y < h; y += s) g.r(0, y, w, 1, shade(c, -0.28)); for (let x = s - 1; x < w; x += s) g.r(x, 0, 1, h, shade(c, -0.28)); });
/** 솥 안: 벌건 국물에 고기, 무, 파 */
export const broth = P('broth', (g, w, h, r) => {
  const c = '#b8602c'; g.r(0, 0, w, h, c); for (let i = 0; i < w * h * 0.1; i++) g.r(r() * w, r() * h, 1 + r() * 3, 1, r() < 0.5 ? '#d98a3c' : '#a04e24');
  const in0 = (q) => 0.18 + r() * 0.64 * q;
  for (let i = 0; i < 8; i++) { const x = w * in0(1); const y = h * in0(1); g.r(x, y, 3 + r() * 2, 2, '#6b3a2a'); g.r(x + 1, y, 2, 1, '#8a5240'); }
  for (let i = 0; i < 7; i++) g.r(w * in0(1), h * in0(1), 2, 2, '#f0e2c0');
  for (let i = 0; i < 14; i++) g.r(w * in0(1), h * in0(1), 2, 1, '#7fb85a');
  for (let i = 0; i < 5; i++) g.r(w * in0(1), h * in0(1), 3, 1, '#ffd08a');
});
/** 주방 창 위에 드리운 짧은 천 */
export const valance = (c = '#b8323c') => P(`valance_${c}`, (g, w, h) => { g.r(0, 0, w, h, c); g.r(0, 0, w, 2, shade(c, -0.35)); for (let x = 0; x < w; x += 4) g.r(x, 2, 1, h - 2, shade(c, -0.16)); g.r(0, h - 3, w, 1, '#f4ead2'); g.r(0, h - 1, w, 1, shade(c, -0.4)); });
/** 가로로 넓은 메뉴판: 줄마다 이름과 값, 맨 밑에 매직으로 쓴 한 줄 */
export const menuBoard = (items, note) => P(`menu_${note}`, (g, w, h) => {
  const wood = '#4a2f24'; g.r(0, 0, w, h, wood); g.r(0, 0, w, 1, shade(wood, 0.28)); g.r(0, h - 1, w, 1, shade(wood, -0.4)); g.r(0, 0, 1, h, shade(wood, 0.16)); g.r(w - 1, 0, 1, h, shade(wood, -0.3));
  const foot = 16; const rowH = Math.floor((h - 4 - foot) / items.length);
  items.forEach(([name, price], i) => {
    const y = 2 + i * rowH; const c = '#efe4c8'; g.r(2, y, w - 4, rowH - 1, c); g.r(2, y, w - 4, 1, '#fff8e4'); g.r(2, y + rowH - 2, w - 4, 1, shade(c, -0.22));
    const t = glyphs(name, 'mid'); const ty = y + ((rowH - t.h) >> 1); write(g, name, 7, ty, '#2a2024', 'mid');
    const u = glyphs(price, 'mid'); write(g, price, w - 7 - u.w, ty, '#a8242e', 'mid');
    for (let x = 11 + t.w; x < w - 10 - u.w; x += 3) g.r(x, ty + t.h - 2, 1, 1, '#a89a7c');                                  // 이름과 값 사이 점선
  });
  const y = h - foot - 1; g.r(2, y, w - 4, foot - 1, '#f6f1e2'); g.r(2, y, w - 4, 1, '#ffffff'); const t = glyphs(note, 'mid'); write(g, note, Math.max(4, (w - t.w) >> 1), y + ((foot - t.h) >> 1), '#b8323c', 'mid');
});
/** 벽걸이 TV 의 뉴스: 고개 숙인 사람과 빨간 속보 띠. n = 1 이면 카메라 불빛이 터진 장면 */
export const tvNews = (n = 0) => P(`tvNews_${n}`, (g, w, h) => {
  g.r(0, 0, w, h, '#0c0f18'); const W = w - 2; const H = h - 2; const o = (x, y, a, b, c) => g.r(1 + x, 1 + y, a, b, c); const band = 14; const by = H - band;
  o(0, 0, W, by, n ? '#34528a' : '#27406e'); for (let y = 1; y < by; y += 3) o(0, y, W, 1, n ? '#3d5e9c' : '#2d4a7e');
  for (let x = 3; x < W - 6; x += 12) { o(x, 2, 7, 4, '#3f5f9a'); o(x + 1, 3, 3, 1, '#d9b964'); }                                 // 뒤에 늘어선 로고 판
  const cx = Math.round(W * 0.4);                                                                                              // 숙인 머리(정수리가 보인다)와 어깨
  o(cx - 11, by - 4, 22, 4, '#1b2136'); o(cx - 9, by - 7, 18, 3, '#1b2136'); o(cx - 4, by - 13 + n, 8, 7, '#20242f'); o(cx - 3, by - 7 + n, 6, 1, '#e3b994'); o(cx - 1, by - 6, 2, 6, '#c9ced9');
  for (const x of [cx + 15, cx + 21]) { o(x, by - 8, 1, 8, '#8d96ae'); o(x - 1, by - 10, 3, 3, '#20242f'); }                      // 마이크
  if (n) for (const [x, y] of [[6, 9], [W - 9, 7], [W - 20, 11]]) { o(x, y, 3, 3, '#ffffff'); o(x - 1, y + 1, 5, 1, '#dfe9ff'); o(x + 1, y - 1, 1, 5, '#dfe9ff'); }
  o(0, by, W, band, '#eceae2'); o(0, by, W, 1, '#ffffff'); const a = glyphs('속보', 'mid'); const bw = a.w + 4; o(0, by, bw, band, '#c9404a');
  write(g, '속보', 1 + 2, 1 + by + ((band - a.h) >> 1), '#fff6e0', 'mid'); let bx = 1 + bw + 3; for (const s of ['임원', '사망']) { const b = glyphs(s, 'mid'); write(g, s, bx, 1 + by + ((band - b.h) >> 1), '#1b2136', 'mid'); bx += b.w + 3; }
  o(W - 10, 1, 9, 4, '#c9404a'); o(W - 9, 2, 2, 2, '#ffffff');
});
/** 벽 달력: 다음 주 월요일에 빨간 동그라미, 옆에 볼펜 글씨와 별 */
export const calendarArt = P('calendarArt', (g, w, h) => {
  g.r(0, 0, w, h, '#f2efe6'); const head = Math.max(6, Math.round(h * 0.2)); g.r(0, 0, w, head, '#c9404a'); g.r(0, 0, w, 1, '#e8666e'); for (let x = 2; x < w - 1; x += 4) g.r(x, 0, 2, 2, '#e8e6df');
  g.r(3, head - 3, w - 6, 1, '#f6c8c8'); const cw = (w - 2) / 7; const rows = 5; const ch = (h - head - 3) / rows; const X = (i) => Math.round(1 + i * cw + cw / 2); const Y = (j) => Math.round(head + 2 + j * ch + ch / 2);
  for (let j = 0; j < rows; j++) for (let i = 0; i < 7; i++) { if ((j === 0 && i < 2) || (j === 4 && i > 4)) continue; g.r(X(i) - 1, Y(j), 2, 1, i === 0 ? '#d8434d' : i === 6 ? '#3d6cc0' : '#7d8498'); }
  const cx = X(1); const cy = Y(3); g.r(cx - 3, cy - 3, 6, 1, '#d8434d'); g.r(cx - 3, cy + 3, 6, 1, '#d8434d'); g.r(cx - 4, cy - 2, 1, 5, '#d8434d'); g.r(cx + 3, cy - 2, 1, 5, '#d8434d');
  g.r(cx + 6, cy - 1, 8, 1, '#3d6cc0'); g.r(cx + 6, cy + 1, 6, 1, '#3d6cc0'); for (let i = 0; i < 5; i++) g.r(cx + 5 + i * 3, cy + 4, 2, 2, '#e9a23a');
});
/** 음료 냉장고: 유리문 두 짝, 안이 환하다 */
export const coolerFront = P('coolerFront', (g, w, h) => {
  const c = '#c9d2de'; g.r(0, 0, w, h, c); g.r(0, 0, w, 1, shade(c, 0.4)); const top = Math.round(h * 0.13); g.r(1, 1, w - 2, top - 2, '#2f5fb4'); g.r(3, 3, w - 6, 1, '#cfe2ff'); g.r(3, top - 4, (w - 6) * 0.6, 1, '#8fb8ee');
  const X = 2; const Y = top; const W = w - 4; const H = h - top - 5; g.r(X - 1, Y - 1, W + 2, H + 2, '#1b2030'); g.r(X, Y, W, H, '#e4f2ff'); const m = X + (W >> 1);
  const kinds = [['#4aa07c', '#e8f4ea'], ['#8a5a3a', '#e9c46a'], ['#c9404a', '#f4f4f4'], ['#f0ead8', '#3f7fc8']];
  each(4, H, (y0, th, j) => { g.r(X, Y + y0 + th - 2, W, 2, '#7d8aa6'); const [body, tag] = kinds[j]; const bh = Math.min(th - 3, j === 2 ? 5 : 8); for (let x = X + 1; x < X + W - 2; x += 3) { if (Math.abs(x + 1 - m) < 2) continue; const y = Y + y0 + th - 2 - bh; g.r(x, y, 2, bh, body); g.r(x, y, 2, 1, shade(body, 0.4)); if (bh > 5) g.r(x, y + 3, 2, 2, tag); } });
  g.r(m - 1, Y, 2, H, '#1b2030'); g.r(m - 3, Y + (H >> 1) - 4, 1, 8, '#8b94aa'); g.r(m + 2, Y + (H >> 1) - 4, 1, 8, '#8b94aa');
  g.r(1, h - 4, w - 2, 3, '#2b3246'); for (let x = 2; x < w - 2; x += 2) g.r(x, h - 3, 1, 1, '#59627e');
});
/** 병 상자 */
export const crate = (c) => P(`crate_${c}`, (g, w, h) => { g.r(0, 0, w, h, c); g.r(0, 0, w, 1, shade(c, 0.3)); g.r(0, h - 1, w, 1, shade(c, -0.4)); for (let y = 2; y < h - 2; y += 3) for (let x = 2; x < w - 3; x += 5) g.r(x, y, 3, 2, shade(c, -0.45)); });
export const crateTop = (c, cap = '#d9b964') => P(`crateTop_${c}`, (g, w, h) => { g.r(0, 0, w, h, shade(c, -0.45)); for (let y = 1; y < h - 2; y += 3) for (let x = 2; x < w - 2; x += 4) { g.r(x, y, 2, 2, '#2f6a4a'); g.r(x, y, 1, 1, cap); } for (const [x, y, a, b] of [[0, 0, w, 1], [0, h - 1, w, 1], [0, 0, 1, h], [w - 1, 0, 1, h]]) g.r(x, y, a, b, c); });
export const posScreen = P('posScreen', (g, w, h) => { g.r(0, 0, w, h, '#12151f'); g.r(1, 1, w - 2, h - 2, '#1f6a5c'); g.r(1, 1, w - 2, 2, '#2f9a82'); for (let y = 4; y < h - 4; y += 2) { g.r(2, y, (w - 6) * 0.55, 1, '#9fe8d2'); g.r(w - 5, y, 3, 1, '#e8fff6'); } g.r(2, h - 4, w - 4, 2, '#ffd76e'); });
/** 나무 문: 위에 불투명 유리 */
export const woodDoor = (c = '#8a6a52') => P(`woodDoor_${c}`, (g, w, h) => {
  g.r(0, 0, w, h, shade(c, -0.5)); g.r(1, 1, w - 2, h - 1, c); g.r(1, 1, w - 2, 1, shade(c, 0.25)); g.r(1, 1, 1, h - 1, shade(c, 0.16)); g.r(w - 2, 1, 1, h - 1, shade(c, -0.3));
  const gy = Math.round(h * 0.1); const gh = Math.round(h * 0.26); g.r(4, gy, w - 8, gh, '#cfdbe0'); g.r(4, gy, w - 8, 1, '#f0f6f8'); for (let y = gy + 2; y < gy + gh - 1; y += 2) g.r(5, y, w - 10, 1, '#b4c4cc');
  g.r(4, Math.round(h * 0.48), w - 8, Math.round(h * 0.4), shade(c, -0.12)); g.r(4, Math.round(h * 0.48), w - 8, 1, shade(c, -0.32)); g.r(w - 6, Math.round(h * 0.46), 2, 3, '#d9b964');
});
/** 쪽지: 손글씨 몇 줄 */
export const memo = (c = '#f4efe0', ink = '#5b6480') => P(`memo_${c}`, (g, w, h, r) => { g.r(0, 0, w, h, c); for (let y = 1; y < h - 1; y += 2) g.r(1, y, 1 + (w - 3) * (0.5 + r() * 0.5), 1, ink); });

// ------------------------------------------------------------------ 병원 (302호, 3층 복도)
/** 비 오는 아침의 창밖. n 번째 장 (0~3): 풍경은 같고 빗줄기만 한 칸씩 내려온다 → 넘기면 비가 내린다 */
export const rainView = (key, n) => P(`rain_${key}_${n}`, (g, w, h) => {
  const R = rng(`창밖 ${key}`);
  for (let y = 0; y < h; y++) g.r(0, y, w, 1, shade('#93a8ba', 0.04 + 0.3 * (y / h)));                                             // 낮게 깔린 구름
  for (let i = 0; i < 6; i++) g.r(R() * w, R() * h * 0.5, 10 + R() * 26, 1, shade('#93a8ba', 0.22));
  const row = (c, y0, lo, hi, lit) => { for (let x = -4 - R() * 8; x < w;) { const bw = lo + ((R() * (hi - lo)) | 0); const top = Math.round(h * (y0 + R() * 0.22)); g.r(x, top, bw, h - top, c); g.r(x, top, bw, 1, shade(c, 0.16)); g.r(x, top, 1, h - top, shade(c, 0.1)); for (let y = top + 3; y < h - 2; y += 3) for (let u = x + 2; u < x + bw - 1; u += 3) g.r(u, y, 1, 1, R() < lit ? '#ffe2ae' : shade(c, -0.14)); if (R() < 0.3) g.r(x + bw / 2, top - 4, 1, 4, shade(c, -0.1)); x += bw + 1 + R() * 3; } };
  row('#8499ac', 0.3, 9, 20, 0.05); row('#667c90', 0.5, 12, 26, 0.09);
  for (let i = 0; i < w * 0.14; i++) { const x = R() * w; const y = R() * h; g.r(x, y, 1, 2, '#e9f1f6'); g.r(x, y + 2, 1, 1 + R() * 3, '#b9cad6'); }       // 유리에 맺혀 흐르는 물방울
  const D = rng(`비 ${key}`); const step = h / 4;
  for (let i = 0; i < w * h * 0.016; i++) { const x = D() * w; const y = (D() * h + n * step) % h; const l = 2 + D() * 3; g.r(x, y, 1, l, '#eaf2f6'); g.r(x - 1, y + l, 1, 2, '#cfdde6'); }
  g.r(0, h - 1, w, 1, '#dfe9ee');
});
/** 커튼: 세로 주름 */
export const curtain = (c = '#c9d8d6') => P(`curtain_${c}`, (g, w, h, r) => { g.r(0, 0, w, h, c); for (let x = 0; x < w; x += 3) { const t = r() < 0.5 ? -0.18 : 0.12; g.r(x, 0, 1, h, shade(c, t)); if (r() < 0.5) g.r(x + 1, 0, 1, h, shade(c, t * 0.5)); } g.r(0, 0, w, 2, shade(c, -0.32)); g.r(0, h - 1, w, 1, shade(c, -0.32)); });
/** 침대 머리맡 벽 패널: 등, 산소·흡인 꼭지, 콘센트. on: 등이 켜졌나 */
export const bedHead = (on) => P(`bedHead_${on}`, (g, w, h) => {
  const c = '#d6dacf'; g.r(0, 0, w, h, c); g.r(0, 0, w, 1, shade(c, 0.3)); g.r(0, h - 1, w, 1, shade(c, -0.38)); g.r(w - 1, 0, 1, h, shade(c, -0.2));
  const lw = Math.round(w * 0.42); g.r(4, 2, lw, 4, on ? '#fff3cf' : '#8f968f'); g.r(4, 2, lw, 1, on ? '#ffffff' : '#a9b0a9');
  const y = h - 6; for (const [i, k] of ['#d8434d', '#3f7fc8', '#e9c46a'].entries()) { g.r(6 + i * 7, y, 4, 4, '#a3aaa3'); g.r(7 + i * 7, y + 1, 2, 2, k); }
  g.r(w - 24, y - 1, 15, 5, '#9aa39c'); g.r(w - 22, y, 4, 3, '#2a3036'); g.r(w - 15, y, 4, 3, '#2a3036'); g.r(w - 34, y, 5, 4, '#e8eee8'); g.r(w - 33, y + 1, 3, 2, '#d8434d');
});
/** 침대 발판: 이름이 있으면 차트를 끼운 판이 걸려 있다 */
export const bedFoot = (name) => P(`bedFoot_${name}`, (g, w, h) => {
  const c = '#cdd6d8'; g.r(0, 0, w, h, c); g.r(0, 0, w, 2, shade(c, 0.3)); g.r(0, h - 2, w, 2, shade(c, -0.42)); g.r(3, 4, w - 6, h - 8, shade(c, -0.07)); g.r(3, 4, w - 6, 1, shade(c, -0.26));
  if (!name) return; const t = glyphs(name, 'small'); const cw = t.w + 6; const x = (w - cw) >> 1; g.r(x - 1, 2, cw + 2, h - 5, '#4f5e66'); g.r(x, 4, cw, h - 8, '#f4f6f0'); g.r(x + (cw >> 1) - 4, 1, 8, 3, '#aab3b8');
  write(g, name, x + 3, 5, '#1f2c3a', 'small'); if (6 + t.h + 2 < h - 5) g.r(x + 2, 6 + t.h + 1, cw - 4, 1, '#d8434d');
});
/** 심박 모니터 화면. n = -1 꺼진 바탕, 0~3 이면 밝은 점이 그만큼 나아간 파형 */
export const ecg = (n) => P(`ecg_${n}`, (g, w, h) => {
  g.r(0, 0, w, h, '#0b1210'); g.r(1, 1, w - 2, h - 2, '#0f211c'); const W = w - 2; const my = 1 + Math.round((h - 2) * 0.5); g.r(w - 7, 2, 5, 3, '#63e0a0'); g.r(2, h - 4, 5, 2, '#ffd76e'); if (n < 0) return;
  const beat = [0, 0, 0, -1, 0, 0, 1, -5, 3, 0, 0, -1, -1, 0]; const head = Math.round(((n + 0.5) / 4) * W); let last = my;
  for (let x = 0; x < W; x++) { const d = (head - x + W) % W; const y = my + beat[x % beat.length]; const c = d < 2 ? '#eafff4' : d < W * 0.45 ? '#63e0a0' : '#2f7a58'; if (d <= W * 0.8) g.r(1 + x, Math.min(y, last), 1, Math.abs(y - last) + 1, c); last = y; }
});
export const ivBag = P('ivBag', (g, w, h) => { g.r(0, 0, w, h, '#dcecf2'); const y = Math.round(h * 0.45); g.r(1, y, w - 2, h - y - 1, '#a3cde0'); g.r(1, 1, w - 2, 1, '#ffffff'); g.r(2, 3, w - 4, 2, '#5f8ab0'); g.r(w - 2, 1, 1, h - 2, '#b9d2dc'); });
export const mirror = P('mirror', (g, w, h) => { g.r(0, 0, w, h, '#8f9aa0'); for (let y = 1; y < h - 1; y++) g.r(1, y, w - 2, 1, shade('#a3bcc8', 0.28 - 0.42 * (y / h))); for (let y = 2; y < h - 2; y++) { g.r(Math.round(w * 0.14 + (h - y) * 0.36), y, 3, 1, '#e8f2f5'); g.r(Math.round(w * 0.42 + (h - y) * 0.36), y, 1, 1, '#dcebf0'); } });
export const basin = P('basin', (g, w, h) => { g.r(0, 0, w, h, '#e8eef0'); g.r(2, 1, w - 4, h - 2, '#b4c2c8'); g.r(3, 2, w - 6, h - 3, '#cfdade'); g.r((w >> 1) - 1, h >> 1, 2, 1, '#3a444a'); });
/** 철제 사물함: 문 두 짝, 숨구멍, 이름표 */
export const lockerFront = (c = '#9fb3be') => P(`locker_${c}`, (g, w, h) => {
  g.r(0, 0, w, h, shade(c, -0.45)); const m = w >> 1; const ny = Math.round(h * 0.3);
  for (const [x, ww] of [[1, m - 1], [m + 1, w - m - 2]]) { g.r(x, 1, ww, h - 3, c); g.r(x, 1, ww, 1, shade(c, 0.3)); g.r(x, 1, 1, h - 3, shade(c, 0.15)); g.r(x + ww - 1, 1, 1, h - 3, shade(c, -0.25)); for (let i = 0; i < 4; i++) g.r(x + 3, 5 + i * 2, ww - 6, 1, shade(c, -0.42)); for (let i = 0; i < 3; i++) g.r(x + 3, h - 12 + i * 2, ww - 6, 1, shade(c, -0.42)); g.r(x + 3, ny, ww - 6, 4, '#eef2ee'); g.r(x + 4, ny + 1, ww - 9, 1, '#6b7286'); }
  g.r(m - 3, Math.round(h * 0.5), 2, 5, '#dfe5ee'); g.r(m + 2, Math.round(h * 0.5), 2, 5, '#dfe5ee'); g.r(0, h - 2, w, 2, shade(c, -0.55));
});
/** 병실 미닫이문: 넓고, 긴 손잡이가 달렸다 */
export const wardDoor = (c = '#c9bfa6') => P(`wardDoor_${c}`, (g, w, h) => {
  g.r(0, 0, w, h, shade(c, -0.5)); g.r(1, 1, w - 2, h - 1, c); g.r(1, 1, w - 2, 1, shade(c, 0.3)); g.r(1, 1, 1, h - 1, shade(c, 0.15)); g.r(w - 2, 1, 1, h - 1, shade(c, -0.3));
  const k = Math.round(h * 0.8); g.r(1, k, w - 2, h - k, '#9aa3a8'); g.r(1, k, w - 2, 1, '#cfd6da'); const hy = Math.round(h * 0.36); g.r(w - 9, hy, 2, Math.round(h * 0.3), '#e4eaf0'); g.r(w - 7, hy, 1, Math.round(h * 0.3), '#6b7286');
});
/** 벽시계. 몇 시 몇 분인지 받는다 */
export const clockAt = (hh, mm) => P(`clock_${hh}_${mm}`, (g, w, h) => {
  const cx = (w - 1) / 2; const cy = (h - 1) / 2; g.r(0, 0, w, h, '#20303a'); g.r(0, 0, w, 1, '#4f626c');
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const q = Math.hypot((x - cx) / (w / 2), (y - cy) / (h / 2)); if (q <= 0.9) g.r(x, y, 1, 1, '#eef2f0'); }
  for (let i = 0; i < 12; i += 3) { const a = (i / 12) * Math.PI * 2; g.r(cx + Math.sin(a) * w * 0.36, cy - Math.cos(a) * h * 0.36, 1, 1, '#5b6a72'); }
  const A = ((hh % 12) + mm / 60) / 12 * Math.PI * 2; const B = (mm / 60) * Math.PI * 2;
  line(g, cx, cy, cx + Math.sin(A) * w * 0.22, cy - Math.cos(A) * h * 0.22, '#1b2136'); line(g, cx, cy, cx + Math.sin(B) * w * 0.34, cy - Math.cos(B) * h * 0.34, '#1b2136'); g.r(cx, cy, 1, 1, '#d8434d');
});
/** 복도 게시판: 면회 안내, 낙상 주의, 손 씻기 */
export const noticeBoard = P('noticeBoard', (g, w, h, r) => {
  g.r(0, 0, w, h, '#6f5f4a'); g.r(1, 1, w - 2, h - 2, '#a48e70'); for (let i = 0; i < w * h * 0.03; i++) g.r(1 + r() * (w - 3), 1 + r() * (h - 3), 1, 1, r() < 0.5 ? '#b49e80' : '#917c64');
  const page = (x, y, ww, hh, c, title, ink) => { g.r(x, y, ww, hh, c); g.r(x, y + hh - 1, ww, 1, shade(c, -0.25)); g.r(x + (ww >> 1), y, 2, 1, '#d8434d'); let ty = y + 2; if (title) { const t = glyphs(title, 'mid'); if (t.w + 2 <= ww) { write(g, title, x + ((ww - t.w) >> 1), ty, ink, 'mid'); ty += t.h + 2; } } for (; ty < y + hh - 2; ty += 2) g.r(x + 2, ty, (ww - 4) * (0.5 + r() * 0.5), 1, '#8c94a8'); return ty; };
  const a = Math.round(w * 0.32); page(3, 3, a, h - 7, '#eef0ea', '면회', '#2a3a5a'); const bx = a + 6; const bw = w - bx - 3; const bh = Math.round(h * 0.56); page(bx, 2, bw, bh, '#f2df8a', '낙상 주의', '#b8323c');
  const cy = bh + 4; const cw = bw >> 1; g.r(bx, cy, cw - 1, h - cy - 3, '#dfeef6'); g.r(bx + 2, cy + 2, 4, 5, '#3f86d8'); g.r(bx + 3, cy + 1, 2, 1, '#3f86d8'); for (let y = cy + 2; y < h - 5; y += 2) g.r(bx + 8, y, cw - 11, 1, '#7f9ab8');   // 손 씻기
  g.r(bx + cw + 1, cy + 1, bw - cw - 1, h - cy - 5, '#f0d0d6'); for (let y = cy + 3; y < h - 6; y += 2) g.r(bx + cw + 3, y, (bw - cw - 5) * 0.8, 1, '#a8707c');
});
/** 간호사실 앞판: 청록 띠가 지나가는 밝은 판 */
export const stationFront = P('stationFront', (g, w, h) => { const c = '#c3d0ce'; g.r(0, 0, w, h, c); g.r(0, 0, w, 1, shade(c, 0.35)); g.r(0, h - 3, w, 3, shade(c, -0.5)); const y = Math.round(h * 0.3); g.r(0, y, w, 3, '#4f8a8c'); g.r(0, y, w, 1, '#74b4b4'); for (let x = 43; x < w - 4; x += 44) { g.r(x, 1, 1, h - 4, shade(c, -0.28)); g.r(x + 1, 1, 1, h - 4, shade(c, 0.12)); } });
/** 펼쳐 둔 차트 (위에서 본 것) */
export const chartTop = P('chartTop', (g, w, h) => { g.r(0, 0, w, h, '#4f6a8a'); g.r(1, 1, w - 2, h - 2, '#f4f6f0'); g.r(w >> 1, 0, 1, h, '#9aa3a8'); for (let y = 2; y < h - 1; y += 2) { g.r(2, y, (w >> 1) - 4, 1, '#7f8aa0'); g.r((w >> 1) + 2, y, (w >> 1) - 5, 1, y === 2 ? '#d8434d' : '#7f8aa0'); } });
/** 바닥에 세워 두는 노란 미끄럼 주의 판 */
export const caution = P('caution', (g, w, h) => { g.r(0, 0, w, h, '#f0c53a'); g.r(0, 0, w, 1, '#fbe58a'); g.r(0, h - 2, w, 2, '#a8862a'); const m = w >> 1; for (let i = 0; i < 5; i++) g.r(m - i, 2 + i, 1 + i * 2, 1, '#1b1a22'); g.r(m, 4, 1, 2, '#f0c53a'); g.r(2, h - 6, w - 4, 2, '#1b1a22'); });
/** 바닥에 고인 물: 가장자리는 어둡고 안쪽에 형광등이 비친다 */
export const puddle = P('puddle', (g, w, h, r) => { g.r(0, 0, w, h, '#6f8a98'); g.r(1, 1, w - 2, h - 2, '#8fa9b6'); g.r(2, 1, w - 4, 1, '#a9c0cb'); for (let i = 0; i < w * h * 0.012; i++) { const x = 2 + r() * (w - 9); g.r(x, 2 + r() * (h - 4), 3 + r() * 5, 1, r() < 0.5 ? '#dcebf2' : '#b4c8d2'); } });
/** 보온병 가방 앞면 */
export const lunchBag = P('lunchBag', (g, w, h) => { const c = '#3f6a8a'; g.r(0, 0, w, h, c); g.r(0, 0, w, 2, shade(c, 0.3)); g.r(0, h - 1, w, 1, shade(c, -0.4)); g.r(2, Math.round(h * 0.4), w - 4, 1, shade(c, -0.3)); g.r((w >> 1) - 2, Math.round(h * 0.4) - 1, 4, 3, '#d9b964'); });
