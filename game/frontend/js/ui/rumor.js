// 소문이 퍼지는 과정: 결말 뒤의 되돌아보기(lookback.js) 가운데 장. 사람 사이로 옮겨 간 말이 한 칸씩 켜지고, 나에게 말해 준 사람한테서만 노란 선이 이어지고, 맨 처음에 한 말은 마지막에 켜진다.
// map = 서버의 { title, talk: [{id, name, face, text, mark, note, told}], me, first, end } (backend/app/lookback.py rumor)
import { artOf } from '../busts.js';
import { sfx } from '../audio.js';
import { tr } from '../i18n.js';

const LOOK = `
#rumor { position: absolute; inset: 0; z-index: 2; background: var(--night); color: var(--light); font: var(--b) / 1.35 var(--font); } #rumor canvas { position: absolute; inset: 0; width: 100%; height: 100%; image-rendering: pixelated; }
#rumor h3 { position: absolute; left: calc(15 * var(--u)); top: calc(6 * var(--u)); margin: 0; font: var(--b) / 1.4 var(--font); }
#rumor .who { position: absolute; top: calc(98 * var(--u)); width: calc(100 * var(--u)); text-align: center; visibility: hidden; } #rumor .who.on { visibility: visible; }
#rumor .face { width: calc(63 * var(--u)); height: calc(67 * var(--u)); margin: 0 auto calc(3 * var(--u)); background: var(--backdrop); position: relative; } #rumor .face::before { content: ''; position: absolute; inset: 0; background: var(--art) calc(-63 * var(--f) * var(--u)) 0 / auto 100% no-repeat; image-rendering: pixelated; }
#rumor b { display: block; font-weight: normal; color: var(--sky); } #rumor p { margin: calc(2 * var(--u)) 0; } #rumor i { font-style: normal; color: var(--lamp); } #rumor .first i { color: #ff8a8f; } #rumor small { display: block; margin-top: calc(5 * var(--u)); font: var(--s) / 1.35 var(--font-small); color: var(--lamp); }
#rumor .left-out { position: absolute; left: 0; right: 0; bottom: calc(24 * var(--u)); text-align: center; } #rumor .go { position: absolute; left: 0; right: 0; bottom: calc(5 * var(--u)); text-align: center; color: var(--pale); font: var(--s) / 1.5 var(--font-small); visibility: hidden; }`;
const mid = (k) => Math.round(10 + k * 104 + 50);      // k번째 칸의 가운데 (640 칸)

/** 표시할 말에만 색을 입힌다 */
function paint(at, text, marks, upto = text.length) {
  const on = new Array(text.length).fill(false); for (const m of marks) { const i = m ? text.indexOf(m) : -1; if (i >= 0) on.fill(true, i, i + m.length); }
  at.replaceChildren(); for (let i = 0; i < upto;) { let j = i; while (j < upto && on[j] === on[i]) j++; const n = document.createElement(on[i] ? 'i' : 'span'); n.textContent = text.slice(i, j); at.append(n); i = j; }
}

/** 다 보고 넘기면 끝난다. wait(0) = 누를 때까지, skip() = 방금 눌렀나, again() = 누른 것을 지운다 */
export async function rumor(root, map, { wait, skip, again }) {
  const box = document.createElement('div'); box.id = 'rumor'; box.innerHTML = `<style>${LOOK}</style><canvas width="640" height="360"></canvas><h3></h3><div class="left-out" aria-live="polite"></div><div class="go"><kbd>Space</kbd> ${tr('lookback.next')}</div>`; box.querySelector('h3').textContent = map.title; root.append(box);
  const g = box.querySelector('canvas').getContext('2d'); const go = box.querySelector('.go'); const lines = [];
  const people = [{ ...map.first, art: 'witness/m6', cls: 'first' }, ...map.talk, { ...map.me, name: tr('me'), id: 'yeoreum', face: 2, plain: map.me.text.startsWith('(') }].map((p, k) => {
    const el = document.createElement('div'); el.className = `who ${p.cls ?? ''}`; el.style.left = `calc(${mid(k) - 50} * var(--u))`; el.innerHTML = '<div class="face"></div><b></b><p></p><small></small>';
    const f = el.firstChild; f.style.setProperty('--art', `url(${new URL(`assets/${p.art ?? `bust_${artOf(p.id)}_s`}.png`, document.baseURI)})`); f.style.setProperty('--f', p.art ? 0.45 : p.face); el.querySelector('b').textContent = p.name; box.append(el); return { ...p, el };
  });
  const draw = () => { g.clearRect(0, 0, 640, 360); for (const l of lines) { const n = Math.floor(l.pts.length * l.k); g.fillStyle = l.col; for (let i = 0; i < n; i += 5) g.fillRect(...l.pts[i], 2, 2); if (l.k < 1 && n) { g.fillStyle = '#fffdf6'; g.fillRect(l.pts[n - 1][0] - 1, l.pts[n - 1][1] - 1, 4, 4); } } };
  /** 점선 하나가 a 에서 b 로 간다. up: 위로 휘는 높이 */
  const run = async (a, b, col, up = 0) => {
    const x0 = mid(a); const x1 = mid(b) + (up ? (3 - a) * 14 : 0); const gap = up ? 0 : 32; const pts = []; for (let i = gap; i <= x1 - x0 - gap; i++) pts.push([x0 + i, Math.round((up ? 94 : 131) - Math.sin((i / (x1 - x0)) * Math.PI) * up)]);
    const l = { pts, k: 0, col }; lines.push(l); const ms = up ? 650 : 380; const t = performance.now(); while (l.k < 1) { l.k = skip() ? 1 : Math.min(1, (performance.now() - t) / ms); draw(); await new Promise(requestAnimationFrame); }
  };
  const say = async (p) => {
    p.el.classList.add('on'); box.scrollTo({ left: p.el.offsetLeft + p.el.offsetWidth / 2 - box.clientWidth / 2, behavior: 'smooth' }); const text = p.plain ? p.text : `"${p.text}"`; const at = p.el.querySelector('p');
    for (let i = 1; i <= text.length && !skip(); i++) { paint(at, text, p.mark, i); if (text[i - 1] !== ' ') sfx.key(); await wait(30); }
    paint(at, text, p.mark); if (!skip()) await wait(260); p.el.querySelector('small').textContent = p.note ?? ''; if (!skip()) await wait(300);
  };
  const next = async () => { go.style.visibility = 'visible'; await wait(0); go.style.visibility = 'hidden'; again(); };
  again(); const last = people.length - 1;
  for (let k = 1; k < last; k++) { if (k > 1) await run(k - 1, k, '#8fa6dc'); await say(people[k]); }
  await next(); await Promise.all(people.map((p, k) => (p.told ? run(k, last, '#ffdf94', 26 + (last - k) * 17) : null))); await say(people[last]);
  await next(); await say(people[0]); await run(0, 1, '#ff8a8f'); box.querySelector('.left-out').textContent = map.end; await next();
  box.remove();
}
