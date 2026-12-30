// 「수상한 마을」 첫 화면.
// 해 질 녘 종점에 마을 사람들이 나란히 서서 이쪽을 본다. 가끔 불이 나가면 눈만 남는다.
import { tr } from '../i18n.js';
import { bgm, sfx } from '../audio.js';
import { choose } from '../ui/home.js';
import { letters } from '../ui/kit.js';

const W = 640; const H = 360; const UP = 36;                          // UP: 아래에 메뉴 놓을 땅을 남기려고 그림을 올린 만큼
const root = document.getElementById('vtitle'); const g = root.querySelector('canvas').getContext('2d');
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]; const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const EYES = [[49, 236, 10], [108, 235, 8], [158, 236, 9], [209, 247, 10], [265, 236, 9], [320, 248, 9], [389, 225, 9]];      // [왼눈 x, y, 두 눈 사이]
const TURN = 11; const OUT = [[7.2, 7.28], [7.42, 7.5], [7.62, 8.7]];      // 11초마다 불이 두 번 깜빡이고 나간다
const LEAF = ['#dd6b45', '#b8482f', '#7a2f4f'];
let A = null; let raf = 0; let was = false;

function layer(paint) { const c = document.createElement('canvas'); c.width = W; c.height = H; paint(c.getContext('2d')); return c; }
/** 진하기 k(x, y) 만큼 점 무늬로 덮는다 */
function shade(p, color, k) { p.fillStyle = color; for (let y = 0; y < H; y += 2) for (let x = 0; x < W; x += 2) if (k(x, y) > (B4[((y >> 1) & 3) * 4 + ((x >> 1) & 3)] + 0.5) / 16) p.fillRect(x, y, 2, 2); }
const ready = (async () => {
  const im = new Image(); im.src = 'assets/village/v_stop.png'; await im.decode();
  const logo = await letters(tr('case.village'), { k: 4, lean: 0, fill: '#ffe9c4', edge: '#3a1230', shade: '#12060f' });
  const lit = layer((p) => {
    p.fillStyle = '#0d0713'; p.fillRect(0, 0, W, H); p.drawImage(im, 0, -UP);
    shade(p, '#1d0b22', (x, y) => Math.max(0, Math.min(0.85, 1.25 - x / 420)) * Math.max(0, Math.min(1, 1.5 - y / 84)));      // 제목 뒤 하늘
    shade(p, '#0d0713', (x, y) => (y - 280) / 30);                                                    // 메뉴 뒤 땅
  });
  A = { logo, lit, dark: layer((p) => { p.drawImage(lit, 0, 0); p.fillStyle = 'rgba(6, 5, 16, .9)'; p.fillRect(0, 0, W, H); }) };
})().catch((e) => console.warn('마을 첫 화면 그림을 못 불러왔다', e));

function frame(now, t0) {
  const t = (now - t0) / 1000;
  if (A) {
    const f = t % TURN; const out = OUT.some(([a, b]) => f > a && f < b);
    if (out !== was) { was = out; sfx.click(); }
    g.drawImage(out ? A.dark : A.lit, 0, 0);
    if (out && f > 7.9) { g.fillStyle = '#f4ecd2'; for (const [x, y, gap] of EYES) for (const d of [0, gap]) g.fillRect(x + d, y - UP, 2, 3); }
    if (!out) for (let i = 0; i < 16; i++) { const k = (t * (0.05 + (i % 4) * 0.014) + i / 16) % 1; g.fillStyle = LEAF[i % 3]; g.fillRect(Math.round((i * 97 + k * 170 + Math.sin(k * 11 + i) * 14) % W), Math.round(k * 310), i % 2 ? 2 : 3, 2); }
    g.drawImage(A.logo, 24, 30);
  }
  raf = requestAnimationFrame((n) => frame(n, t0));
}

/** 첫 화면. 고른 것의 id 를 돌려준다. items 는 home.js 의 choose 와 같다 */
export async function villageTitle(items) {
  root.classList.remove('hidden'); await ready; was = false; cancelAnimationFrame(raf); raf = requestAnimationFrame((t) => frame(t, t)); bgm('village_first');
  const chosen = choose(root, items); await wait(50); root.classList.add('on'); return chosen;
}
export function closeVillageTitle() { cancelAnimationFrame(raf); root.classList.remove('on'); root.classList.add('hidden'); }
