// 기억 수첩: 위는 그날 밤 순서로 늘어선 기억 여덟 칸, 아래는 모은 것과 들은 말. 사람에게 보여 줄 것을 고를 때도 쓴다.
import { tr } from '../i18n.js';
import { bus, store } from '../api.js';
import { sfx } from '../audio.js';
import { menu } from '../ui/kit.js';
import { head as face, picture } from './art.js';
import { film, thumb } from './film.js';

const root = document.getElementById('wbook'); const strip = root.querySelector('.strip8'); const list = root.querySelector('.things'); const read = root.querySelector('.read'); const head = root.querySelector('.ask'); const tabs = [...root.querySelectorAll('[data-tab]')];
let tab = 'clue'; let choosing = null; let at = null; let filter = null; let playing = false; let held = null;      // held: 나란히 보려고 왼쪽에 붙들어 둔 것
const duo = root.querySelector('.duo'); let sid = null; const seen = new Set();                                    // 읽어 본 것. 이어하기로 들어오면 있던 것은 다 읽은 셈 친다
bus.addEventListener('witness', ({ detail: s }) => { if (s.sid === sid) return; sid = s.sid; seen.clear(); held = null; [...s.clues, ...s.testimonies, ...views(s)].forEach((c) => seen.add(c.id)); });
/** 기억 속 옥상에서 본 것 (js/witness/roof.js). 내밀 수는 없다 */
const views = (s) => s.roof.map((id) => ({ id: `roof_${id}`, kind: 'roof', name: tr(`roof.${id}`), text: tr(`roof.${id}.text`) }));
const fresh = (id) => (choosing || seen.has(id) ? '' : ' new');                                                 // 내밀 것을 고를 때는 NEW 가 눈만 어지럽힌다
const el = (t, cls, text) => { const e = document.createElement(t); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };

const more = () => list.classList.toggle('more', list.scrollTop + list.clientHeight < list.scrollHeight - 4);
list.addEventListener('scroll', more);

function look(item) {
  at = item; root.querySelectorAll('.sel').forEach((e) => e.classList.remove('sel')); root.querySelector(`[data-id="${item?.id}"]`)?.classList.add('sel');
  duo.disabled = !item && !held; duo.firstChild.textContent = held ? tr('book.beside_end') : tr('board.beside'); read.classList.toggle('two', !!held); if (item && !seen.has(item.id)) { seen.add(item.id); root.querySelector(`[data-id="${item.id}"]`)?.classList.remove('new'); }
  if (!item && !held) { read.replaceChildren(el('p', 'muted', choosing ? tr('book.choose') : tr('book.empty'))); return; }
  const right = item && item.id !== held?.id ? sheet(item, true) : held ? el('p', 'muted', tr('book.beside_what')) : null; read.replaceChildren(...(held ? [sheet(held, false)] : []), ...(right ? [right] : []));
  for (const v of read.querySelectorAll('.view')) { const over = () => v.scrollHeight > v.clientHeight + 2; if (over()) v.querySelector('canvas')?.remove(); if (over()) v.classList.add('tight'); }      // 글이 길면 그림을 걷고, 그래도 넘치면 작은 글씨로
}
/** 한 장: 그림, 이름, 글. act 면 할 수 있는 일(보여 준다 · 다시 떠올린다)도 붙인다 */
function sheet(item, act) {
  const d = el('div', item.text.split('\n').length > 4 ? 'view long' : 'view'); d.append(...(item.kind === 'roof' ? [] : [item.kind ? picture(item.id) : face(item.npc)]), el('b', '', item.name), el('p', '', item.kind ? item.text : `"${item.text}"`)); if (!act) return d;
  if (choosing && item.kind) { const b = el('button', 'btn use', choosing.label); b.onclick = () => use(item); d.append(b); } else if (choosing) d.append(el('p', 'muted', tr('book.no_said')));
  else if (item.kind === 'memory') { const b = el('button', 'btn use', tr('book.replay')); b.onclick = async () => { playing = true; await film(item.id, item.lines, { name: item.name }); playing = false; }; d.append(b); }
  return d;
}
function pair() { if (held) held = null; else if (at) held = at; else return; sfx.tick(); look(at); }
duo.onclick = pair;
addEventListener('keydown', (e) => { if (e.code !== 'KeyC' || e.metaKey || e.ctrlKey || e.repeat || root.classList.contains('hidden') || playing) return; e.preventDefault(); pair(); });
function use(item) { const c = choosing; if (!c) return; choosing = null; hide(); c.done({ id: item.id, name: item.name }); }

function render() {
  const s = store.state; const mine = s.clues.filter((c) => c.kind === 'memory').sort((a, b) => a.order - b.order || a.id.localeCompare(b.id));
  strip.replaceChildren(...mine.map((m) => { const b = el('button', `frame${fresh(m.id)}`); b.type = 'button'; b.dataset.id = m.id; const im = el('img'); im.src = thumb(m.art); im.alt = ''; b.append(im, el('span', '', m.name)); b.onclick = () => (at?.id === m.id && choosing ? use(m) : look(m)); return b; }),
    ...Array.from({ length: s.memories_total - mine.length }, () => { const b = el('span', 'frame none'); b.append(el('i', '', '?')); return b; }));
  root.querySelector('.count').textContent = tr('book.count', mine.length, s.memories_total);
  tabs.forEach((t) => { t.classList.toggle('on', t.dataset.tab === tab); t.classList.toggle('hidden', t.dataset.tab === 'roof' && (!!choosing || !s.roof.length)); t.classList.toggle('new', !choosing && (t.dataset.tab === 'said' ? s.testimonies : t.dataset.tab === 'roof' ? views(s) : s.clues.filter((c) => c.kind === 'clue')).some((c) => !seen.has(c.id)) && t.dataset.tab !== tab); });
  const rows = tab === 'clue' ? s.clues.filter((c) => c.kind === 'clue' && (!filter || filter(c))) : tab === 'roof' ? views(s) : [];
  if (choosing?.mixed) rows.sort((a, b) => a.name.localeCompare(b.name, 'ko'));
  if (tab !== 'said') list.replaceChildren(...rows.map((c) => { const b = el('button', `btn thing${fresh(c.id)}`, c.name); b.type = 'button'; b.dataset.id = c.id; b.onclick = () => (at?.id === c.id && choosing ? use(c) : look(c)); return b; }));
  else list.replaceChildren(...s.testimonies.map((v) => { const b = el('button', `btn thing told${v.lie_id && s.people[v.npc].contradicted.includes(v.lie_id) ? ' broken' : ''}${fresh(v.id)}`); const say = el('span', '', ''); say.append(el('small', '', s.people[v.npc].name), el('em', '', v.text)); b.append(face(v.npc), say); b.type = 'button'; b.dataset.id = v.id; b.onclick = () => look({ id: v.id, npc: v.npc, name: tr('book.words_of', s.people[v.npc].name), text: v.text }); return b; }));
  head.textContent = choosing?.head ?? '';
  if (!list.children.length) list.append(el('p', 'muted', tab === 'clue' ? tr('book.no_clue') : tr('book.no_said_yet')));
  list.scrollTop = 0; more();
}
function show() { root.classList.remove('hidden'); document.getElementById('toast').replaceChildren(); sfx.lift(); render(); look(choosing ? null : tab === 'clue' ? store.state.clues.filter((c) => c.kind === 'clue').at(-1) ?? store.state.clues.at(-1) : null); }
/** 한 번 펼쳐 봤으면 새것이 아니다. NEW 는 저번에 덮은 뒤로 들어온 것에만 붙는다 */
function hide() { root.classList.add('hidden'); held = null; [...store.state.clues, ...store.state.testimonies, ...views(store.state)].forEach((c) => seen.add(c.id)); }
function close() { hide(); sfx.close(); const c = choosing; choosing = null; filter = null; c?.done(null); }

tabs.forEach((t) => { t.onclick = () => { tab = t.dataset.tab; render(); const f = list.querySelector('.thing'); if (f) f.click(); else look(null); }; });
root.querySelector('.close').onclick = close;
menu({ on: () => !root.classList.contains('hidden') && !playing, items: () => [...root.querySelectorAll('button')], view: () => list, first: () => list.querySelector('.sel') ?? list.querySelector('.thing'), esc: () => { close(); return true; }, short: () => false });

export const book = {
  isOpen: () => !root.classList.contains('hidden'),
  toggle() { if (this.isOpen()) close(); else { choosing = null; show(); } }, close,
  /** 하나를 고른다. {id, name} 또는 null. mixed = 얻은 순서로 답이 짐작되지 않게 이름순으로 */
  pick({ head: h, label = tr('book.show'), mixed = false }) { return new Promise((done) => { choosing = { done, head: h, label, mixed }; tab = 'clue'; show(); }); },
};
