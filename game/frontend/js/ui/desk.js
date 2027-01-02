// 휴대폰을 세워 들었을 때의 그림들. 걷는 동안 화면 아래는 내 책상(물건이 곧 단추), 말하는 동안은 휴대용 게임기다.
// 여기서는 그림을 도트로 찍어 CSS 변수로 내놓기만 한다. 자리와 크기는 css/upright.css.
import { TOUCH } from '../touch.js';

/** w×h 도트짜리 그림을 찍어 url(...) 로. big = 도트 한 칸의 크기. f(r, disc): r(x, y, 폭, 높이, 색) · disc(가운데 x, y, 반지름, 색) */
function art(w, h, f, big = 1) {
  const c = document.createElement('canvas'); c.width = w * big; c.height = h * big; const g = c.getContext('2d'); g.scale(big, big); const r = (x, y, a, b, k) => { g.fillStyle = k; g.fillRect(x, y, a, b); };
  const disc = (x0, y0, n, k) => { for (let y = -n; y <= n; y++) for (let x = -n; x <= n; x++) if (x * x + y * y <= n * n + n * 0.6) r(x0 + x, y0 + y, 1, 1, k); };
  f(r, disc); return `url(${c.toDataURL()})`;
}
const stamp = (r, rows, x, y, k) => rows.forEach((l, j) => [...l].forEach((c, i) => { if (c === '#') r(x + i, y + j, 1, 1, k); }));
const LENS = ['..###....', '.#...#...', '#.....#..', '#.....#..', '#.....#..', '.#...#...', '..###.#..', '......##.', '.......##'];
const TELL = ['#########', '#########', '#.##.##.#', '#########', '#########', '..##.....', '..#......'];
/** 사건마다 다른 색. wood 책상 [바탕, 밝은 결, 어두운 결] · body 게임기 [바탕, 밝은 곳, 그늘] */
const TINT = { ipo: { wood: ['#3a2a2c', '#4d393a', '#22181b'], body: ['#26346b', '#3d50a0', '#141c40'] }, village: { wood: ['#7a5230', '#936740', '#4b301a'], body: ['#6a4526', '#8f6238', '#3f2714'] }, witness: { wood: ['#4a5c5b', '#617675', '#2b3837'], body: ['#2b5f58', '#45877d', '#163833'] } };

if (TOUCH) {
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const wood = ([base, light, dark]) => art(196, 72, (r) => { r(0, 0, 196, 72, base); for (let y = 2; y < 70; y += 6) for (let x = 0; x < 180;) { const n = 6 + (rnd() * 30 | 0); if (rnd() > 0.45) r(x, y + (rnd() * 3 | 0), Math.min(n, 196 - x), 1, rnd() > 0.5 ? light : dark); x += n + 4; } });
  const body = ([base, light, dark]) => art(96, 96, (r) => { r(0, 0, 96, 96, base); for (let i = 0; i < 340; i++) r(rnd() * 96 | 0, rnd() * 96 | 0, 1, 1, (rnd() > 0.5 ? light : dark) + '5e'); });
  const puck = (mark, x, y) => art(30, 30, (r, disc) => { disc(15, 16, 13, '#0006'); disc(14, 14, 13, '#a8762a'); disc(14, 13, 13, '#ffdf94'); disc(14, 13, 11, '#f6c768'); stamp(r, mark, x, y, '#3a2410'); });
  const vars = {
    // ---------------------------------------------------------------- 책상 위의 물건
    key: art(30, 18, (r, disc) => { disc(8, 9, 7, '#0005'); disc(7, 8, 7, '#d9a441'); disc(7, 8, 3, '#3a2a2c'); r(13, 7, 16, 3, '#d9a441'); r(13, 7, 16, 1, '#ffdf94'); r(23, 10, 2, 4, '#d9a441'); r(27, 10, 2, 3, '#d9a441'); }, 2),
    bus: art(29, 21, (r) => { r(2, 2, 26, 18, '#0005'); r(0, 0, 26, 18, '#e8dcc0'); r(0, 0, 26, 5, '#3d8a5a'); r(3, 8, 15, 1, '#8d8478'); r(3, 11, 11, 1, '#8d8478'); for (let i = 0; i < 18; i += 3) r(20, i, 1, 2, '#b9ac8c'); r(22, 8, 2, 6, '#ff4d55'); }, 2),
    mask: art(31, 17, (r) => { r(2, 5, 28, 11, '#0005'); r(0, 3, 28, 11, '#3d4f86'); r(0, 3, 28, 1, '#5a70b4'); r(11, 12, 6, 2, '#4a5c5b'); for (const x of [5, 17]) { r(x, 8, 6, 1, '#1b2549'); r(x - 1, 7, 1, 1, '#1b2549'); r(x + 6, 7, 1, 1, '#1b2549'); } }, 2),
    note: art(29, 22, (r) => { r(3, 2, 25, 20, '#0005'); r(1, 0, 25, 20, '#8c2f38'); r(1, 0, 25, 1, '#b84a52'); r(5, 0, 2, 20, '#6d222b'); r(10, 5, 12, 6, '#f1ede2'); r(12, 7, 8, 1, '#8d8478'); r(12, 9, 5, 1, '#8d8478'); for (let i = 2; i < 20; i += 4) r(0, i, 3, 1, '#cfd6e8'); r(26, 2, 1, 17, '#e9e2cf'); }, 2),
    lap: art(33, 22, (r) => { r(4, 2, 28, 20, '#0005'); r(4, 0, 24, 15, '#aab4cc'); r(5, 1, 22, 13, '#10204a'); r(7, 3, 10, 1, '#7fb0ff'); r(7, 5, 14, 1, '#4a6ab0'); r(7, 7, 8, 1, '#4a6ab0'); r(7, 9, 12, 1, '#4a6ab0'); r(2, 15, 28, 2, '#cfd6e8'); r(0, 17, 32, 4, '#8f9ab5'); r(0, 20, 32, 1, '#66708c'); r(4, 18, 24, 1, '#5b6580'); r(12, 19, 8, 1, '#b7c0d6'); }, 2),
    bulb: art(21, 21, (r, disc) => { disc(10, 9, 9, '#ffdf9433'); disc(10, 9, 7, '#ffdf94'); r(7, 15, 7, 2, '#ffdf94'); r(7, 17, 7, 1, '#8d8478'); r(8, 19, 5, 1, '#8d8478'); r(8, 6, 1, 5, '#c9913c'); r(12, 6, 1, 5, '#c9913c'); r(8, 11, 5, 1, '#c9913c'); r(6, 4, 2, 2, '#fff'); }, 2),
    look: puck(LENS, 10, 9), tell: puck(TELL, 10, 10),
    // ---------------------------------------------------------------- 걷는 판 (기억 속 옥상에서만 나온다)
    cross: art(46, 46, (r, disc) => {
      const arms = (k, y) => { r(15, 2 + y, 16, 40, k); r(2, 15 + y, 42, 14, k); };
      arms('#05070f', 3); arms('#05070f', 2); arms('#2b3044', 0); r(15, 2, 16, 1, '#59617e'); r(2, 15, 13, 1, '#59617e'); r(31, 15, 13, 1, '#59617e'); disc(23, 22, 4, '#1d2133');
    }),
  };
  const list = (o) => Object.entries(o).map(([k, v]) => `--${k}:${v}`).join(';');
  const tint = ({ wood: w, body: b }) => list({ 'desk-wood': wood(w), 'desk-light': w[1], 'desk-dark': w[2], 'kit-body': body(b), 'kit-base': b[0], 'kit-light': b[1], 'kit-dark': b[2] });
  document.head.append(Object.assign(document.createElement('style'), { textContent: `:root{${list(Object.fromEntries(Object.entries(vars).map(([k, v]) => [`desk-${k}`, v])))};${tint(TINT.ipo)}}
body.village{${tint(TINT.village)}} body:has(#whud:not(.hidden)){${tint(TINT.witness)}}` }));
}
