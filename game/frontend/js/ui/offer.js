// 증거 내밀기: 대화창 안에서 바로 고른다. 이상한 말 하나 → 증거 하나. 맞는지는 서버만 안다.
import { tr } from '../i18n.js';
import { store } from '../api.js';
import { menu, pick as aim } from './kit.js';
import { notebook } from './notebook.js';
import { nameOf } from './board_plan.js';
import { TOUCH } from '../touch.js';

const el = document.getElementById('dialog'); const $ = (s) => el.querySelector(s);
const box = $('.offer'); const text = $('.text'); const PAGE = 6;
const tag = (name, cls, t = '') => { const e = document.createElement(name); e.className = cls; e.textContent = t; return e; };
const quote = (t) => (t.includes('"') ? t : `"${t}"`);
let now = null;      // { resolve, npc, mode, says, lie, at(고른 증거), was(고르기 전 글과 이름), shut(닫혀 있던 창인가) }

const button = (cls, t, go) => { const b = tag('button', cls, t); b.type = 'button'; b.tabIndex = -1; b.onclick = go; return b; };
function keys(...list) {
  const d = tag('div', 'keys'); d.append(...list.map(([key, name, go]) => { const e = go ? button('', name, go) : tag('span', '', name); e.prepend(tag('kbd', '', key)); return e; })); return d;
}
/** ① 이 사람이 한 말 가운데 하나 */
function says() {
  now.step = 'say'; text.textContent = tr('offer.which_say'); const list = tag('div', 'says');
  list.append(...now.says.map((t) => button('btn', quote(t.text), () => { if (t.slip) { finish({ slip: t.id }); return; } now.lie = t; clues(notebook.tied(t.id)); })), button('btn', tr('offer.just'), () => { now.lie = null; clues(); }));
  box.replaceChildren(list, keys([tr('keys.arrows'), tr('keys.pick')], ['Space', tr('offer.point')], ['Esc', tr('keys.quit'), back]));
  aim(list.children[now.lie ? now.says.indexOf(now.lie) : 0], true);
}
/** ② 증거 하나. 내가 실로 이어 둔 증거가 있으면 거기서 시작한다 */
function clues(first) {
  now.step = 'clue'; const all = store.state.clues;
  text.textContent = now.kit.ask ?? (now.mode === 'share' ? tr('board.which_tell', nameOf(store.state, now.npc)) : now.mode === 'clue' ? tr('pick.which') : [now.lie && quote(now.lie.text), tr('offer.which')].filter(Boolean).join('\n'));
  const give = (c) => finish({ clue: c.id, ...(now.mode === 'share' ? {} : { lie_id: now.lie?.id ?? null }) });
  const strip = tag('div', 'proofs'); strip.append(...all.map((c) => { const b = button('bare', '', () => { if (TOUCH && now.touched !== b) { now.touched = b; aim(b); label(); return; } give(c); });      // 손가락은 처음 누르면 이름이 보이고 (미리 골라져 있던 것도), 한 번 더 누르거나 「내민다」 를 눌러야 내민다
    b.setAttribute('aria-label', c.name); b.append(now.kit.picture(c.id)); return b; }));
  const head = tag('div', 'head'); head.append(tag('b', ''), tag('span', 'count')); if (all.length > PAGE) head.append(button('turn', '◀', () => turn(-1)), button('turn', '▶', () => turn(1)));
  box.replaceChildren(strip, head, tag('ul', 'memo hidden'), keys([tr('keys.arrows'), tr('keys.pick')], ['J', tr('offer.look'), look], ['Space', tr('board.hold'), TOUCH && (() => give(all[now.at]))], ['Esc', tr(now.says.length ? 'offer.back' : 'keys.quit'), back]));
  to(Math.max(0, all.findIndex((c) => c.id === first)));
}
/** 그 증거로 옮긴다. 여섯 개씩 한 쪽 */
function to(i) {
  const all = [...$('.offer .proofs').children]; if (!all[i]) return; const p = Math.floor(i / PAGE);
  all.forEach((b, k) => b.classList.toggle('off', Math.floor(k / PAGE) !== p)); aim(all[i]); label();
}
const turn = (d) => { const n = store.state.clues.length; const p = Math.floor(now.at / PAGE) + d; const pages = Math.ceil(n / PAGE); to(((p + pages) % pages) * PAGE); };
function label() {
  const all = [...$('.offer .proofs').children]; const i = all.findIndex((b) => b.classList.contains('cur')); if (i < 0) return; now.at = i; const c = store.state.clues[i];
  $('.offer .head b').textContent = c.name; $('.offer .count').textContent = `${i + 1} / ${all.length}`;
  $('.offer .memo').replaceChildren(...now.kit.memo(c).map((t) => tag('li', '', t)));
}
const look = () => $('.offer .memo').classList.toggle('hidden');
function back() { if (now.step === 'clue' && now.says.length) says(); else finish(null); }
function finish(got) {
  const p = now; now = null; el.classList.remove('offering'); box.classList.add('hidden'); box.replaceChildren();
  text.textContent = p.was; if (p.shut) el.classList.add('hidden'); p.resolve(got);
}
new MutationObserver(() => { if (now?.step === 'clue') label(); }).observe(box, { subtree: true, attributes: true, attributeFilter: ['class'] });
menu({
  on: () => !!now && !document.querySelector('.modal:not(.hidden)'), view: () => $('.offer .says'),
  items: () => [...box.querySelectorAll('.says button, .proofs button')],
  side: (d) => { if (now.step !== 'clue') return false; const n = store.state.clues.length; to((now.at + d + n) % n); return true; },
  esc() { back(); return true; },
});
addEventListener('keydown', (e) => { if (now?.step === 'clue' && e.code === 'KeyJ' && !e.repeat && !e.metaKey && !e.ctrlKey) { e.preventDefault(); e.stopImmediatePropagation(); look(); } }, true);

/** 증거 고르기 → {clue, lie_id} 또는 null. 말실수를 고르면 증거 없이 바로 {slip}. mode: 'present' 는 말부터, 'share'·'clue' 는 증거만.
 *  kit: 증거의 그림과 글을 어디서 가져오나. 목격자는 제 수첩의 것을 준다 (js/witness/main.js) */
export function offer(npc, mode = 'present', kit = notebook) {
  if (!store.state.clues.length) return Promise.resolve(null);
  return new Promise((resolve) => {
    now = { resolve, npc, mode, kit, lie: null, at: 0, was: text.textContent, shut: el.classList.contains('hidden'), says: mode === 'present' ? store.state.testimonies.filter((t) => t.npc === npc && !t.broken && t.slip !== 'kept') : [] };
    el.classList.remove('hidden'); el.classList.add('offering'); box.classList.remove('hidden'); if (now.says.length) says(); else clues();
  });
}
