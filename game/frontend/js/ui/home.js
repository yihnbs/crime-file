// 메인 화면 「WHO LIED?」: 게임을 켜면 처음 나온다. 어두운 방의 수사 보드. 전등이 가끔 깜빡이고, 밖을 지나는 경찰차 불빛이 벽을 훑는다.
// 그림은 640×360 도트 (design/art_v2/home.py, 로고는 logo.py 가 만든다)
import { swapped, tr } from '../i18n.js';
import { sfx, bgm } from '../audio.js';
import { langKey, langNote } from './language.js';

const W = 640; const H = 360;
const root = document.getElementById('home');
const g = root.querySelector('canvas').getContext('2d');
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const LOGO = [-20, 0];                                             // 로고 그림의 자리
const VILLAGE = [319, 201, 64, 58, 134, 92];                       // 보드에 꽂힌 마을 사진: 자리 x, y, 원본에서 자를 곳 x, y, w, h (home.py 의 PHOTOS)

const A = {}; const sweep = {};
const ready = (async () => {
  await Promise.all([['wall', 'home/wall'], ['logo', 'home/logo'], ['logoOff', 'home/logo_off'], ['dim', 'home/dim'], ['grin', 'cases/village_b']].map(async ([n, f]) => { const im = new Image(); im.src = `assets/${f}.png`; await im.decode(); A[n] = im; }));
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
let raf = 0; let t = 0; let showing = false; let passed = 0;

// ---------------------------------------------------------------- 켤 때 한 번: 「시작하려면 엔터를 누르세요」 → 손전등이 어두운 방을 훑고 전등이 켜지며 첫 화면이 나온다. 그동안 아무 키나 누르면 바로 나온다
// 손전등이 지나는 길 [초, x, y]. 소리(audio.js 의 torch)와 때가 맞아야 한다
const TORCH = [[0.45, 548, 286], [1, 548, 286], [1.55, 536, 120], [1.95, 536, 120], [2.5, 360, 96], [2.85, 360, 96], [3.3, 386, 254], [4.55, 386, 254], [5, 150, 60], [5.5, 60, 60], [6.1, 190, 62], [6.7, 140, 150]];
const LAMP = 6.85; const END = 7.5; const REACH = 84;                            // 전등이 켜지는 때, 끝나는 때, 불빛의 반지름
const dark = (s) => s < 0.45 || (s > 3.62 && s < 3.68) || (s > 3.74 && s < 3.8) || (s > 3.86 && s < 4.2);      // 손전등이 꺼져 있는 동안. 다시 켜지면 마을 사람들 눈이 빛난다
const lit = (s) => s >= LAMP && (s < LAMP + 0.07 || (s >= LAMP + 0.2 && s < LAMP + 0.3) || s >= LAMP + 0.42);
function spot(s) {
  const i = Math.max(1, TORCH.findIndex(([at]) => at >= s)); const a = TORCH[s >= TORCH.at(-1)[0] ? TORCH.length - 2 : i - 1]; const b = TORCH[s >= TORCH.at(-1)[0] ? TORCH.length - 1 : i];
  const k = Math.min(1, Math.max(0, (s - a[0]) / (b[0] - a[0]))); const e = k * k * (3 - 2 * k); const snap = (v) => Math.round(v / 4) * 4;
  return [snap(a[1] + (b[1] - a[1]) * e + Math.sin(s * 5.1) * 3), snap(a[2] + (b[2] - a[2]) * e + Math.sin(s * 3.7) * 3)];
}
const sheet = () => { const c = document.createElement('canvas'); c.width = W; c.height = H; return c.getContext('2d'); };
const d2 = sheet();
/** 손전등 불빛: 가장자리는 점 무늬로 흩어진다 */
function beam() {
  const c = document.createElement('canvas'); c.width = c.height = REACH * 2; const p = c.getContext('2d');
  for (let y = 0; y < REACH * 2; y++) for (let x = 0; x < REACH * 2; x++) if ((1 - Math.hypot(x - REACH, y - REACH) / REACH) * 2.6 > (B4[(y & 3) * 4 + (x & 3)] + 0.5) / 16) p.fillRect(x, y, 1, 1);
  return c;
}
let boot = true; let opened;
/** 시작 화면이 끝나면 풀린다. 무거운 준비는 그 뒤에 한다 */
export const settled = new Promise((r) => { opened = r; });
const bare = (e) => ['Meta', 'Control', 'Alt', 'Shift'].includes(e.key) || e.metaKey || e.ctrlKey;
/** 누를 때까지 기다린다. 누른 것은 메뉴로 넘어가지 않는다 */
function press(then) {
  const key = (e) => { if (bare(e)) return; e.preventDefault(); e.stopPropagation(); if (!e.repeat) go(); };
  const go = () => { off(); then(); }; const off = () => { document.removeEventListener('keydown', key, true); root.removeEventListener('pointerdown', go); };
  document.addEventListener('keydown', key, true); root.addEventListener('pointerdown', go); return off;
}
async function splash() {
  boot = false; if (!A.wall || swapped) { opened(); return; }
  const black = () => { g.fillStyle = '#04050d'; g.fillRect(0, 0, W, H); }; black(); root.classList.add('intro');
  const view = (logo) => { const c = sheet(); c.drawImage(A.wall, 0, 0); if (logo) c.drawImage(logo, ...LOGO); return c; };
  const room = view(A.logo); const unlit = view(A.logoOff);                                               // 손전등이 훑는 동안에는 로고의 전등도 꺼져 있다
  // 먼저 한 번 누르게 한다. 브라우저는 누르기 전까지 소리를 막는다
  const p = Object.assign(document.createElement('p'), { className: 'gate', textContent: tr('home.gate') }); root.append(p); await new Promise((r) => { press(r); }); p.remove(); sfx.press();
  const cone = beam(); const eyes = sheet(); eyes.drawImage(unlit.canvas, 0, 0); if (A.grin) { const [x, y, sx, sy, w, h] = VILLAGE; eyes.drawImage(A.grin, sx, sy, w, h, x, y, w, h); }
  sfx.torch(); const born = performance.now();                                                               // 소리가 멈추지 않으니 그림도 흐른 시간대로 간다
  await new Promise((done) => {
    let id = 0; const end = () => { cancelAnimationFrame(id); off(); done(); }; const off = press(() => { sfx.still(); end(); });
    const step = (now) => {
      const s = (now - born) / 1000; if (s >= END) { end(); return; } black();
      if (lit(s)) g.drawImage(room.canvas, 0, 0);
      else if (s < LAMP && !dark(s)) {
        const [x, y] = spot(s); d2.globalCompositeOperation = 'source-over'; d2.clearRect(0, 0, W, H); d2.drawImage(cone, x - REACH, y - REACH);
        d2.globalCompositeOperation = 'source-in'; d2.drawImage(s < 4 ? unlit.canvas : eyes.canvas, 0, 0); g.drawImage(d2.canvas, 0, 0);
      }
      id = requestAnimationFrame(step);
    };
    id = requestAnimationFrame(step);
  });
  opened();
}

function frame(now, last) {
  const dt = Math.min(0.05, (now - last) / 1000); t += dt;
  if (A.wall) {
    g.drawImage(A.wall, 0, 0);
    const f = t % 9; const off = (f > 6 && f < 6.07) || (f > 6.16 && f < 6.4);                                  // 전등이 깜빡. 그때만 마을 사람들 눈이 빛난다
    if (off && A.dim) { g.drawImage(A.dim, 0, 0); if (A.grin) { const [x, y, sx, sy, w, h] = VILLAGE; g.drawImage(A.grin, sx, sy, w, h, x, y, w, h); } }
    const lap = Math.floor((t + 11) / 13); if (lap > passed) { passed = lap; if (lap % 3 === 1) sfx.siren(5, 0.5); }            // 사이렌은 세 번에 한 번만, 멀리서
    const car = t % 13; if (sweep.blue && car > 2 && car < 7) {                                                  // 경찰차가 지나간다: 다가왔다가 멀어진다
      const near = 1 - Math.abs(car - 4.5) / 2.5; const turn = (t * 1.1) % 1; const k = Math.sin((turn % 0.5) * 2 * Math.PI) * near; const n = Math.floor(k * 3.99) - 1;
      if (n >= 0) g.drawImage(sweep[turn < 0.5 ? 'red' : 'blue'][Math.min(2, n)], 0, 0);
    }
    if (!off) for (const d of dust) { d.y += d.v * dt; if (d.y > H) d.y = 0; g.fillStyle = Math.sin(t * 0.6 + d.p) > 0.2 ? '#c79a6a' : '#6a4a42'; g.fillRect(Math.round(d.x + Math.sin(t * 0.3 + d.p) * 6), Math.round(d.y), 1, 1); }
    const logo = off ? A.logoOff : A.logo; if (logo) g.drawImage(logo, ...LOGO);                                // 로고의 전등도 같이 깜빡인다
  }
  raf = requestAnimationFrame((n) => frame(n, now));
}

/** items: [{id, label, note, ask, off}] (off = 흐리게, 못 고름). start = 처음에 골라 둘 것의 id. 메뉴를 띄우고 고른 것의 id를 돌려준다. 방향키로 옮기고 Space·Enter로 고른다. ask가 있으면 두 번 눌러야 한다. side 는 메뉴보다 먼저 키를 받는다 */
export function choose(root, items, start = null, side = null) {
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
      if (side?.(e)) return;                                       // 메뉴 옆의 것(LANGUAGE 쪽지)을 고르는 중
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
  langNote(root); const chosen = choose(root, items, start, langKey);
  await wait(50); root.classList.add('on'); root.classList.remove('intro');
  return chosen;
}
/** 첫 클릭이나 키 입력 전에는 브라우저가 소리를 막는다. 풀렸을 때 메인 화면이면 다시 튼다 */
export function homeSound() { if (showing) bgm('maze'); }
export function closeHome() { showing = false; sfx.still(); cancelAnimationFrame(raf); root.classList.add('hidden'); root.classList.remove('on'); }
