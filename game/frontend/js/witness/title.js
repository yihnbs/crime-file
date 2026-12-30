// 「기억을 잃은 목격자」 첫 화면. 비 오는 옥상 위로 심장 소리가 뛰고, 뛸 때마다 잘린 기억이 한 조각씩 번쩍인다. 제목의 '잃은'은 자꾸 지워진다.
import { tr } from '../i18n.js';
import { bgm, sfx } from '../audio.js';
import { choose } from '../ui/home.js';
import { letters } from '../ui/kit.js';

const W = 640; const H = 360; const root = document.getElementById('wtitle'); const g = root.querySelector('canvas').getContext('2d');
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]; const clamp = (v) => Math.max(0, Math.min(1, v));
const img = async (n) => { const im = new Image(); im.src = `assets/witness/${n}.png`; await im.decode(); return im; };
let A = null; let raf = 0; let beat = -1;
const drops = Array.from({ length: 130 }, (_, i) => ({ x: Math.random() * 700, y: Math.random() * H, v: 300 + (i % 3) * 170 }));
const ready = (async () => {
  const [bg, a, b, c, l1, l2, l3] = await Promise.all([img('m1'), img('m3'), img('m2'), img('m5'), ...[tr('wtitle.0'), tr('wtitle.1'), tr('wtitle.2')].map((t) => letters(t, { k: 3, fill: '#f4fbf8', edge: '#0a1a22', shade: '#04060f' }))]);
  const night = document.createElement('canvas'); night.width = W; night.height = H; const p = night.getContext('2d'); p.drawImage(bg, 0, 0); p.fillStyle = 'rgba(5, 14, 26, .5)'; p.fillRect(0, 0, W, H);
  p.fillStyle = '#050b16'; for (let y = 0; y < H; y += 2) for (let x = 0; x < W; x += 2) if (clamp(1.15 - x / 330) > (B4[((y >> 1) & 3) * 4 + ((x >> 1) & 3)] + 0.5) / 16) p.fillRect(x, y, 2, 2);
  A = { night, flash: [a, b, c], l1, l2, l3 };
})().catch((e) => console.warn('목격자 첫 화면 그림을 못 불러왔다', e));

const PULSE = [0, 0, -2, -5, -2, 0, 0, 4, -26, 18, -4, 0, 0, -3, -6, -3, 0, 0];
const layer = document.createElement('canvas'); layer.width = 300; layer.height = 90; const lg = layer.getContext('2d');
function frame(t, last, t0) {
  const dt = Math.min(0.05, (t - last) / 1000); const s = (t - t0) / 1000; const n = Math.floor(s / 1.9); const f = s - n * 1.9;
  if (A) {
    if (n !== beat) { beat = n; sfx.heart(); if (n % 6 === 2) sfx.thunder(0.6); }
    g.drawImage(A.night, 0, 0);
    const hit = n % 3 === 2 && f > 0.1 && f < 0.27; if (hit) g.drawImage(A.flash[Math.floor(n / 3) % 3], 0, 0);
    g.fillStyle = 'rgba(170, 200, 232, .4)'; for (const d of drops) { d.y += d.v * dt; d.x -= d.v * 0.2 * dt; if (d.y > H) { d.y = -8; d.x = Math.random() * 720; } g.fillRect(Math.round(d.x), Math.round(d.y), 1, d.v > 500 ? 7 : 4); }
    if (hit) { g.fillStyle = 'rgba(5, 11, 22, .55)'; g.fillRect(0, 0, 300, H); }
    g.drawImage(A.l1, 24, 48); g.drawImage(A.l3, 24, 134);
    const fade = clamp(Math.sin(s * 0.9 - 0.6) * 1.5 - 0.25) * 0.86; lg.clearRect(0, 0, 300, 90); lg.drawImage(A.l2, 0, 0);     // '잃은'이 점점이 지워졌다 돌아온다
    if (fade > 0) for (let y = 0; y < 30; y++) for (let x = 0; x < 100; x++) if (fade > (B4[(y & 3) * 4 + (x & 3)] + 0.5) / 16) lg.clearRect(x * 3, y * 3, 3, 3);
    g.drawImage(layer, 24, 91);
    const head = Math.floor(clamp(f / 1.5) * 260); let prev = 206;                                                                // 심박 선
    for (let x = 0; x < head; x++) { const i = Math.floor((x - 90) / 4); const y = 206 + (PULSE[i] ?? 0); const old = clamp((head - x) / 260); g.fillStyle = old > 0.75 ? '#1d5b58' : old > 0.4 ? '#3aa58f' : '#7ff2cb'; g.fillRect(28 + x, Math.min(prev, y), 1, Math.abs(y - prev) + 1); prev = y; }
  }
  raf = requestAnimationFrame((k) => frame(k, t, t0));
}
export async function witnessTitle(items) {
  root.classList.remove('hidden'); await ready; beat = -1; cancelAnimationFrame(raf); raf = requestAnimationFrame((t) => frame(t, t, t)); sfx.rain(0.7); bgm('ward');
  const chosen = choose(root, items); await new Promise((r) => { setTimeout(r, 50); }); root.classList.add('on'); return chosen;
}
export function closeWitnessTitle() { cancelAnimationFrame(raf); sfx.still(); sfx.rain(0); root.classList.add('hidden'); root.classList.remove('on'); }
