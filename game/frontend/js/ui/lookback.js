// 결말 뒤의 되돌아보기: 수첩 판에 석 장(내가 겪은 순간들, 밤에 나눈 말, 마지막 줄)을 한 장씩 꽂으며 글을 친다. 서버가 { title, moments: [{tag, lines}], night, last } 를 준다
// 모양은 전부 이 파일에 있다. lookBack() 은 다 보면 끝난다
import { api } from '../api.js';
import { sfx } from '../audio.js';
import { tr } from '../i18n.js';
import { isUpright } from '../touch.js';
import { covered } from './kit.js';
import { strokes } from './night.js';
import { rumor } from './rumor.js';

const LOOK = `
#lookback { position: absolute; inset: 0; z-index: 42; background: var(--night); cursor: pointer; font: var(--s) / 1.5 var(--font-small); color: var(--ink); word-break: keep-all; }
#lookback h2 { position: absolute; left: calc(15 * var(--u)); top: calc(4 * var(--u)); margin: 0; font: var(--b) / 1.4 var(--font-title); font-weight: normal; color: var(--light); }
#lookback .cork { position: absolute; left: calc(8 * var(--u)); right: calc(8 * var(--u)); top: calc(22 * var(--u)); bottom: calc(17 * var(--u)); background: var(--deep); box-shadow: inset 0 0 0 var(--u) var(--blue); }
#lookback section { position: absolute; box-sizing: border-box; background: var(--ivory); box-shadow: calc(2 * var(--u)) calc(3 * var(--u)) 0 #04060f99; }
#lookback section::before { content: ''; position: absolute; left: 50%; top: calc(2 * var(--u)); width: calc(7 * var(--u)); height: calc(7 * var(--u)); background: var(--red); }
#lookback .days { left: calc(22 * var(--u)); top: calc(34 * var(--u)); width: calc(347 * var(--u)); max-height: calc(290 * var(--u)); padding: calc(20 * var(--u)) calc(18 * var(--u)); display: flex; flex-direction: column; gap: calc(9 * var(--u)); }
#lookback .night { right: calc(20 * var(--u)); top: calc(38 * var(--u)); width: calc(231 * var(--u)); padding: calc(16 * var(--u)) calc(14 * var(--u)) calc(10 * var(--u)); background: #dce4f2; display: grid; grid-template-columns: minmax(calc(34 * var(--u)), max-content) 1fr; column-gap: calc(8 * var(--u)); }
#lookback .night > * { grid-column: 1 / -1; }
#lookback .last { right: calc(22 * var(--u)); bottom: calc(22 * var(--u)); width: calc(224 * var(--u)); padding: calc(13 * var(--u)) calc(18 * var(--u)) calc(9 * var(--u)); font: var(--b) / calc(19 * var(--u)) var(--font); background: repeating-linear-gradient(transparent 0 calc(18 * var(--u)), #b8c4dc 0 calc(19 * var(--u))) 0 calc(11 * var(--u)), var(--ivory); }
#lookback p { margin: 0; }
#lookback .row, #lookback .said { display: grid; column-gap: calc(8 * var(--u)); }
#lookback .row { grid-template-columns: calc(55 * var(--u)) 1fr; } #lookback .said { grid-template-columns: subgrid; }
#lookback .row > b { font-weight: normal; color: #7d7768; } #lookback .said > b { font-weight: normal; color: #44548c; }
#lookback .row p:first-child, #lookback .dim { color: #44548c; } #lookback .last .dim { font: var(--s) / calc(19 * var(--u)) var(--font-small); color: #7d7768; }
#lookback .next { position: absolute; left: 0; right: 0; bottom: calc(3 * var(--u)); text-align: center; color: var(--pale); }
#lookback .tip { position: absolute; z-index: 1; left: 79%; bottom: calc(34 * var(--u)); transform: translateX(-50%); padding: calc(6 * var(--u)) calc(12 * var(--u)); background: var(--night); color: var(--light); font: var(--b) / 1.4 var(--font); white-space: nowrap; }
#lookback .later { visibility: hidden; }`;

/** ask: 어느 서버 주소에 물을지 (목격자는 따로 있다) */
export async function lookBack(ask = api.lookback) {
  const { look } = await ask().catch(() => ({})); if (!look) return;
  const { title, moments, more, night, last } = look;
  const d = document.createElement('div'); d.id = 'lookback'; const style = Object.assign(document.createElement('style'), { textContent: LOOK });
  document.getElementById('stage').append(d); let fast = false; let wake = () => {}; const wait = (ms) => new Promise((r) => { wake = r; if (ms) setTimeout(r, ms); });
  // 세워 든 휴대폰에서는 길게 이어진 글을 밀어서 본다. 그래서 대자마자가 아니라 눌렀다 뗐을 때 넘긴다
  const press = (e) => { if (covered() || e.repeat || (e.type !== 'keydown' && isUpright() !== (e.type === 'click')) || e.metaKey || e.ctrlKey || (e.type === 'keydown' && ![' ', 'Enter'].includes(e.key))) return; e.preventDefault(); e.stopPropagation(); fast = true; wake(); };
  ['keydown', 'pointerdown', 'click'].forEach((k) => addEventListener(k, press, true));
  const el = (tag, cls, ...kids) => { const n = document.createElement(tag); if (cls) n.className = cls; n.append(...kids); return n; };
  let todo = [];                                                   // 지금 장에서 칠 글 [[자리, 글]]
  const put = (at, done, rest) => at.replaceChildren(done, el('span', 'later', rest));
  const line = (text, cls) => { const at = el('p', cls); put(at, '', text); todo.push([at, text]); return at; };
  const page = (rows) => () => el('section', 'days', ...rows.map((m) => el('div', 'row', el('b', '', m.tag), el('div', '', ...m.lines.map((t) => line(t))))));
  const cards = [
    page(moments),
    more?.length ? () => { d.querySelector('.days').remove(); return page(more)(); } : null,      // 둘째 장은 첫 장을 떼고 같은 자리에 붙인다
    night?.map ? null : night && (() => el('section', 'night', line(night.before, 'dim'), ...night.talk.map((t) => el('div', 'said', el('b', '', t.who), line(t.text))), line(night.after, 'dim'))),
    () => el('section', 'last', ...last.map((t, i) => line(t, i ? 'dim' : ''))),
  ].filter(Boolean);
  d.append(style, el('h2', '', title), el('div', 'cork'));
  try {
    for (const card of cards) {
      if (night?.map && card === cards.at(-1)) { d.querySelectorAll('.next, .tip').forEach((n) => n.remove()); await rumor(d, night.map, { wait, skip: () => fast, again: () => { fast = false; } }); }
      fast = false; todo = []; d.querySelectorAll('.next, .tip').forEach((n) => n.remove()); const now = card(); d.append(now); if (isUpright()) now.scrollIntoView({ block: 'end', behavior: 'smooth' });
      const old = d.querySelector('.night'); const over = old && card === cards.at(-1) ? old.getBoundingClientRect().bottom - d.querySelector('.last').getBoundingClientRect().top : 0;
      if (over > 0) { const u = d.getBoundingClientRect().height / 360; if (over > 13 * u) old.remove(); else old.style.top = `calc(${38 - Math.ceil(over / u) - 1} * var(--u))`; }      // 글이 길어 마지막 장과 겹치면 조금 올리고, 그래도 겹치면 다 읽은 장을 뗀다
      for (const [at, text] of todo) {
        const all = [...text];
        for (let i = 0; i < all.length && !fast; i++) for (const s of strokes(all[i])) { if (fast) break; put(at, all.slice(0, i).join('') + s, all.slice(i + 1).join('')); sfx.key(s === ' '); await wait(26 + Math.random() * 28); }
        at.textContent = text; if (!fast) await wait(320);
      }
      d.append(el('div', 'next', el('kbd', '', 'Space'), ` ${tr('lookback.next')}`));
      if (card === cards[0]) d.append(el('div', 'tip', tr('lookback.tip')));     // 처음 한 번만. 가만히 있으면 안 넘어간다는 것을 모른다
      await wait(0);                                // 누를 때까지 그대로 둔다
    }
  } finally { ['keydown', 'pointerdown', 'click'].forEach((k) => removeEventListener(k, press, true)); d.remove(); }
}
