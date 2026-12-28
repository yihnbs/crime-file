// 기억이 돌아오는 화면: 640×360 도트 그림이 점 무늬로 떠오르고, 비가 내리고, 한 줄씩 말이 찍힌다. 결말 그림도 여기서 튼다.
// 그림: assets/witness/ (design/art_v2/memories.py)
import { sfx } from '../audio.js';
import { voice } from '../voice.js';
import { shake } from '../ui/fx.js';
import { settings } from '../settings.js';

const W = 640; const H = 360;
const root = document.getElementById('film'); const g = root.querySelector('canvas').getContext('2d', { willReadFrequently: true }); const text = root.querySelector('p'); const title = root.querySelector('b');
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const cache = {};
const load = (n) => (cache[n] ||= (async () => { const im = new Image(); im.src = `assets/witness/${n}.png`; await im.decode(); return im; })().catch(() => null));
/** 자주 볼 그림을 미리 받는다 */
export const preload = () => ['m1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'm8', 'm8a', 'end_bruise'].forEach(load);

// 줄마다 무엇이 보이나: [몇 번째 줄부터, 그림, 효과]. 그림 'black' 은 까만 화면
const CUTS = {
  M1: [[0, 'm1']], M2: [[0, 'm2'], [1, 'm2', 'shake']], M4: [[0, 'm4']], M5: [[0, 'm5'], [1, 'm5', 'cut']],
  M3: [[0, 'm3'], [2, 'm3', 'shake'], [3, 'black', 'cut']],
  M6: [[0, 'm6'], [1, 'm6', 'shake']],
  M7: [[0, 'm3'], [1, 'black', 'cut'], [2, 'm7', 'recall']],                         // 3번과 같은 그림에서 시작해 뒤로 물러난다
  M8: [[0, 'm8a'], [2, 'm8a', 'step'], [3, 'm8', 'stomp'], [4, 'black', 'cut']],
  hold: [[0, 'm7']], visitor: [[0, 'visitor']], bruise: [[0, 'end_bruise']],
};
const RAIN = { m1: 1, m2: 1, m3: 0.6, m5: 0.6, m6: 0.8, m7: 1, m8: 0.6, m8a: 1 };
const drops = Array.from({ length: 90 }, () => ({ x: Math.random() * W, y: Math.random() * H, v: 420 + Math.random() * 260 }));

let raf = 0; let now = null; let old = null; let mix = 1; let typed = ''; let next = null; let hurry = null;

/** 병실 문을 등지고 선 그림자 (임시 그림. 진짜 그림 w_end_visitor 가 들어오면 CUTS 의 'visitor' 를 'end_visitor' 로 바꾼다) */
async function visitor() {
  const c = document.createElement('canvas'); c.width = W; c.height = H; const p = c.getContext('2d');
  p.fillStyle = '#0a1620'; p.fillRect(0, 0, W, H); p.fillStyle = '#12303a'; p.fillRect(0, 0, W, 236); p.fillStyle = '#0c2229'; p.fillRect(0, 226, W, 10);
  p.fillStyle = '#04080c'; p.fillRect(236, 34, 168, 202); p.fillStyle = '#f2fff8'; p.fillRect(244, 42, 152, 194);
  p.fillStyle = 'rgba(214, 246, 236, .6)'; for (let y = 236; y < H; y += 2) for (let x = 0; x < W; x += 2) { const half = 76 + (y - 236) * 0.9; const k = 1 - (y - 236) / 150 - Math.max(0, Math.abs(x - 320) - half) / 26; if (k > (B4[((y >> 1) & 3) * 4 + ((x >> 1) & 3)] + 0.5) / 16) p.fillRect(x, y, 2, 2); }
  const s = new Image(); s.src = 'assets/spr_mansu_fine.png'; await s.decode(); const m = document.createElement('canvas'); m.width = 60; m.height = 85; const q = m.getContext('2d'); q.drawImage(s, 0, 0, 60, 85, 0, 0, 60, 85); q.globalCompositeOperation = 'source-in'; q.fillStyle = '#050a10'; q.fillRect(0, 0, 60, 85);
  p.imageSmoothingEnabled = false; p.drawImage(m, 260, 82, 120, 170); p.fillStyle = '#050a10'; p.fillRect(344, 222, 18, 22); p.fillRect(348, 214, 10, 8);
  return c;
}

const layer = document.createElement('canvas'); layer.width = W; layer.height = H; const lg = layer.getContext('2d');
const HOLES = Array.from({ length: 17 }, (_, k) => { const c = document.createElement('canvas'); c.width = c.height = 8; const p = c.getContext('2d'); for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) if (B4[y * 4 + x] < k) p.fillRect(x * 2, y * 2, 2, 2); return c; });

function frame(t, last) {
  const dt = Math.min(0.05, (t - last) / 1000); mix = Math.min(1, mix + dt / 0.7);
  g.globalCompositeOperation = 'source-over'; g.fillStyle = '#04060f'; g.fillRect(0, 0, W, H); if (old?.im && mix < 1) g.drawImage(old.im, 0, 0);
  if (now?.im) {                                                                       // 점 무늬로 떠오른다
    if (mix >= 1) g.drawImage(now.im, 0, 0);
    else { lg.globalCompositeOperation = 'source-over'; lg.clearRect(0, 0, W, H); lg.drawImage(now.im, 0, 0); lg.globalCompositeOperation = 'destination-in'; lg.fillStyle = lg.createPattern(HOLES[Math.round(mix * 16)], 'repeat'); lg.fillRect(0, 0, W, H); g.drawImage(layer, 0, 0); }
  } else if (mix < 1) { g.fillStyle = `rgba(4, 6, 15, ${Math.round(mix * 6) / 6})`; g.fillRect(0, 0, W, H); }
  const k = RAIN[now?.name] ?? 0;
  if (k) { g.fillStyle = 'rgba(190, 214, 240, .42)'; drops.forEach((d, i) => { d.y += d.v * dt; d.x -= d.v * 0.22 * dt; if (d.y > H) { d.y = -10; d.x = Math.random() * (W + 80); } if (i < drops.length * k) { const x = Math.round(d.x); const y = Math.round(d.y); g.fillRect(x, y, 1, 4); g.fillRect(x - 1, y + 4, 1, 4); } }); }
  if (now?.name === 'm4') chat();
  raf = requestAnimationFrame((n) => frame(n, t));
}

/** 휴대폰 화면: 위쪽은 비어 있고 내가 친 말만 있다 */
function chat() {
  g.font = '15px Galmuri14'; g.textBaseline = 'top'; g.fillStyle = '#33415e'; g.fillText('다인이', 236, 52);
  if (!typed) return;
  const w = Math.ceil(g.measureText(typed).width) + 16; g.fillStyle = '#ffd95e'; g.fillRect(404 - w, 236, w, 26); g.fillRect(402, 240, 6, 6); g.fillStyle = '#141a33'; g.fillText(typed, 412 - w, 242);
}

async function show(name, fx) {
  if (name !== now?.name) { old = now; const im = name === 'black' ? null : name === 'visitor' ? await visitor() : await load(name); now = { name, im }; mix = fx === 'cut' || fx === 'stomp' || fx === 'step' ? 1 : 0; }
  if (fx === 'shake') { shake(); sfx.heart(); } else if (fx === 'cut') sfx.cut(); else if (fx === 'recall') sfx.recall(); else if (fx === 'step') sfx.steps(); else if (fx === 'stomp') { sfx.bang(); shake(); }
}

/** 한 줄을 찍는다. 누르면 바로 다 나온다 */
async function write(line, who) {
  const v = voice(who, 'normal'); let skip = false; hurry = () => { skip = true; }; text.textContent = '';
  for (let i = 0; i < line.length && !skip; i++) { text.textContent = line.slice(0, i + 1); v.speak(line, i); await wait(v.wait(line, i) * 1.25); }
  text.textContent = line; hurry = null;
}
const pressed = () => new Promise((r) => { next = r; root.classList.add('ready'); });

function press() { if (hurry) hurry(); else if (next) { const n = next; next = null; root.classList.remove('ready'); sfx.click(); n(); } }
const key = (e) => { if (root.classList.contains('hidden')) return; e.stopImmediatePropagation(); if (e.code === 'Space' || e.key === 'Enter' || e.key === 'Escape') { e.preventDefault(); if (!e.repeat) press(); } };
addEventListener('keydown', key, true); root.addEventListener('click', press);

/** 기억 하나를 튼다. id = 'M1'~'M8' · 결말 이름, lines = 글 줄들, name = 처음에 뜨는 이름. keep: 끝나도 화면을 남긴다 */
export async function film(id, lines, { name = '', keep = false } = {}) {
  root.classList.remove('hidden'); old = null; now = null; typed = ''; text.textContent = ''; title.textContent = name; cancelAnimationFrame(raf); raf = requestAnimationFrame((t) => frame(t, t));
  if (name) sfx.recall();
  const cuts = CUTS[id];
  for (let i = 0; i < lines.length; i++) {
    const c = cuts.find(([at]) => at === i); if (c) { await show(c[1], i || c[2] ? c[2] : undefined); if (!i) await wait(name ? 900 : 500); }
    if (id === 'M4' && i === 1) (async () => { for (const n of [1, 2, 3, 4, 5, 6]) { await wait(230 / settings.get('textSpeed')); if (now?.name === 'm4') { typed = '내가 그랬어'.slice(0, n); sfx.key(); } } })();
    if (id === 'M4' && i >= 2) typed = '내가 그랬어';
    await write(lines[i], null); await pressed();
  }
  if (!keep) closeFilm();
}
export function closeFilm() { cancelAnimationFrame(raf); root.classList.add('hidden'); root.classList.remove('ready'); }
export const filmOpen = () => !root.classList.contains('hidden');
/** 그림만 바꾼다 (결말 도중) */
export const thumb = (art) => `assets/witness/${art}.png`;
