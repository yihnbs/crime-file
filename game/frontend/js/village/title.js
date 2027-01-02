// 「수상한 마을」 첫 화면.
// 해 질 녘 마을 길에 사람들이 그림자로 서서 이쪽을 본다. 가끔 불이 나가면 눈만 남고, 제목의 동그라미 안에서도 누가 본다.
// 그림은 design/art_v2/village_title.py, 제목은 village_logo.py 로 찍었다.
import { LANG, tr } from '../i18n.js';
import { bgm, sfx } from '../audio.js';
import { choose } from '../ui/home.js';
import { dusk, letters } from '../ui/kit.js';

const W = 640; const H = 360; const UP = 36;                          // UP: 아래에 메뉴 놓을 땅을 남기려고 그림을 올린 만큼
const root = document.getElementById('vtitle'); const g = root.querySelector('canvas').getContext('2d');
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]; const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const EYES = [[296, 258, 6], [330, 261, 6], [353, 254, 6], [382, 255, 6], [413, 265, 5], [437, 253, 6], [466, 261, 6]];      // [왼눈 x, y, 두 눈 사이]
const TURN = 11; const OUT = [[7.2, 7.28], [7.42, 7.5], [7.62, 8.7]];      // 11초마다 불이 두 번 깜빡이고 나간다
const LEAF = ['#dd6b45', '#b8482f', '#7a2f4f'];
let A = null; let raf = 0; let was = false;

function layer(paint) { const c = document.createElement('canvas'); c.width = W; c.height = H; paint(c.getContext('2d')); return c; }
const pic = async (name) => { const im = new Image(); im.src = `assets/village/${name}.png`; await im.decode(); return im; };
const ready = (async () => {
  const im = await pic('v_stop');
  const ko = LANG.id === 'ko';                                        // 손으로 찍은 제목은 한글뿐이다. 다른 말은 글꼴로 찍는다
  const logo = ko ? await pic('v_logo') : await letters(tr('case.village'), { k: 4, lean: 0, fill: '#ffe9c4', edge: '#3a1230', shade: '#12060f' });
  const logoOff = ko ? await pic('v_logo_off') : logo;
  const lit = layer((p) => {
    p.fillStyle = '#0d0713'; p.fillRect(0, 0, W, H); p.drawImage(im, 0, -UP);
    dusk(p, [29, 11, 34], (x, y) => Math.max(0, Math.min(0.78, 1.1 - x / 470)) * Math.max(0, Math.min(1, 1.5 - y / 92)));      // 제목 뒤 하늘
    dusk(p, [13, 7, 19], (x, y) => (y - 268) / 50);                                                    // 메뉴 뒤 땅
  });
  A = { logo, logoOff, at: ko ? [18, 8] : [24, 30], lit, dark: layer((p) => { p.drawImage(lit, 0, 0); p.fillStyle = 'rgba(6, 5, 16, .9)'; p.fillRect(0, 0, W, H); }) };
})().catch((e) => console.warn('마을 첫 화면 그림을 못 불러왔다', e));

function frame(now, t0) {
  const t = (now - t0) / 1000;
  if (A) {
    const f = t % TURN; const out = OUT.some(([a, b]) => f > a && f < b);
    if (out !== was) { was = out; sfx.click(); }
    g.drawImage(out ? A.dark : A.lit, 0, 0);
    if (out && f > 7.9) { g.fillStyle = '#f4ecd2'; for (const [x, y, gap] of EYES) for (const d of [0, gap]) g.fillRect(x + d, y - UP, 2, 3); }
    if (!out) for (let i = 0; i < 16; i++) { const k = (t * (0.05 + (i % 4) * 0.014) + i / 16) % 1; g.fillStyle = LEAF[i % 3]; g.fillRect(Math.round((i * 97 + k * 170 + Math.sin(k * 11 + i) * 14) % W), Math.round(k * 310), i % 2 ? 2 : 3, 2); }
    g.drawImage(out && f > 7.9 ? A.logoOff : A.logo, ...A.at);
  }
  raf = requestAnimationFrame((n) => frame(n, t0));
}

/** 첫 화면. 고른 것의 id 를 돌려준다. items 는 home.js 의 choose 와 같다 */
export async function villageTitle(items) {
  root.classList.remove('hidden'); await ready; was = false; cancelAnimationFrame(raf); raf = requestAnimationFrame((t) => frame(t, t)); bgm('village_first');
  const chosen = choose(root, items); await wait(50); root.classList.add('on'); return chosen;
}
export function closeVillageTitle() { cancelAnimationFrame(raf); root.classList.remove('on'); root.classList.add('hidden'); }
