// 메인 화면 「CRIME BOARD」: 게임을 켜면 처음 나온다. 어두운 방의 수사 보드. 전등이 가끔 깜빡이고, 밖을 지나는 경찰차 불빛이 벽을 훑는다.
// 그림은 640×360 도트 (design/art_v2/home.py, 로고는 logo.py, 거기 붙은 테이프는 tape.py 가 만든다)
import { sfx, bgm } from '../audio.js';

const W = 640; const H = 360;
const root = document.getElementById('home');
const g = root.querySelector('canvas').getContext('2d');
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const LOGO = [-20, 2];                                             // 로고 세 장(뒤 테이프, 글자, 앞 테이프)의 제자리. 테이프의 왼쪽 끝은 화면 밖이다
const VILLAGE = [319, 201, 64, 58, 134, 92];                       // 보드에 꽂힌 마을 사진: 자리 x, y, 원본에서 자를 곳 x, y, w, h (home.py 의 PHOTOS)

const A = {}; const sweep = {};
const ready = (async () => {
  await Promise.all([['wall', 'home/wall'], ['logo', 'home/logo'], ['intro', 'home/intro'], ['back', 'home/tape_back'], ['front', 'home/tape_front'], ['dim', 'home/dim'], ['grin', 'cases/village_b']].map(async ([n, f]) => { const im = new Image(); im.src = `assets/${f}.png`; await im.decode(); A[n] = im; }));
  // 경찰차 불빛: 로고 뒤 벽에서 옅어지는 점 무늬를 세기마다 미리 찍어 둔다
  for (const [name, color] of [['red', '#c22a3c'], ['blue', '#2f56c8']]) {
    sweep[name] = [0.2, 0.32, 0.44].map((k) => {
      const c = document.createElement('canvas'); c.width = W; c.height = H; const p = c.getContext('2d'); p.fillStyle = color;
      for (let y = 0; y < H; y += 2) for (let x = 0; x < W; x += 2) { const d = x > 260 ? 0 : 1 - Math.hypot((x - (name === 'red' ? 0 : 200)) / 300, y / 250); if (k * d > (B4[((y >> 1) & 3) * 4 + ((x >> 1) & 3)] + 0.5) / 16) p.fillRect(x, y, 2, 2); }
      return c;
    });
  }
})().catch((e) => console.warn('메인 화면 그림을 못 불러왔다', e));

const dust = Array.from({ length: 26 }, () => ({ x: 270 + Math.random() * 350, y: Math.random() * H, v: 2 + Math.random() * 4, p: Math.random() * 6 }));
let raf = 0; let t = 0; let showing = false;

// ---------------------------------------------------------------- 켤 때 한 번: 「시작하려면 엔터를 누르세요」 → 까만 화면에 로고가 깜빡 켜진다 → 빛이 한 번 훑는다 → 꺼지고 첫 화면. 아무 키나 누르면 건너뛴다
const LIT = [[0.35, 0.41], [0.54, 1.95]]; const GLINT = [0.95, 1.45]; const OUT = [1.95, 2.3]; const ROOM = [2.4, 2.9];      // 초. 형광등처럼 한 번 깜빡하고 켜진다
const part = (s, [a, b]) => Math.min(1, Math.max(0, (s - a) / (b - a)));
const sheet = () => { const c = document.createElement('canvas'); c.width = W; c.height = H; return c.getContext('2d'); };
const d2 = sheet(); const HOLE = {};
const holes = (x, y) => HOLE[`${x},${y}`] ??= (() => { const c = document.createElement('canvas'); c.width = c.height = 8; c.getContext('2d').fillRect(x * 2, y * 2, 2, 2); return d2.createPattern(c, 'repeat'); })();
/** 그림을 점 무늬로 k(0~1)만큼만 */
function sift(im, k) {
  d2.globalCompositeOperation = 'source-over'; d2.clearRect(0, 0, W, H); d2.drawImage(im, 0, 0); if (k >= 1) return d2.canvas;
  d2.globalCompositeOperation = 'destination-out';
  const n = Math.round(k * 16); for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) if (B4[y * 4 + x] >= n) { d2.fillStyle = holes(x, y); d2.fillRect(0, 0, W, H); }
  return d2.canvas;
}
let boot = true; let opened;
/** 켤 때 나오는 화면이 끝나면 풀린다. 무거운 준비는 그 뒤에 한다 */
export const settled = new Promise((r) => { opened = r; });
const bare = (e) => ['Meta', 'Control', 'Alt', 'Shift'].includes(e.key) || e.metaKey || e.ctrlKey;
/** 누를 때까지 기다린다. 누른 것은 메뉴로 넘어가지 않는다 */
function press(then) {
  const key = (e) => { if (bare(e)) return; e.preventDefault(); e.stopPropagation(); if (!e.repeat) go(); };
  const go = () => { off(); then(); }; const off = () => { document.removeEventListener('keydown', key, true); root.removeEventListener('pointerdown', go); };
  document.addEventListener('keydown', key, true); root.addEventListener('pointerdown', go); return off;
}
async function splash() {
  boot = false; if (!A.wall || !A.intro) { opened(); return; }
  const black = () => { g.fillStyle = '#04050d'; g.fillRect(0, 0, W, H); }; black(); root.classList.add('intro');
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches; const im = A.intro; const x = Math.round((W - im.width) / 2); const y = Math.round((H - im.height) / 2);
  const logo = sheet(); logo.drawImage(im, x, y); const shine = sheet();
  const room = sheet(); room.drawImage(A.wall, 0, 0); for (const n of ['back', 'logo', 'front']) if (A[n]) room.drawImage(A[n], ...LOGO);
  // 먼저 한 번 누르게 한다. 브라우저는 누르기 전까지 소리를 막는다
  const p = Object.assign(document.createElement('p'), { className: 'gate', textContent: '시작하려면 엔터를 누르세요' }); root.append(p); await new Promise((r) => { press(r); }); p.remove(); sfx.press();
  await new Promise((done) => {
    let s = 0; let id = 0; let heard = 0; const cues = calm ? [] : [[LIT[0][0], 'fizz'], [LIT[1][0], 'snap']];
    const end = () => { cancelAnimationFrame(id); off(); done(); }; const off = press(end);
    const step = (now, before) => {
      s += Math.min(0.05, (now - before) / 1000); if (s >= ROOM[1]) { end(); return; }
      while (heard < cues.length && s >= cues[heard][0]) sfx[cues[heard++][1]]();
      black(); const k = calm ? Math.min(part(s, [0.35, 0.8]), 1 - part(s, OUT)) : LIT.some(([a, b]) => s >= a && s < b) ? 1 : s >= OUT[0] ? 1 - part(s, OUT) : 0;
      if (k > 0) g.drawImage(sift(logo.canvas, k), 0, 0);
      const q = part(s, GLINT); if (!calm && q > 0 && q < 1) {                     // 비스듬한 빛이 글자 위만 지나간다
        shine.globalCompositeOperation = 'source-over'; shine.clearRect(0, 0, W, H); shine.drawImage(logo.canvas, 0, 0); shine.globalCompositeOperation = 'source-atop'; shine.fillStyle = 'rgba(255, 246, 214, .75)';
        const at = Math.round(x - 60 + (im.width + 120) * q); for (let j = 0; j < im.height; j += 3) { shine.fillRect(at - (j >> 1), y + j, 27, 3); shine.fillRect(at - (j >> 1) + 36, y + j, 9, 3); }
        g.drawImage(shine.canvas, 0, 0);
      }
      const r = part(s, ROOM); if (r > 0) g.drawImage(sift(room.canvas, r), 0, 0);
      id = requestAnimationFrame((n) => step(n, now));
    };
    id = requestAnimationFrame((n) => step(n, n));
  });
  opened();
}

function frame(now, last) {
  const dt = Math.min(0.05, (now - last) / 1000); t += dt;
  if (A.wall) {
    g.drawImage(A.wall, 0, 0);
    const f = t % 9; const off = (f > 6 && f < 6.07) || (f > 6.16 && f < 6.4);                                  // 전등이 깜빡. 그때만 마을 사람들 눈이 빛난다
    if (off && A.dim) { g.drawImage(A.dim, 0, 0); if (A.grin) { const [x, y, sx, sy, w, h] = VILLAGE; g.drawImage(A.grin, sx, sy, w, h, x, y, w, h); } }
    const car = t % 13; if (sweep.blue && car > 2 && car < 7) {                                                  // 경찰차가 지나간다: 다가왔다가 멀어진다
      const near = 1 - Math.abs(car - 4.5) / 2.5; const turn = (t * 1.1) % 1; const k = Math.sin((turn % 0.5) * 2 * Math.PI) * near; const n = Math.floor(k * 3.99) - 1;
      if (n >= 0) g.drawImage(sweep[turn < 0.5 ? 'red' : 'blue'][Math.min(2, n)], 0, 0);
    }
    if (!off) for (const d of dust) { d.y += d.v * dt; if (d.y > H) d.y = 0; g.fillStyle = Math.sin(t * 0.6 + d.p) > 0.2 ? '#c79a6a' : '#6a4a42'; g.fillRect(Math.round(d.x + Math.sin(t * 0.3 + d.p) * 6), Math.round(d.y), 1, 1); }
    for (const n of ['back', 'logo', 'front']) if (A[n]) g.drawImage(A[n], ...LOGO);
  }
  raf = requestAnimationFrame((n) => frame(n, now));
}

/** items: [{id, label, note, ask, off}] (off = 흐리게, 못 고름). start = 처음에 골라 둘 것의 id. 메뉴를 띄우고 고른 것의 id를 돌려준다. 방향키로 옮기고 Space·Enter로 고른다. ask가 있으면 두 번 눌러야 한다 */
export function choose(root, items, start = null) {
  return new Promise((done) => {
    root.querySelector('.menu').replaceChildren(...items.map((it) => {
      const b = document.createElement('button'); b.className = it.off ? 'start off' : 'start'; b.type = 'button';
      b.append(Object.assign(document.createElement('i'), { textContent: '▶' }), it.label, Object.assign(document.createElement('small'), { textContent: it.note ?? '' })); return b;
    }));
    const rows = [...root.querySelectorAll('.start')]; let at = 0; let sure = -1;
    const mark = (i) => {
      if (sure >= 0 && sure !== i) { rows[sure].classList.remove('sure'); rows[sure].querySelector('small').textContent = items[sure].note ?? ''; sure = -1; }
      at = i; rows.forEach((b, k) => b.classList.toggle('on', k === i));
    };
    const pick = (i) => {
      if (items[i].off) { sfx.deny(); return; }
      mark(i);
      if (items[i].ask && sure !== i) { sure = i; rows[i].classList.add('sure'); rows[i].querySelector('small').textContent = items[i].ask; sfx.deny(); return; }
      document.removeEventListener('keydown', key, true); root.removeEventListener('click', tap);
      sfx.click(); done(items[i].id);
    };
    const key = (e) => {
      const step = { ArrowUp: -1, KeyW: -1, ArrowDown: 1, KeyS: 1 }[e.code];
      if (step && items.length > 1) { e.preventDefault(); let to = at; do to = (to + step + items.length) % items.length; while (items[to].off); mark(to); sfx.type(); }
      if (e.key === 'Escape' && items.some((it) => it.esc)) { e.preventDefault(); pick(items.findIndex((it) => it.esc)); return; }
      if ((e.code === 'Space' || e.key === 'Enter') && !e.repeat) { e.preventDefault(); pick(at); }
    };
    const born = performance.now();
    const tap = (e) => { if (performance.now() - born < 400) return; const i = rows.indexOf(e.target.closest('.start')); if (i >= 0) pick(i); };
    // 정말 움직였을 때만: 화면이 바뀌며 커서 밑에 저절로 놓인 것은 고른 게 아니다
    rows.forEach((b, i) => { b.onmousemove = (e) => { if ((e.movementX || e.movementY) && at !== i && !items[i].off) { mark(i); sfx.type(); } }; });
    mark(Math.max(items.findIndex((it) => it.id === start && !it.off), 0) || items.findIndex((it) => !it.off)); document.addEventListener('keydown', key, true); root.addEventListener('click', tap);
  });
}

/** 메인 화면을 띄우고 고른 것의 id를 돌려준다 */
export async function homeScreen(items, start = null) {
  root.classList.remove('hidden');
  await ready; if (boot) await splash(); showing = true; homeSound(); cancelAnimationFrame(raf); raf = requestAnimationFrame((n) => frame(n, n));
  const chosen = choose(root, items, start);
  await wait(50); root.classList.add('on'); root.classList.remove('intro');
  return chosen;
}
/** 첫 클릭이나 키 입력 전에는 브라우저가 소리를 막는다. 풀렸을 때 메인 화면이면 다시 튼다 */
export function homeSound() { if (showing) bgm('maze'); }
export function closeHome() { showing = false; cancelAnimationFrame(raf); root.classList.add('hidden'); root.classList.remove('on'); }
