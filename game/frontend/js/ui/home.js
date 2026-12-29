// 메인 화면 「크라임 파일」: 게임을 켜면 처음 나온다. 어두운 방의 수사 보드. 전등이 가끔 깜빡이고, 밖을 지나는 경찰차 불빛이 벽을 훑는다.
// 그림은 640×360 도트 (design/art_v2/home.py, 로고는 logo.py, 켤 때 나오는 테이프는 lines.py 가 만든다)
import { sfx, bgm } from '../audio.js';

const W = 640; const H = 360;
const root = document.getElementById('home');
const g = root.querySelector('canvas').getContext('2d');
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const LOGO = [-20, 2];                                             // 로고 세 장(뒤 테이프, 글자, 앞 테이프)의 제자리. 테이프의 왼쪽 끝은 화면 밖이다
const VILLAGE = [319, 201, 64, 58, 134, 92];                       // 보드에 꽂힌 마을 사진: 자리 x, y, 원본에서 자를 곳 x, y, w, h (home.py 의 PHOTOS)

const A = {}; const sweep = {};
const load = async (n, f) => { const im = new Image(); im.src = `assets/${f}.png`; await im.decode(); A[n] = im; };
const lines = (async () => { const l = await (await fetch('assets/home/lines.json')).json(); await Promise.all(l.map((_, i) => load(`line${i}`, `home/line_${i}`))); return l; })().catch((e) => { console.warn('테이프 그림을 못 불러왔다', e); return []; });
const ready = (async () => {
  await Promise.all([['wall', 'home/wall'], ['logo', 'home/logo'], ['back', 'home/tape_back'], ['front', 'home/tape_front'], ['dim', 'home/dim'], ['grin', 'cases/village_b']].map(([n, f]) => load(n, f)));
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

// ---------------------------------------------------------------- 켤 때 한 번: 「시작하려면 엔터를 누르세요」 → 폴리스 라인이 화면을 가득 막는다 → 가운데가 찢어지고 수사 보드가 드러난다. 아무 키나 누르면 건너뛴다
// 테이프마다 [붙기 시작, 다 붙음] (초). 처음 두 줄은 천천히, 갈수록 몰아친다. 마지막이 게임 이름
const STICK = [[0.3, 0.62], [0.72, 1.0], [1.08, 1.3], [1.34, 1.53], [1.53, 1.7], [1.68, 1.84], [1.81, 1.96], [1.93, 2.07], [2.04, 2.17], [2.14, 2.27], [2.45, 2.72]];
const RIP = 3.25; const DONE = 3.95;                                             // 멈춰 있다가 찢어진다 · 끝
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
/** 굴러가는 테이프 뭉치 (도트로 찍은 동그라미) */
function roll(cx, cy, big, spin) {
  for (let y = -big - 1; y <= big + 1; y++) for (let x = -big - 1; x <= big + 1; x++) {
    const r = Math.hypot(x, y); if (r > big + 0.8 || r < big / 3) continue;
    const a = Math.atan2(y, x) - spin; const mark = Math.cos(a * 3) > 0.86;      // 도는 게 보이도록 무늬 세 줄
    g.fillStyle = r > big - 0.4 || r < big / 3 + 1 ? '#120c18' : r < big / 2 ? '#6b4a34' : mark ? '#a87f0e' : (r | 0) % 3 ? '#efc21c' : '#d3a514'; g.fillRect(cx + x, cy + y, 1, 1);
  }
}
/** 테이프 한 줄을 k(0~1)만큼. 짝수는 왼쪽에서, 홀수는 오른쪽에서 온다. 끝에 뭉치가 달려 있다 */
function stick(l, im, i, k) {
  if (k >= 1) { g.drawImage(im, 0, l.top); return; }
  const p = k ** 1.2; const big = Math.round(Math.min(34, l.wide * 0.5)); const run = Math.round(p * (W + big * 2)) - big; const x = i % 2 ? W - run : run; const q = Math.min(1, Math.max(0, x / W));
  const n = Math.min(W, Math.max(0, run)); if (n) g.drawImage(im, i % 2 ? W - n : 0, 0, n, im.height, i % 2 ? W - n : 0, l.top + Math.round(Math.sin(k * 60)), n, im.height);
  roll(x, Math.round(l.y0 + (l.y1 - l.y0) * q), big, (i % 2 ? -1 : 1) * p * 20);
}
/** 찢어진 두 조각. 찢긴 자리는 들쭉날쭉하고 줄마다 다르다 */
function halves(im, i) {
  const at = W / 2 + ((i * 71) % 130) - 65; const h = im.height;
  const cut = Array.from({ length: Math.ceil(h / 2) }, (_, y) => at + Math.round(Math.sin(y * 0.55 + i) * 7 + ((y * 37 + i * 13) % 9)));
  return [0, 1].map((side) => { const c = document.createElement('canvas'); c.width = W; c.height = h; const p = c.getContext('2d'); cut.forEach((x, y) => (side ? p.drawImage(im, x, y * 2, W - x, 2, x, y * 2, W - x, 2) : p.drawImage(im, 0, y * 2, x, 2, 0, y * 2, x, 2))); return c; });
}
/** 화면 끝에 붙은 채로 툭 늘어지며 떨어진다 */
function drop(l, two, k) {
  const e = k * k; two.forEach((c, side) => { const d = side ? -1 : 1; const px = side ? W : 0; const py = side ? l.y1 : l.y0; g.save(); g.translate(px - d * 220 * e, py + 170 * e); g.rotate(d * 1.2 * e); g.drawImage(c, -px, l.top - py); g.restore(); });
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
  boot = false; const L = await lines; if (!A.wall || L.length !== STICK.length) { opened(); return; }
  g.imageSmoothingEnabled = false; const black = () => { g.fillStyle = '#04050d'; g.fillRect(0, 0, W, H); }; black(); root.classList.add('intro');
  const ims = L.map((_, i) => A[`line${i}`]); const torn = ims.map(halves); const last = L.length - 1; const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const room = sheet(); room.drawImage(A.wall, 0, 0); for (const n of ['back', 'logo', 'front']) if (A[n]) room.drawImage(A[n], ...LOGO);
  // 먼저 한 번 누르게 한다. 브라우저는 누르기 전까지 소리를 막는다
  const p = Object.assign(document.createElement('p'), { className: 'gate', textContent: '시작하려면 엔터를 누르세요' }); root.append(p); await new Promise((r) => { press(r); }); p.remove(); sfx.press();
  await new Promise((done) => {
    let s = 0; let id = 0; let heard = 0; let ripped = false;
    const end = () => { cancelAnimationFrame(id); off(); done(); }; const off = press(end);
    const step = (now, before) => {
      s += Math.min(0.05, (now - before) / 1000); if (s >= DONE) { end(); return; }
      if (!ripped && s >= RIP) { ripped = true; sfx.rip(); }
      black(); const fade = part(s, [RIP, RIP + 0.3]); if (fade > 0) g.drawImage(sift(room.canvas, fade), 0, 0);
      if (calm) {                                                                // 움직임 줄이기: 이름이 적힌 한 줄만 나왔다가 사라진다
        const k = Math.min(part(s, [0.3, 0.7]), 1 - fade); if (k > 0) { if (!heard) { heard = 1; sfx.tape(0.3); } const c = sheet(); c.drawImage(ims[last], 0, L[last].top); g.drawImage(sift(c.canvas, k), 0, 0); }
      } else {
        const hit = s - STICK[last][1]; g.save(); if (hit > 0 && hit < 0.16) g.translate(0, hit < 0.05 ? 4 : hit < 0.1 ? -2 : 1);      // 마지막 줄이 붙는 순간 화면이 쿵
        L.forEach((l, i) => {
          if (s < STICK[i][0]) return; if (heard <= i) { heard = i + 1; sfx.tape(STICK[i][1] - STICK[i][0]); }
          const k = part(s, [RIP + (last - i) * 0.012, DONE - 0.12 + (last - i) * 0.012]); if (k > 0) drop(l, torn[i], k); else stick(l, ims[i], i, part(s, STICK[i]));
        });
        g.restore();
      }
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
