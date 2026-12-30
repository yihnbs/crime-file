// 「상장 전야」 도입부의 아침 뉴스. 전화가 끊긴 다음 까만 화면 대신, 브릿지페이 사옥 앞에서 재무이사의 죽음을 알린다.
// 건물은 첫 화면(assets/title)의 도시를 아침 빛으로 바꿔 두 배로 당겨 쓴다. 눈, 경찰차 불빛, 화면의 느린 움직임만 여기서 그린다.
import { sfx } from '../audio.js';

const W = 640; const H = 360; const root = document.getElementById('news'); const g = root.querySelector('canvas').getContext('2d');
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]; const bayer = (x, y) => (B4[(y & 3) * 4 + (x & 3)] + 0.5) / 16; const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const load = async (src) => { const im = new Image(); im.src = src; await im.decode(); return im; };
const SKY = ['#46639c', '#5f7fb6', '#86a0cb', '#b9bfd6', '#e6c9b8'];
const LAYERS = [['far', 0.5], ['mid0', 0.4], ['mid1', 0.32], ['tower', 0.24], ['near', 0.1]];                 // [그림, 아침 안개가 덮는 만큼]
const snow = Array.from({ length: 70 }, (_, i) => ({ x: (i * 97) % W, y: (i * 53) % H, v: 26 + (i % 4) * 12 }));
let A = null; let raf = 0;

const ready = () => (A ??= (async () => {
  const [face, ...pics] = await Promise.all([load('assets/portraits/jaegyeong_normal.png'), ...LAYERS.map(([n]) => load(`assets/title/${n}.png`))]);
  const c = document.createElement('canvas'); c.width = W; c.height = H; const p = c.getContext('2d');
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const k = Math.min(SKY.length - 1.01, (y / 215) * (SKY.length - 1)); const i = Math.floor(k); p.fillStyle = SKY[k - i > bayer(x, y) ? i + 1 : i]; p.fillRect(x, y, 1, 1); }
  pics.forEach((im, i) => {
    const l = document.createElement('canvas'); l.width = W; l.height = H; const q = l.getContext('2d'); q.drawImage(im, 0, 0);
    q.globalCompositeOperation = 'source-atop'; q.globalAlpha = LAYERS[i][1]; q.fillStyle = '#a9bcdc'; q.fillRect(0, 0, W, H); p.drawImage(l, 0, 0);
  });
  p.fillStyle = '#ffd487'; p.fillRect(511, 161, 18, 9); p.fillStyle = '#d98f4a'; p.fillRect(520, 161, 1, 9);      // 불이 안 꺼진 12층 방
  return { city: c, face };
})());

function frame(now, last, t0, a) {
  const t = (now - t0) / 1000; const dt = Math.min(0.05, (now - last) / 1000);
  g.imageSmoothingEnabled = false; g.drawImage(a.city, 316, Math.round((112 - Math.min(1, t / 22) * 44) * 2) / 2, 320, 180, 0, 0, W, H);        // 건물을 따라 천천히 올라간다
  const red = Math.floor(t * 2.4) % 2 === 0; g.fillStyle = red ? '#ff4d55' : '#4d7dff';                                                              // 아래에서 번지는 경찰차 불빛
  for (let y = 170; y < H; y += 2) for (let x = 0; x < W; x += 2) { const v = 0.62 - Math.hypot((x - (red ? 190 : 470)) / 1.7, y - H) / 230; if (v > bayer(x >> 1, y >> 1)) g.fillRect(x, y, 2, 2); }
  g.fillStyle = '#f3f6ff'; for (const f of snow) { f.y += f.v * dt; f.x += f.v * 0.25 * dt; if (f.y > H) f.y = -3; if (f.x > W) f.x -= W; g.fillRect(Math.round(f.x), Math.round(f.y), 2, 2); }
  g.fillStyle = '#f1ede2'; g.fillRect(28, 116, 92, 92); g.fillStyle = '#8995ad'; g.fillRect(31, 119, 86, 86); g.drawImage(a.face, 31, 119, 86, 86);   // 숨진 사람의 사진
  raf = requestAnimationFrame((n) => frame(n, now, t0, a));
}
/** 뉴스를 켠다. 지직거리다 가로줄이 벌어지며 켜진다 */
export async function openNews() {
  const a = await ready(); cancelAnimationFrame(raf); raf = requestAnimationFrame((t) => frame(t, t, t, a));
  root.classList.remove('hidden', 'off'); sfx.static(); await wait(520);
}
export async function closeNews() { root.classList.add('off'); await wait(600); cancelAnimationFrame(raf); root.classList.add('hidden'); }
