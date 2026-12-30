// 사건 첫 화면의 「줄거리 보기」: 내 얼굴과 내가 누구인지, 그리고 줄거리. 타자기로 한 글자씩 쳐진다.
import { tr } from '../i18n.js';
import { sfx } from '../audio.js';
import { choose } from './home.js';

const root = document.getElementById('plot'); const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const FACE = { ipo: ['det', 214], witness: ['yeoreum', 212], village: ['sodam', 212] };       // [그림, 한 칸의 폭]

/** 한글 한 글자가 쳐지는 차례: 한 → ㅎ 하 한 */
function strokes(ch) {
  const n = ch.charCodeAt(0) - 0xac00; if (n < 0 || n > 11171) return [ch];
  const out = ['ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'[Math.floor(n / 588)], String.fromCharCode(0xac00 + n - (n % 28))]; if (n % 28) out.push(ch); return out;
}
/** 누르면 남은 글이 다 나오고, 한 번 더 누르면 닫힌다 */
async function plotPage(id) {
  const [face, w] = FACE[id]; const pic = root.querySelector('.face'); pic.style.backgroundImage = `url(${new URL(`assets/bust_${face}.png`, document.baseURI)})`; pic.style.setProperty('--w', w);
  const rows = [...root.querySelectorAll('[data-line]')]; const text = [tr(`${id}.role`), tr(`${id}.plot`)];
  let fast = false; let next = null;
  const tap = (e) => { if (e.type === 'keydown') { e.stopPropagation(); if (e.repeat || !['Space', 'Enter', 'Escape'].includes(e.code)) return; e.preventDefault(); } if (next) next(); else fast = true; };
  rows.forEach((r) => { r.textContent = ''; }); root.classList.remove('done', 'hidden'); document.addEventListener('keydown', tap, true); await wait(30); root.classList.add('on'); await wait(350); root.addEventListener('click', tap);
  for (const [i, r] of rows.entries()) {
    let typed = '';
    for (const ch of text[i]) { if (fast) break; for (const s of strokes(ch)) { r.textContent = typed + s; sfx.key(ch === ' '); await wait(26); } typed += ch; if (/[.?!]/.test(ch) && !fast) await wait(200); }
    r.textContent = text[i];
  }
  root.classList.add('done'); await new Promise((r) => { next = r; }); sfx.close();
  document.removeEventListener('keydown', tap, true); root.removeEventListener('click', tap); root.classList.remove('on'); await wait(350); root.classList.add('hidden');
}
/** 첫 화면의 메뉴. 「줄거리 보기」를 고르면 보여주고 메뉴로 돌아온다. open(items): 첫 화면을 열고 처음 고른 것을 돌려준다 */
export async function titleMenu(id, screen, label, open) {
  const items = [{ id: 'go', label }, { id: 'plot', label: tr('title.plot') }, { id: 'back', label: tr('title.other'), esc: true }];
  let got = await open(items); while (got === 'plot') { await plotPage(id); got = await choose(document.getElementById(screen), items); } return got === 'go';
}
