// 기억 수첩: 위는 그날 밤 순서로 늘어선 기억 여덟 칸, 아래는 모은 것과 들은 말. 사람에게 보여 줄 것을 고를 때도 쓴다.
import { store } from '../api.js';
import { sfx } from '../audio.js';
import { menu } from '../ui/kit.js';
import { film, thumb } from './film.js';

const root = document.getElementById('wbook'); const strip = root.querySelector('.strip8'); const list = root.querySelector('.things'); const read = root.querySelector('.read'); const head = root.querySelector('.ask'); const tabs = [...root.querySelectorAll('[data-tab]')];
let tab = 'clue'; let choosing = null; let at = null; let filter = null; let playing = false;
const el = (t, cls, text) => { const e = document.createElement(t); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };

function look(item) {
  at = item; root.querySelectorAll('.sel').forEach((e) => e.classList.remove('sel')); root.querySelector(`[data-id="${item?.id}"]`)?.classList.add('sel');
  read.replaceChildren(); if (!item) { read.append(el('p', 'muted', choosing ? '하나 골라 보자.' : '아직 아무것도 없다.')); return; }
  read.append(el('b', '', item.name), el('p', '', item.text));
  if (choosing) { const b = el('button', 'btn use', choosing.label); b.onclick = () => use(item); read.append(b); } else if (item.kind === 'memory') { const b = el('button', 'btn use', '다시 떠올린다'); b.onclick = async () => { playing = true; await film(item.id, item.lines, { name: item.name }); playing = false; }; read.append(b); }
}
function use(item) { const c = choosing; if (!c) return; choosing = null; hide(); c.done({ id: item.id, name: item.name }); }

function render() {
  const s = store.state; const mine = s.clues.filter((c) => c.kind === 'memory').sort((a, b) => a.order - b.order || a.id.localeCompare(b.id));
  strip.replaceChildren(...mine.map((m) => { const b = el('button', 'frame'); b.type = 'button'; b.dataset.id = m.id; const im = el('img'); im.src = thumb(m.art); im.alt = ''; b.append(im, el('span', '', m.name)); b.onclick = () => (at?.id === m.id && choosing ? use(m) : look(m)); return b; }),
    ...Array.from({ length: s.memories_total - mine.length }, () => { const b = el('span', 'frame none'); b.append(el('i', '', '?')); return b; }));
  root.querySelector('.count').textContent = `기억 ${mine.length}/${s.memories_total}`;
  tabs.forEach((t) => { t.classList.toggle('on', t.dataset.tab === tab); t.classList.toggle('hidden', !!choosing && t.dataset.tab === 'said'); });
  const rows = tab === 'clue' ? s.clues.filter((c) => c.kind === 'clue' && (!filter || filter(c))) : [];
  if (tab === 'clue') list.replaceChildren(...rows.map((c) => { const b = el('button', 'btn thing', c.name); b.type = 'button'; b.dataset.id = c.id; b.onclick = () => (at?.id === c.id && choosing ? use(c) : look(c)); return b; }));
  else list.replaceChildren(...s.testimonies.map((t) => { const b = el('button', `btn thing${t.lie_id && s.people[t.npc].contradicted.includes(t.lie_id) ? ' broken' : ''}`, t.text); b.type = 'button'; b.dataset.id = t.id; b.onclick = () => look({ id: t.id, name: s.people[t.npc].name, text: t.text }); return b; }));
  head.textContent = choosing?.head ?? '';
  if (!list.children.length) list.append(el('p', 'muted', tab === 'clue' ? '모은 것이 없다.' : '들은 말이 없다.'));
}
function show() { root.classList.remove('hidden'); sfx.lift(); render(); look(choosing ? null : tab === 'clue' ? store.state.clues.filter((c) => c.kind === 'clue').at(-1) ?? store.state.clues.at(-1) : null); }
function hide() { root.classList.add('hidden'); }
function close() { hide(); sfx.close(); const c = choosing; choosing = null; filter = null; c?.done(null); }

tabs.forEach((t) => { t.onclick = () => { tab = t.dataset.tab; render(); const f = list.querySelector('.thing'); if (f) f.click(); else look(null); }; });
root.querySelector('.close').onclick = close;
menu({ on: () => !root.classList.contains('hidden') && !playing, items: () => [...root.querySelectorAll('button')], view: () => list, first: () => list.querySelector('.sel') ?? list.querySelector('.thing'), esc: () => { close(); return true; }, short: () => false });

export const book = {
  isOpen: () => !root.classList.contains('hidden'),
  toggle() { if (this.isOpen()) close(); else { choosing = null; show(); } }, close,
  /** 하나를 고른다. {id, name} 또는 null */
  pick({ head: h, label = '이걸 보여 준다' }) { return new Promise((done) => { choosing = { done, head: h, label }; tab = 'clue'; show(); }); },
};
