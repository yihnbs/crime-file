// 수사 기록 = 수첩의 첫 화면. 증거물과 인물을 한 가지씩 골라 읽는다. 들은 말은 그 말을 한 사람 안에 있다. Z 를 누르면 같은 것이 추리 보드로 펼쳐진다 (notebook.js).
// 언제 어디서 얻었는지, 무슨 말을 물어서 들었는지는 서버가 준다 (state.pages, backend/app/records.py). 무엇이 이상한지는 적지 않는다.
// 거짓말로 드러난 증언에만 도장과 내가 들이민 증거가 붙는다.
import { tr } from '../i18n.js';
import { store } from '../api.js';
import { sfx } from '../audio.js';
import { BUST, MUG } from '../busts.js';
import { nameOf, people } from './board_plan.js';
import { evidence } from './evidence.js';

const el = document.getElementById('records'); const $ = (s) => el.querySelector(s);
const TABS = ['clue', 'person', 'folk']; const COL = 3; const ROW = 8; const LIST = 7;      // 아래 한 줄에 여덟, 증언은 한 번에 일곱
const at = { clue: null, say: null, person: null, folk: null };                         // 탭마다 고른 것. say 는 고른 사람의 말 가운데 하나
let tab = 'clue'; let big = false; const view = () => (tab === 'person' && big ? 'say' : tab);      // 인물을 크게 보면 그 사람의 말을 하나씩 읽는다
let sid = null; let book = null;          // big: 크게 보는 중. book: 추리 보드 쪽 일 (notebook.js 가 준다)

const tag = (name, cls, ...kids) => { const e = document.createElement(name); if (cls) e.className = cls; e.append(...kids.filter((k) => k !== null && k !== undefined && k !== '')); return e; };
const quote = (t) => (/["“]/.test(t) ? t : `“${t}”`);
const day = (n) => tr(`village.day.${n}`);
const when = (w) => (typeof w === 'string' ? w : w ? `${day(w.day)}${w.night ? ` ${tr('book.night')}` : w.day === 1 && store.state.case !== 'village' ? ` ${tr('book.noon')}` : ''}` : '');
const rows = (list) => { const d = tag('dl'); for (const [k, v] of list) if (v) d.append(tag('dt', '', tr(k)), tag('dd', '', v)); return d; };
const pairs = (list) => tag('dl', '', ...list.flatMap(([k, v]) => [tag('dt', '', k), tag('dd', '', v)]));
const load = {}; const image = (src) => (load[src] ||= (() => { const i = new Image(); i.src = src; return i.decode().then(() => i); })());
/** 얼굴 (대화창과 같이 크기를 맞춘 시트의 첫 칸) */
function face(id) {
  const c = tag('canvas', 'bust'); const b = BUST[id]; [c.width, c.height] = b ? MUG : [200, 200];
  if (b || id === 'jaekyung') image(b ? `assets/bust_${id}_s.png` : 'assets/portraits/jaegyeong_normal.png').then((i) => { if (b) c.getContext('2d').drawImage(i, 0, 0); else { [c.width, c.height] = [i.width, i.height]; c.getContext('2d').drawImage(i, 0, 0); } }).catch(() => {});
  return c;
}
const saidBy = (id) => store.state.testimonies.filter((t) => t.npc === id);
/** 마을에만 있는 판: 아홉 명의 얼굴과, 내가 들은 말 (서버 records.folk) */
const folk = () => Object.entries(store.state.pages?.folk ?? {}).map(([id, p]) => ({ id, ...p, name: nameOf(store.state, id) }));
const tabs = () => TABS.filter((t) => t !== 'folk' || folk().length); const after = () => tabs()[(tabs().indexOf(tab) + 1) % tabs().length];
const list = () => ({ folk, clue: () => store.state.clues, say: () => saidBy(at.person), person: () => people(store.state) })[view()]();
const key = (id, t = view()) => `${{ clue: 'c', say: 't', person: 'p' }[t]}:${id}`;
const spot = (l) => Math.max(0, l.findIndex((x) => x.id === at[view()]));          // 인물은 부를 때마다 새로 만들어져서 이름표로 찾는다
const now = () => { const l = list(); return l.find((x) => x.id === at[view()]) ?? l[0]; };

// ------------------------------------------------------------------ 화면
function head() {
  const n = { clue: store.state.clues.length, person: people(store.state).length, folk: '' };
  const fresh = (t) => t !== 'folk' && (t === 'clue' ? store.state.clues.some((x) => book.fresh(key(x.id, 'clue'))) : store.state.testimonies.some((x) => book.fresh(key(x.id, 'say'))));
  $('.tabs').replaceChildren(...tabs().map((t) => { const b = tag('button', `${t === tab ? 'on' : ''}${t !== tab && fresh(t) ? ' fresh' : ''}`, tr(`book.${t}`), tag('i', '', String(n[t]))); b.tabIndex = -1; b.onclick = () => turn(t); return b; }));
}
function act(label, k, fn) { const b = tag('button', 'act', label, tag('kbd', '', k)); b.tabIndex = -1; b.onclick = fn; return b; }
/** 아래 한 줄: 여덟 개씩 넘긴다 */
function strip(pic) {
  const l = list(); const i = spot(l); const from = Math.floor(i / ROW) * ROW; const ul = tag('ul');
  for (const x of l.slice(from, from + ROW)) { const li = tag('li', `${x === l[i] ? 'on' : ''}${(tab === 'clue' ? book.fresh(key(x.id)) : saidBy(x.id).some((t) => book.fresh(key(t.id, 'say')))) ? ' fresh' : ''}`, pic(x), tag('span', '', x.name)); li.onclick = () => (x.id === at[tab] ? grow() : choose(x.id)); ul.append(li); }
  const flip = (to, mark) => { const b = tag('button', 'flip', mark); b.tabIndex = -1; b.disabled = to < 0 || to >= l.length; b.onclick = () => choose(l[to].id); return b; };
  return tag('div', 'strip-row', flip(from - ROW, '◀'), ul, flip(from + ROW, '▶'));
}
const PAGE = {
  clue(x) {
    const n = store.state.pages?.clues?.[x.id] ?? {};
    if (n.call) return [tag('main', '', tag('div', 'pic', evidence(x.id, x.name)), tag('div', 'txt', tag('h2', '', n.call.title), pairs(n.call.rows), tag('p', '', n.call.brief), act(tr('book.closer'), 'J', grow))), strip((c) => evidence(c.id, c.name))];
    return [tag('main', '', tag('div', 'pic', evidence(x.id, x.name)), tag('div', 'txt', tag('h2', '', x.name), rows([['book.kind', n.kind], ['book.from', n.from], ['book.when', when(n.got)]]), tag('p', '', x.text), act(tr(n.paper ? 'book.paper' : 'book.closer'), 'J', grow))), strip((c) => evidence(c.id, c.name))];
  },
  say(x) {
    const l = list(); const i = l.indexOf(x); const from = Math.max(0, Math.min(i - (LIST >> 1), l.length - LIST)); const n = store.state.pages?.said?.[x.id] ?? {}; const who = people(store.state).find((p) => p.id === x.npc);
    const ul = tag('ul', 'says', ...l.slice(from, from + LIST).map((t) => { const li = tag('li', `${t === x ? 'on' : ''}${t.broken ? ' lie' : ''}${book.fresh(key(t.id)) ? ' fresh' : ''}`, face(t.npc), tag('b', '', nameOf(store.state, t.npc)), tag('span', '', t.text)); li.onclick = () => choose(t.id); return li; }));
    const by = x.broken && store.state.clues.find((c) => c.id === book.proof(key(x.id)));
    const name = tag('div', '', tag('h2', '', tr('board.said_by', nameOf(store.state, x.npc))), tag('small', '', job(x.npc, who)));
    return [tag('main', 'split', ul, tag('div', 'txt', tag('div', 'who', face(x.npc), name, x.broken ? tag('em', 'stamp', tr('book.lie')) : null), rows([['book.heard', when(n.got)], ['book.where', n.at], ['book.asked', n.ask]]), n.slip ? tag('p', 'why', tr('book.slip')) : null, n.memo ? tag('p', 'why', n.memo) : null, tag('p', `q${x.broken ? ' cut' : ''}`, quote(x.text)),
      by ? tag('div', 'proof', evidence(by.id, by.name), tag('div', '', tag('small', '', tr('book.proof')), tag('b', '', by.name), tag('span', '', by.text))) : null))];
  },
  folk(x) {
    return [tag('main', 'folk', ...list().map((p) => { const c = tag('section', p === x || p.id === x.id ? 'on' : '', face(p.id), tag('small', '', p.role), tag('div', '', tag('h2', '', p.name), ...p.rows.flatMap((r) => [tag('p', r.truth ? 'cut' : '', quote(r.text)), r.truth ? tag('p', 'truth', r.truth) : null]))); c.onclick = () => (p.id === at.folk ? grow() : choose(p.id)); return c; }))];
  },
  person(x) {
    const n = store.state.pages?.people?.[x.id] ?? {}; const said = saidBy(x.id);
    return [tag('main', '', tag('div', 'pic', face(x.id)), tag('div', 'txt', tag('h2', '', x.name), rows([['book.job', x.role], ['book.age', n.age ? tr('book.years', n.age) : ''], ['book.met', n.at]]), n.about ? tag('p', '', n.about) : null,
      said.length ? tag('div', 'heard', tag('small', '', tr('book.said_n', said.length)), act(tr('book.say_closer'), 'J', grow), ...said.slice(-3).map((t) => tag('p', t.broken ? 'cut' : '', quote(t.text)))) : null, n.kept?.length ? tag('p', 'kept', tr('book.kept', n.kept.join(', '))) : null)), strip((p) => face(p.id))];
  },
};
const job = (id, p) => { const n = store.state.pages?.people?.[id]?.age; return [p?.role ?? '', n ? tr('book.years', n) : ''].filter(Boolean).join(' · '); };
/** 크게 보기: 그림을 키우고, 원본 문서나 적어 둔 메모를 옆에 편다 */
function closer(x) {
  const { call } = store.state.pages?.clues?.[x.id] ?? {}; const who = { me: tr('me'), jaekyung: tr('name.jaekyung') };
  if (call) return tag('main', 'big', tag('div', 'pic', evidence(x.id, x.name)), tag('div', 'txt', tag('h2', '', call.title), pairs(call.rows), tag('ul', 'call', ...call.lines.map((l) => tag('li', l.who ? '' : 'act-line', l.who ? tag('b', '', who[l.who]) : null, tag('span', '', l.who ? l.text : `(${l.text})`))))));
  const paper = store.state.pages?.clues?.[x.id]?.paper; const lines = book.memo(x); const more = book.learned(key(x.id));
  return tag('main', 'big', tag('div', 'pic', evidence(x.id, x.name)), tag('div', 'txt', tag('h2', '', paper?.title ?? x.name), paper ? tag('pre', '', paper.body) : tag('ul', 'memo', ...lines.map((t) => tag('li', '', t))), more.length ? tag('ul', 'memo mine', ...more.map((t) => tag('li', '', t))) : null));
}
function render() {
  if (!store.state) return; if (sid !== store.state.sid) { sid = store.state.sid; Object.assign(at, { clue: null, say: null, person: null, folk: null }); tab = 'clue'; big = false; }
  if (tab === 'person') at.person ??= people(store.state)[0]?.id ?? null; if (big && !list().length) big = false;
  const v = view(); const x = now(); if (x) { at[v] = x.id; if (v === 'folk') { /* 읽음 표시는 그 사람의 말을 열 때 */ } else if (v !== 'person') book.saw(key(x.id)); else for (const t of saidBy(x.id)) book.saw(key(t.id, 'say')); } if (!x) big = false;
  $('.page').replaceChildren(...(x ? (big && v === 'clue' ? [closer(x)] : PAGE[v](x)) : [tag('main', 'none', tag('p', '', tr('book.no_clue')))])); el.dataset.tab = v; head();
  const l = list(); const i = spot(l) + 1;
  $('footer').replaceChildren(...[[v === 'say' ? '▲ ▼' : v === 'folk' ? '◀ ▶ ▲ ▼' : '◀ ▶', tr('keys.pick')], ...(v === 'folk' ? [['J', tr('book.said_all')]] : []), ['Tab', tr(`book.${after()}`)], ...(big ? [['Esc', tr('book.small')]] : [])].flatMap(([k, t]) => [tag('kbd', '', k), tag('em', '', t)]), tag('span', '', l.length ? `${i} / ${l.length}` : ''));
}

// ------------------------------------------------------------------ 조작
function choose(id) { if (!id || id === at[view()]) return; at[view()] = id; sfx.tick(); render(); }
function move(n) { const l = list(); const i = spot(l) + n; if (l[i]) choose(l[i].id); }
function turn(t) { if (t === tab) return; tab = t; big = false; sfx.click(); render(); }
function grow() {
  if (tab === 'folk') { if (!saidBy(at.folk).length) return; at.person = at.folk; tab = 'person'; } if (!big && tab === 'person') { if (!saidBy(at.person).length) return; at.say = null; } big = !big; if (big) sfx.lift(); else sfx.click(); render(); }
addEventListener('keydown', (e) => {
  if (!records.isOpen() || e.metaKey || e.ctrlKey || e.altKey) return; let used = true; const c = e.code; const txt = () => $('.page .txt');
  if (e.key === 'Tab') turn(after());
  else if (c === 'ArrowLeft' || c === 'KeyA') move(-1); else if (c === 'ArrowRight' || c === 'KeyD') move(1);
  else if (['ArrowUp', 'KeyW', 'ArrowDown', 'KeyS'].includes(c)) { const n = c === 'ArrowUp' || c === 'KeyW' ? -1 : 1; if (view() === 'say') move(n); else if (view() === 'folk') move(n * COL); else txt()?.scrollBy({ top: n * 60, behavior: 'smooth' }); }
  else if (c === 'KeyJ' || c === 'Space' || e.key === 'Enter') { if (!e.repeat && now()) grow(); }
  else if (e.key === 'Escape') { if (big) grow(); else book.close(); }
  else if (c === 'KeyZ') { if (!e.repeat) book.board(); }
  else used = c === 'KeyL' || c === 'KeyP';                                  // 수첩을 연 채로 다른 창을 겹쳐 열지 않는다
  if (used) { e.preventDefault(); e.stopPropagation(); }
}, true);
$('.to-board').addEventListener('click', () => book.board()); $('.close').addEventListener('click', () => book.close());

export const records = {
  isOpen: () => !el.classList.contains('hidden'),
  /** work: { close, board, fresh(key), saw(key), proof(증언 key) → 증거, memo(증거) → 줄, learned(key) → 줄 } */
  open(work) { book = work; big = false; el.classList.remove('hidden'); render(); },
  hide() { el.classList.add('hidden'); },
  show: (t) => turn(t),
  render,
};
