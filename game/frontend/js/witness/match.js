// 멍 맞춰 보기: 내 손등의 멍을 옮기고 돌려서 복도의 젖은 자국에 대 본다. 저절로 붙지 않는다. 맞는지는 내가 눌러 봐야 안다.
import { tr } from '../i18n.js';
import { sfx } from '../audio.js';
import { shake } from '../ui/fx.js';

const W = 640; const H = 360; const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const root = document.getElementById('fit'); const g = root.querySelector('canvas').getContext('2d'); const say = root.querySelector('p');
const PRINTS = [{ x: 200, y: 158, a: -0.5, kind: 'wave' }, { x: 430, y: 168, a: 0.62, kind: 'bar' }]; const SIZE = 2.05;
const BARS = -20 * SIZE;            // 줄 세 개의 가운데는 자국 중심보다 이만큼 앞이다
const TILT = Math.PI / 4;           // 그림(end_bruise)에서 멍의 줄이 기운 만큼

/** 신발 자국을 점으로 찍는다. kind: bar 굵은 줄 세 개 · wave 물결 */
export function print(c, { x, y, a, kind }, size, color, dot = 1) {
  const cos = Math.cos(a); const sin = Math.sin(a); const r = Math.ceil(60 * size); c.fillStyle = color;
  const sole = (i, j) => (i / 17) ** 2 + ((j + 22) / 34) ** 2 < 1 || (i / 13) ** 2 + ((j - 32) / 17) ** 2 < 1;
  for (let v = -r; v <= r; v += dot) for (let u = -r; u <= r; u += dot) {
    const i = (u * cos + v * sin) / size; const j = (v * cos - u * sin) / size; if (!sole(i, j)) continue;
    const edge = !sole(i - 3, j) || !sole(i + 3, j) || !sole(i, j - 3) || !sole(i, j + 3);
    const mark = kind === 'bar' ? (Math.abs(i) < 13 && [-34, -23, -12].some((k) => j >= k && j < k + 6)) || (j > 24 && j < 30 && Math.abs(i) < 9) : (j + Math.sin(i / 3.2) * 3 + 120) % 9 < 4 && Math.abs(i) < 14;
    if (edge || mark) c.fillRect(Math.round(x + u), Math.round(y + v), dot, dot);
  }
}
const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; };
let ground = null; let patch = null;
async function prepare() {
  if (patch) return; const im = new Image(); im.src = 'assets/witness/end_bruise.png'; await im.decode();
  const [f, p] = canvas(W, H); for (let y = 0; y < H; y += 2) for (let x = 0; x < W; x += 2) { const n = (Math.sin(x * 0.021 + y * 0.034) + Math.sin(x * 0.047 - y * 0.019)) * 0.175 + (B4[(y / 2 & 3) * 4 + (x / 2 & 3)] + 0.5) / 16; p.fillStyle = x % 160 < 2 || y % 120 < 2 ? '#22333d' : n > 0.95 ? '#3f5a67' : '#38505e'; p.fillRect(x, y, 2, 2); }
  for (const q of PRINTS) print(p, q, SIZE, '#93abb4');
  const [c, q] = canvas(100, 100); q.drawImage(im, 230, 188, 100, 100, 0, 0, 100, 100);                    // 손등에서 멍 둘레만 둥글게
  for (let y = 0; y < 100; y += 2) for (let x = 0; x < 100; x += 2) if ((1 - Math.hypot(x - 50, y - 50) / 50) * 3.2 <= (B4[(y / 2 & 3) * 4 + (x / 2 & 3)] + 0.5) / 16) q.clearRect(x, y, 2, 2);
  ground = f; patch = c;
}

const keys = new Set(); const hand = { x: 0, y: 0, a: 0 }; let raf = 0; let done = null; let good = 0;
/** 지금 놓은 자리가 굵은 줄 자국에서 얼마나 벗어났나 */
function off() {
  const b = PRINTS[1]; const x = b.x - Math.sin(b.a) * BARS; const y = b.y + Math.cos(b.a) * BARS; const t = hand.a - TILT - b.a;
  return { x, y, far: Math.hypot(hand.x - x, hand.y - y), turn: Math.abs(t - Math.PI * Math.round(t / Math.PI)) };
}
const held = (a, b) => (keys.has(a) ? 1 : 0) - (keys.has(b) ? 1 : 0);
const bound = () => { hand.x = Math.max(50, Math.min(590, hand.x)); hand.y = Math.max(50, Math.min(300, hand.y)); };
function frame(t, last) {
  const dt = Math.min(0.05, (t - last) / 1000);
  if (!good) { hand.x += held('ArrowRight', 'ArrowLeft') * 130 * dt; hand.y += held('ArrowDown', 'ArrowUp') * 130 * dt; hand.a += held('KeyE', 'KeyQ') * 1.3 * dt; bound(); }
  g.imageSmoothingEnabled = false; g.drawImage(ground, 0, 0); g.save(); g.globalAlpha = good ? 0.72 : 0.8; g.translate(Math.round(hand.x), Math.round(hand.y)); g.rotate(hand.a); g.drawImage(patch, -75, -75, 150, 150); g.restore();
  raf = requestAnimationFrame((n) => frame(n, t));
}
function press() {
  if (good) { if (performance.now() - good > 500) leave(true); return; }
  const o = off(); if (o.far < 13 && o.turn < 0.16) { good = performance.now(); hand.x = o.x; hand.y = o.y; sfx.bang(); shake(); say.textContent = tr('fit.yes'); root.classList.add('good'); return; }
  sfx.deny(); say.textContent = tr(o.far < 55 ? 'fit.near' : 'fit.no');
}
function leave(ok) { cancelAnimationFrame(raf); keys.clear(); root.classList.add('hidden'); const d = done; done = null; d?.(ok); }

export const matchOpen = () => !root.classList.contains('hidden');
/** 대 본다. 맞췄으면 true, 그만뒀으면 false */
export async function match() {
  await prepare(); hand.x = 320; hand.y = 230; hand.a = 0; good = 0; say.textContent = ''; root.classList.remove('hidden', 'good'); sfx.open(); cancelAnimationFrame(raf); raf = requestAnimationFrame((t) => frame(t, t));
  return new Promise((r) => { done = r; });
}

addEventListener('keydown', (e) => {
  if (!matchOpen()) return; e.stopImmediatePropagation(); if (e.metaKey || e.ctrlKey) return;
  if (/^(Arrow|Key[QE]$)/.test(e.code)) { e.preventDefault(); if (!good) { keys.add(e.code); say.textContent = ''; } }
  else if (e.code === 'Space' || e.key === 'Enter') { e.preventDefault(); if (!e.repeat) press(); } else if (e.key === 'Escape' && !e.repeat) { e.preventDefault(); if (good) press(); else { sfx.close(); leave(false); } }
}, true);
addEventListener('keyup', (e) => keys.delete(e.code), true); addEventListener('blur', () => keys.clear());
let from = null;                     // 끄는 손가락이 방금 있던 자리. movementX 는 휴대폰마다 재는 법이 달라서 직접 뺀다
root.addEventListener('pointerdown', (e) => { from = e.target.closest('button') ? null : { id: e.pointerId, x: e.clientX, y: e.clientY }; });
root.addEventListener('pointermove', (e) => { if (!from || e.pointerId !== from.id || !e.buttons || good) return; const k = W / root.clientWidth; hand.x += (e.clientX - from.x) * k; hand.y += (e.clientY - from.y) * k; from = { id: from.id, x: e.clientX, y: e.clientY }; bound(); say.textContent = ''; });
root.addEventListener('wheel', (e) => { e.preventDefault(); if (!good) { hand.a += Math.sign(e.deltaY) * 0.06; say.textContent = ''; } }, { passive: false });
root.addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { b.blur(); if (b.classList.contains('bye')) { sfx.close(); leave(false); } else press(); } else if (good) press(); });
