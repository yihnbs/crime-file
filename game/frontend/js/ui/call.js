// 전화. 벨이 울리면 휴대폰을 쥔 내 손이 아래에서 올라오고, 받으면 귀로 간다. 끊을 때까지 선배 이름 옆에 초록 글씨로 「통화 중」
import { tr } from '../i18n.js';
import { sfx } from '../audio.js';
import { ico } from './kit.js';

const stage = document.getElementById('stage'); const tag = document.querySelector('#dialog .on-call');
const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
tag.innerHTML = ico('phone'); tag.append(tr('call.on'));
let live = false;
/** 이 줄을 말하는 사람이 수화기 너머에 있나 */
export function lineTag(id) { tag.classList.toggle('hidden', !live || id !== 'senior'); }
export function hangUp() { live = false; lineTag(null); }

/** 휴대폰을 쥔 손. 도트 한 칸이 화면의 두 칸 */
function hand() {
  const c = document.createElement('canvas'); c.id = 'phone'; c.width = 70; c.height = 84; const g = c.getContext('2d');
  const box = (x, y, w, h, color) => { g.fillStyle = color; g.fillRect(x, y, w, h); };
  box(19, 66, 38, 18, '#5a432d'); box(21, 64, 34, 4, '#6b5238'); box(21, 64, 34, 1, '#8a6b49'); box(25, 61, 26, 3, '#cfd6e8');      // 코트 소매와 셔츠 깃
  box(23, 46, 30, 13, '#d9a077'); box(26, 59, 24, 2, '#d9a077'); box(47, 26, 7, 22, '#d9a077'); box(48, 22, 5, 4, '#d9a077'); box(49, 22, 3, 3, '#f0c9a4'); box(53, 28, 1, 30, '#a86f4c'); box(26, 60, 24, 1, '#a86f4c');      // 손바닥과 엄지
  box(24, 3, 24, 50, '#04060f'); box(23, 4, 26, 48, '#04060f'); box(24, 4, 24, 48, '#22315f'); box(25, 7, 22, 42, '#0f1836'); box(33, 5, 6, 1, '#7d8cb8');      // 휴대폰
  box(31, 15, 10, 14, '#48bd7c'); box(29, 17, 14, 10, '#48bd7c'); box(30, 16, 12, 12, '#48bd7c');      // 받는 단추
  for (const [x, y, w, h] of [[32, 18, 2, 4], [33, 21, 2, 3], [35, 23, 3, 2], [37, 24, 3, 2]]) box(x, y, w, h, '#fffdf6');
  box(30, 36, 12, 1, '#7d8cb8'); box(32, 40, 8, 1, '#7d8cb8');
  for (const y of [27, 34, 41, 48]) { box(20, y, 7, 6, '#d9a077'); box(20, y + 5, 7, 1, '#a86f4c'); box(25, y + 1, 2, 3, '#f0c9a4'); }      // 앞으로 감아 쥔 손가락 끝
  return c;
}
/** 벨이 울린다. 돌려주는 함수를 부르면 받는다 */
export function ringing() {
  const c = hand(); stage.append(c); requestAnimationFrame(() => c.classList.add('in'));
  let on = true; (async () => { while (on) { sfx.ring(); await wait(1500); } })();
  return async () => { on = false; live = true; sfx.pickup(); c.className = 'up'; await wait(420); c.remove(); };
}
/** 대본 안의 전화: 두 번 울리고 받는다 */
export async function takeCall() { const answer = ringing(); await wait(1700); await answer(); }
