// 메인 화면 「크라임 파일」: 게임을 켜면 처음 나온다. 어두운 방의 수사 보드. 전등이 가끔 깜빡이고, 밖을 지나는 경찰차 불빛이 벽을 훑는다.
// 그림은 640×360 도트 (design/art_v2/home.py, 로고는 logo.py 가 만든다)
import { audible, sfx, bgm } from '../audio.js';

const W = 640; const H = 360;
const root = document.getElementById('home');
const g = root.querySelector('canvas').getContext('2d');
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const LOGO = [-20, 2];                                             // 로고 세 장(뒤 테이프, 글자, 앞 테이프)의 제자리. 테이프의 왼쪽 끝은 화면 밖이다
const VILLAGE = [319, 201, 64, 58, 134, 92];                       // 보드에 꽂힌 마을 사진: 자리 x, y, 원본에서 자를 곳 x, y, w, h (home.py 의 PHOTOS)

const A = {}; const sweep = {};
const ready = (async () => {
  await Promise.all([['wall', 'home/wall'], ['logo', 'home/logo'], ['back', 'home/tape_back'], ['front', 'home/tape_front'], ['dim', 'home/dim'], ['grin', 'cases/village_b']].map(async ([n, f]) => { const im = new Image(); im.src = `assets/${f}.png`; await im.decode(); A[n] = im; }));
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

// ---------------------------------------------------------------- 켤 때 한 번: 까만 화면 가운데에 글자가 떠오르고, 폴리스 라인 두 줄이 지이익 붙는다. 그다음 로고가 제자리로 가면서 방이 보인다. 아무 키나 누르면 건너뛴다
const RISE = [0.3, 0.95]; const MOVE = [3.05, 3.8]; const ROOM = [3.2, 4];      // 초
// 테이프가 붙는 길. 양 끝과 처짐은 logo.py 의 BACK · FRONT 와 같다. 뒤 테이프는 오른쪽에서, 앞 테이프는 왼쪽에서 온다
const TAPES = [{ n: 'back', at: [1.15, 1.65], from: [306, 41], to: [14, 191] }, { n: 'front', at: [1.95, 2.55], from: [10, 101], to: [308, 133] }];
const SAG = 3; const ROLL = 15;                                                  // 처짐 · 테이프 뭉치의 반지름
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
function roll(cx, cy, spin) {
  for (let y = -ROLL - 1; y <= ROLL + 1; y++) for (let x = -ROLL - 1; x <= ROLL + 1; x++) {
    const r = Math.hypot(x, y); if (r > ROLL + 0.8 || r < 5) continue;
    const a = Math.atan2(y, x) - spin; const mark = Math.cos(a * 3) > 0.86;      // 도는 게 보이도록 무늬 세 줄
    g.fillStyle = r > ROLL - 0.4 || r < 6 ? '#120c18' : r < 8 ? '#6b4a34' : mark ? '#9a6a24' : (r | 0) % 3 ? '#cf972d' : '#b98228'; g.fillRect(cx + x, cy + y, 1, 1);
  }
}
/** 테이프 한 줄. 붙은 데까지만 보이고, 끝에 뭉치가 달려 있다. 다 붙으면 뭉치는 뜯겨서 화면 밖으로 굴러간다 */
function stick(tape, s, x0, y0) {
  const [a, b] = tape.at; if (s < a) return; const im = A[tape.n]; const { from, to } = tape; const way = Math.sign(to[0] - from[0]);
  const k = (s - a) / (b - a); const p = k < 1 ? k ** 1.25 : k * 1.25 - 0.25; const x = from[0] + (to[0] - from[0]) * p; const q = Math.min(1, p);
  const w = way > 0 ? Math.min(im.width, Math.round(x)) : im.width; const l = way > 0 ? 0 : Math.max(0, Math.round(x)); const jolt = k < 1 ? Math.round(Math.sin(s * 170)) : 0;
  if (w > l) g.drawImage(im, l, 0, w - l, im.height, x0 + l, y0 + (k < 1 && Math.abs(jolt) ? jolt : 0), w - l, im.height);
  const fall = Math.max(0, k - 1); if (fall < 2.5) roll(Math.round(x0 + x), Math.round(y0 + from[1] + (to[1] - from[1]) * p + SAG * 4 * q * (1 - q) + fall * fall * 90), way * p * 16);
}
let boot = true; let opened;
/** 로고 화면이 끝나면 풀린다. 무거운 준비는 그 뒤에 한다 */
export const settled = new Promise((r) => { opened = r; });
const bare = (e) => ['Meta', 'Control', 'Alt', 'Shift'].includes(e.key) || e.metaKey || e.ctrlKey;
/** 누를 때까지 기다린다. 누른 것은 메뉴로 넘어가지 않는다 */
function press(then) {
  const key = (e) => { if (bare(e)) return; e.preventDefault(); e.stopPropagation(); if (!e.repeat) go(); };
  const go = () => { off(); then(); }; const off = () => { document.removeEventListener('keydown', key, true); root.removeEventListener('pointerdown', go); };
  document.addEventListener('keydown', key, true); root.addEventListener('pointerdown', go); return off;
}
async function splash() {
  boot = false; if (!['wall', 'logo', 'back', 'front'].every((n) => A[n])) { opened(); return; }
  g.fillStyle = '#04050d'; g.fillRect(0, 0, W, H); root.classList.add('intro');
  if (!(await audible())) {                                                      // 소리가 막혀 있으면 한 번 누르게 한다. 그래야 테이프 소리가 난다
    const p = Object.assign(document.createElement('p'), { className: 'gate', textContent: '아무 키나 누르세요' }); root.append(p); await new Promise((r) => { press(r); }); p.remove();
  }
  const from = [Math.round((W - A.logo.width) / 2), Math.round((H - A.logo.height) / 2)]; const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  await new Promise((done) => {
    let s = 0; let id = 0; const heard = new Set();
    const end = () => { cancelAnimationFrame(id); off(); done(); }; const off = press(end);
    const step = (now, last) => {
      s += Math.min(0.05, (now - last) / 1000); if (s >= ROOM[1]) { end(); return; }
      g.fillStyle = '#04050d'; g.fillRect(0, 0, W, H);
      const room = part(s, ROOM); if (room > 0) g.drawImage(sift(A.wall, room), 0, 0);
      const m = part(s, MOVE); const e = calm ? Math.round(m) : m < 0.5 ? 4 * m ** 3 : 1 - (2 - 2 * m) ** 3 / 2; let [x, y] = from.map((v, i) => Math.round(v + (LOGO[i] - v) * e));
      for (const t of TAPES) { if (s >= t.at[0] && !heard.has(t)) { heard.add(t); sfx.tape(t.at[1] - t.at[0]); } const hit = s - t.at[1]; if (!calm && hit > 0 && hit < 0.14) y += hit < 0.07 ? 2 : -1; }      // 다 붙는 순간 로고가 툭 흔들린다
      const tape = (t) => { if (calm) { if (s >= t.at[0]) g.drawImage(A[t.n], x, y); } else stick(t, s, x, y); };
      tape(TAPES[0]); if (s > RISE[0]) g.drawImage(sift(A.logo, part(s, RISE)), x, y); tape(TAPES[1]);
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
