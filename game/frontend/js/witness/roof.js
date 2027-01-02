// 기억 속 옥상: 되찾은 기억만큼만 밝은 그날 밤의 옥상을 걷는다. 그림은 기억 M1 이고, 인물도 같은 크기의 점이다.
// 기억이 돌아올 때마다 살펴볼 자리가 늘고, 본 것은 수첩에 적힌다. 새 단서는 없다. 안 가 봐도 이야기는 끝까지 간다. 무엇이 밝은지는 되찾은 기억(store.state.clues)만 보고 정한다.
import { LANG, tr } from '../i18n.js';
import { store } from '../api.js';
import { sfx } from '../audio.js';
import { witness } from './api.js';
import { voice } from '../voice.js';
import { print } from './match.js';

const W = 640; const H = 360; const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const root = document.getElementById('roof'); const g = root.querySelector('canvas').getContext('2d'); const say = root.querySelector('p'); const tag = root.querySelector('b'); const count = root.querySelector('.count');
const FLOOR = [[42, 257], [165, 258], [306, 257], [560, 350], [178, 352], [168, 300], [96, 272], [42, 266]];
// by: 어느 기억이 밝히나 · until: 그 기억이 오면 없어진다 · light: 밝은 곳 [x, y, 반지름]
const SPOTS = [
  { id: 'rail', by: 'M1', until: 'M7', x: 372, y: 290, light: [385, 250, 74] },
  { id: 'puddle', by: 'M1', x: 252, y: 332, light: [252, 322, 50] },
  { id: 'quarrel', by: 'M2', x: 232, y: 272, light: [208, 210, 84], art: ['m2'] },
  { id: 'laundry', by: 'M2', x: 132, y: 268, light: [126, 214, 52] },
  { id: 'button', by: 'M5', x: 432, y: 318, light: [432, 300, 58], art: ['m5'] },
  { id: 'edge', by: 'M3', x: 502, y: 336, light: [512, 292, 58] },
  { id: 'below', by: 'M6', x: 328, y: 280, light: [328, 236, 54] },
  { id: 'lay', by: 'M7', x: 372, y: 292, light: [385, 262, 84], art: ['m7'] },
  { id: 'door', by: 'M8', x: 72, y: 264, light: [56, 208, 92] },
];
const has = (m) => store.state.clues.some((c) => c.id === m); const spots = () => SPOTS.filter((s) => has(s.by) && !has(s.until));
/** 이 기억이 옥상의 어느 자리를 밝히나 */
export const lights = (m) => SPOTS.some((s) => s.by === m);

const noted = (id) => store.state.roof.includes(id);
const tally = () => { const all = spots(); count.textContent = tr('roof.count', all.filter((s) => noted(s.id)).length, all.length); };
const inside = (x, y) => { let c = false; FLOOR.forEach(([a, b], i) => { const [p, q] = FLOOR.at(i - 1); if ((b > y) !== (q > y) && x < ((p - a) * (y - b)) / (q - b) + a) c = !c; }); return c; };
const cache = {}; const load = (src) => (cache[src] ||= (async () => { const im = new Image(); im.src = `assets/${src}.png`; await im.decode(); return im; })());
const mask = document.createElement('canvas'); mask.width = W / 2; mask.height = H / 2; const mg = mask.getContext('2d'); const shade = mg.createImageData(W / 2, H / 2);
const drops = Array.from({ length: 90 }, () => ({ x: Math.random() * W, y: Math.random() * H, v: 420 + Math.random() * 260 }));
let raf = 0; let done = null; let bg = null; let body = null; let me = null; let goal = null; let near = null; let fresh = null; let born = 0; let views = []; let shown = null; let line = 0; let hurry = false; let typing = false; const keys = new Set();

function dark(t) {
  const L = [[me.x, me.y - 40, 66, 1], ...spots().map((s) => [s.light[0], s.light[1], s.light[2] * (s.by === fresh ? Math.min(1, (t - born) / 1100) : 1), 1])];
  if (has('M8')) for (let i = 0; i < 8; i++) L.push([74 + i * 40, 262 + i * 5, 30 * (fresh === 'M8' ? Math.max(0, Math.min(1, (t - born - 700 - i * 130) / 300)) : 1), 0.7]);
  for (let y = 0; y < H / 2; y++) for (let x = 0; x < W / 2; x++) {
    let b = 0; for (const [a, c, r, s] of L) if (r > 1) { const d = 1 - Math.hypot(x * 2 - a, (y * 2 - c) * 1.15) / r; if (d > 0) b = Math.max(b, Math.min(1, d * 1.9) * s); }
    const i = (y * W / 2 + x) * 4; shade.data[i] = 4; shade.data[i + 1] = 7; shade.data[i + 2] = 15; shade.data[i + 3] = [222, 150, 74, 0][Math.min(3, Math.floor(b * 3 + (B4[(y & 3) * 4 + (x & 3)] + 0.5) / 16))];
  }
  mg.putImageData(shade, 0, 0);
}
/** 열린 문과, 거기서 난간까지 이어진 발자국 */
function opened(t) {
  const past = fresh === 'M8' ? t - born : 1e9;
  g.fillStyle = '#171311'; g.fillRect(31, 156, 44, 98); g.fillStyle = '#3a2c20'; for (let y = 200; y < 254; y += 9) g.fillRect(31, y, 44, 3); g.fillStyle = '#f0c878'; g.fillRect(48, 146, 10, 4);
  g.fillStyle = '#d99f52'; for (let y = 150; y < 268; y += 2) for (let x = 24; x < 84; x += 2) if ((1 - (y - 150) / 118) * 7 > B4[(y / 2 & 3) * 4 + (x / 2 & 3)] && Math.abs(x - 53) < 8 + (y - 150) * 0.3) g.fillRect(x, y, 1, 1);
  g.fillStyle = '#26333d'; g.fillRect(75, 154, 9, 104 * Math.min(1, past / 700));
  for (let i = 0; i < 9; i++) if (past > 700 + i * 130) print(g, { x: 80 + i * 33, y: 262 + i * 3.6 + (i % 2) * 6, a: 1.68, kind: 'wet' }, 0.2, '#cfe0e8');
}
function walk(dt) {
  let dx = (keys.has('ArrowRight') || keys.has('KeyD') ? 1 : 0) - (keys.has('ArrowLeft') || keys.has('KeyA') ? 1 : 0); let dy = (keys.has('ArrowDown') || keys.has('KeyS') ? 1 : 0) - (keys.has('ArrowUp') || keys.has('KeyW') ? 1 : 0);
  if (dx || dy) goal = null; else if (goal) { dx = goal.x - me.x; dy = goal.y - me.y; if (Math.hypot(dx, dy) < 4) { const look = goal.look; goal = null; if (look) act(); return; } }
  if (shown || say.textContent || !(dx || dy)) { me.t = 0; return; }
  const v = 92 * dt / Math.hypot(dx, dy); const x = me.x + dx * v; const y = me.y + dy * v * (goal ? 1 : 0.7); const from = [me.x, me.y]; if (inside(x, me.y)) me.x = x; if (inside(me.x, y)) me.y = y;
  if (goal && Math.hypot(me.x - from[0], me.y - from[1]) < v * 0.2) goal = null;                                  // 막혔으면 그만 걷는다
  const was = Math.floor(me.t * 3.5); me.t += dt; if (Math.floor(me.t * 3.5) !== was) sfx.step();
  if (Math.abs(dx) > Math.abs(dy) * 0.6) { me.row = 1; me.flip = dx < 0; } else me.row = dy > 0 ? 0 : 2;
}
function frame(t, last) {
  const dt = Math.min(0.05, (t - last) / 1000); walk(dt); if (!done) return; g.imageSmoothingEnabled = false; const k = Math.round; near = null;
  if (shown) g.drawImage(shown, 0, 0);
  else {
    g.drawImage(bg, 0, 0); if (has('M8')) opened(t);
    if (has('M5')) { g.fillStyle = '#8a5a34'; g.fillRect(430, 312, 5, 3); g.fillStyle = (t / 500 | 0) % 2 ? '#e9c08a' : '#b57c4a'; g.fillRect(431, 312, 2, 1); }
    if (has('M7')) { g.fillStyle = '#4c5a63'; for (let y = 0; y < 18; y += 2) for (let x = 0; x < 74; x += 2) if (((x - 37) / 37) ** 2 + ((y - 9) / 9) ** 2 < 1 && (x + y) % 4) g.fillRect(352 + x, 284 + y + k(x / 6), 2, 2); }
    g.fillStyle = 'rgba(4, 7, 15, .5)'; g.fillRect(k(me.x) - 9, k(me.y) - 2, 18, 4); g.fillRect(k(me.x) - 13, k(me.y) - 1, 26, 2);
    g.save(); g.translate(k(me.x), k(me.y) - 91); if (me.flip && me.row === 1) g.scale(-1, 1); g.drawImage(body, (me.t ? [1, 0, 2, 0][Math.floor(me.t * 7) % 4] : 0) * 60, me.row * 93, 60, 93, -30, 0, 60, 93); g.restore();
    dark(t); g.drawImage(mask, 0, 0, W, H);
    for (const s of spots()) if (!noted(s.id)) { const b = (t / 260 + s.x) % 8 | 0; if (b < 4) { const r = b % 3; g.fillStyle = '#f0c878'; g.fillRect(s.x - r, s.y - 12, r * 2 + 1, 1); g.fillRect(s.x, s.y - 12 - r, 1, r * 2 + 1); } }      // 아직 안 살펴본 자리
    near = spots().map((s) => [Math.hypot(s.x - me.x, (s.y - me.y) * 1.5), s]).filter(([d]) => d < 34).sort((a, b) => a[0] - b[0])[0]?.[1] ?? null;
  }
  g.fillStyle = 'rgba(190, 214, 240, .34)'; for (const d of drops) { d.y += d.v * dt; d.x -= d.v * 0.22 * dt; if (d.y > H) { d.y = -10; d.x = Math.random() * (W + 80); } g.fillRect(k(d.x), k(d.y), 1, 4); g.fillRect(k(d.x) - 1, k(d.y) + 4, 1, 4); }
  const name = near && !say.textContent ? tr(`roof.${near.id}`) : ''; if (tag.textContent !== name) tag.textContent = name; if (name) { tag.style.left = `${near.x / W * 100}%`; tag.style.top = `${(near.y - 116) / H * 100}%`; }
  root.classList.toggle('near', !!name);
  raf = requestAnimationFrame((n) => frame(n, t));
}

/** 한 자리에서 보이는 것: [그림, 글] 여러 장. 엎드린 자리에서는 문 앞에 선 사람까지 보인다 */
const seen = (s) => (s.id === 'lay' && has('M8') ? [['m8a', 'roof.lay.seen'], ['m8', 'roof.lay.step']] : [[s.art?.[0], `roof.${s.id}.text`]]);
async function show([art, key]) {
  const mine = ++line; shown = art ? await load(`witness/${art}`) : null; if (mine !== line) return; if (art === 'm8') sfx.bang(); else if (art) sfx.recall();
  const text = tr(key); const v = voice(null, 'normal'); typing = true; hurry = false;
  for (let i = 0; i < text.length && !hurry; i++) { say.textContent = text.slice(0, i + 1); v.speak(text, i); await new Promise((r) => { setTimeout(r, v.wait(text, i)); }); if (mine !== line) return; }
  say.textContent = text; typing = false; root.classList.add('ready');
}
function act() {
  if (typing) { hurry = true; return; }
  root.classList.remove('ready'); if (views.length) { sfx.click(); show(views.shift()); return; }
  if (say.textContent) { sfx.click(); line++; shown = null; say.textContent = ''; return; }
  if (near) { sfx.lean(); goal = null; keys.clear(); views = seen(near); show(views.shift()); const { id } = near; if (!noted(id)) witness.rooftop(id).then(() => { if (!done) return; sfx.tick(); tally(); count.textContent += ` · ${tr('roof.noted')}`; }).catch(() => {}); }
}
function leave() { line++; typing = false; views = []; shown = null; cancelAnimationFrame(raf); keys.clear(); sfx.close(); root.classList.add('hidden'); root.classList.remove('ready', 'near'); const d = done; done = null; d?.(); }

export const roofOpen = () => !root.classList.contains('hidden');
/** 옥상 그림의 어디에 서 있나 (폭의 0~1). 세워 든 휴대폰이 그쪽을 비춘다 */
export const roofAt = () => (shown ? 0.5 : me.x / W);
/** 옥상에 선다. memory = 방금 되찾은 기억. 그 자리가 천천히 밝아진다. 눈을 뜨면 끝난다 */
export async function roof(memory = null) {
  [bg, body] = await Promise.all([load('witness/m1'), load('spr_yeoreum_fine')]);
  fresh = memory; born = performance.now() + 400; me = { x: 300, y: 300, row: 0, flip: false, t: 0 }; goal = null; say.textContent = ''; tag.textContent = ''; tally();
  root.lang = LANG.id; root.classList.remove('hidden'); sfx.open(); if (memory === 'M8') setTimeout(() => { if (done) sfx.steps(); }, 1100);
  const p = new Promise((r) => { done = r; }); cancelAnimationFrame(raf); raf = requestAnimationFrame((t) => frame(t, t)); return p;
}

addEventListener('keydown', (e) => {
  if (!roofOpen()) return; e.stopImmediatePropagation(); if (e.metaKey || e.ctrlKey) return;
  if (/^(Arrow|Key[WASD]$)/.test(e.code)) { e.preventDefault(); keys.add(e.code); } else if (e.code === 'Space' || e.key === 'Enter') { e.preventDefault(); if (!e.repeat) act(); } else if (e.key === 'Escape' && !e.repeat) { e.preventDefault(); leave(); }
}, true);
addEventListener('keyup', (e) => keys.delete(e.code), true); addEventListener('blur', () => keys.clear());
root.addEventListener('click', (e) => {
  if (e.target.closest('button')) { leave(); return; } if (say.textContent) { act(); return; }
  const r = root.getBoundingClientRect(); const x = (e.clientX - r.left) / r.width * W; const y = (e.clientY - r.top) / r.height * H; const s = spots().find((q) => Math.hypot(q.light[0] - x, q.light[1] - y) < q.light[2] * 0.6);
  goal = s ? { x: s.x, y: s.y, look: true } : inside(x, y) ? { x, y } : null;
});
