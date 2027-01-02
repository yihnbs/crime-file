// 게임 속 노트북 = 인터넷 창. 사내 문서와 지금까지 들은 말을 의미 검색(VectorDB)하고, 문서 속 링크를 따라 파고든다.
// - 들은 말은 친 말과 뜻이 가까운 것만 그대로 보여 준다. 어긋나는지는 알려 주지 않는다
// - 첫 탭은 통합조회(찾기, 결과, 지난 기록)이고, 문서는 저마다 새 탭으로 열린다. ◀ ▶ 는 지나온 화면을 오간다
// - 문서 속 밑줄 낱말: 누르면 검색창에 자동으로 타자가 쳐지고 검색된다
// - 관련 문서: 바로 연다. 어떤 문서는 검색에 안 뜨고 여기서만 이어진다
// - 지난 기록: 찾아본 말과 본 문서가 저장과 함께 남는다. 본 문서는 보라색
// - 첫 화면에는 내 수첩에 이미 적힌 이름과 낱말을 늘어놓는다. 무엇을 쳐야 할지 몰라도 누르면 찾아진다. 수첩에 없는 말은 내놓지 않는다
import { LANG, tr } from '../i18n.js';
import { api, store } from '../api.js';
import { sfx } from '../audio.js';
import { TOUCH } from '../touch.js';
import { toast, tellClues } from './fx.js';
import { menu, pick } from './kit.js';

const el = document.getElementById('laptop'); const $ = (s) => el.querySelector(s);
const form = $('.find'); const input = form.querySelector('input'); const web = $('.web'); const body = $('.body');
const TYPES = ['log', 'record', 'mail', 'notice', 'chat', 'news', 'hr', 'web', 'file'];
const kind = (t) => (TYPES.includes(t) ? t : 'file'); const TYPE = (t) => tr(`doc.${kind(t)}`); const SITE = (t) => tr(`site.${kind(t)}`);
const LOCK = { warrant: tr('laptop.need_warrant'), server: tr('laptop.need_server') };
const GROUP = { news: 'news', mail: 'mail' };                                  // 나머지 문서는 모두 '기록'
const DOCS = 4;                                                                // 한 번에 열어 두는 문서 탭
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

let onEvent = () => {}; let later = null;      // later: 문서를 다 읽고 닫으면 알릴 일
let afterClose = () => {};
let tabs = []; let hist = []; let at = -1;     // 탭과 지나온 화면. 화면 하나는 { kind: 'home' | 'past' | 'search' | 'doc', ... }
let busy = false;
let shown = null;          // 지금 화면이 어느 판의 것인가. 다른 판을 열면 처음 화면부터
const page = () => hist[at];
const seen = (id) => !!store.state?.read?.some((d) => d.id === id);
const kept = (id) => store.state.clues.some((c) => c.id === id);
const lookedOn = (key) => { const n = store.state.pages?.looked?.[key]; return n ? tr(`village.day.${n}`) : ''; };      // 금요일, 토요일, 일요일
let terms = [];
let termRe = null;
api.glossary().catch(() => null).then((list) => {
  if (!list) return;                // 못 불러왔으면 낱말 풀이 없이 간다
  terms = list;
  const words = list.map((x) => x.term).sort((a, b) => b.length - a.length).map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  termRe = new RegExp(`(${words.join('|')})`, 'g');
});

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const SENDER = new RegExp(`^(\\d\\d:\\d\\d)\\s+(?:([^:(]{1,${Math.round(8 * LANG.stretch)}}):\\s*)?(.*)$`); const LABEL = new RegExp(`^([^:0-9]{1,${Math.round(10 * LANG.stretch)}}):\\s+(.*)$`);   // 메신저의 보낸 사람, 기록의 칸 이름
const linkify = (text) => (termRe ? esc(text).replace(termRe, (w) => `<a class="kw" data-word="${esc(terms.find((v) => v.term === w)?.q ?? w)}">${w}</a>`) : esc(text));
const plain = (title) => title.replace(/^\[[^\]]+\]\s*/, '');                   // 앞에 붙은 [메일], [사내공지]. 어디서 온 글인지는 화면이 말해 준다
const date = (d) => { const n = +(/^D-(\d+)$/.exec(d ?? '')?.[1] ?? NaN); return Number.isNaN(n) ? d ?? '' : n > 4 ? tr('laptop.before', n - 4) : tr(`laptop.d${n}`); };      // 상장(월요일)까지 며칠이 아니라, 사건이 난 목요일을 기준으로 말한다
/** 내 수첩에 이미 적힌 낱말 가운데 찾아볼 수 있는 것. 아직 안 찾은 것부터 */
function known() {
  if (!termRe) return []; const s = store.state; const done = s.searched ?? [];
  const text = [...s.clues.flatMap((c) => [c.name, c.text]), ...s.testimonies.map((t) => t.text), ...(s.met ?? []).map((id) => s.suspects[id]?.name ?? s.extras[id]?.name ?? '')].join('\n');
  const words = [...new Set((text.match(termRe) ?? []).map((w) => terms.find((v) => v.term === w).q))]; return [...words.filter((q) => !done.includes(q)), ...words.filter((q) => done.includes(q))];
}

// ---------------------------------------------------------------- 창틀: 탭, 앞뒤로, 주소
const NAME = { home: () => tr('laptop.new_tab'), past: () => tr('laptop.past'), search: (p) => tr('laptop.tab', p.q), doc: (p) => plain(p.title) };
function chrome() {
  const p = page();
  $('.tabs ul').innerHTML = tabs.map((t, i) => `<li class="${t === p ? 'on' : ''}" data-tab="${i}"><span>${esc(NAME[t.kind](t))}</span>${i ? `<i data-shut="${i}">×</i>` : ''}</li>`).join('');
  $('.prev').disabled = at <= 0; $('.next').disabled = at >= hist.length - 1;
  $('.url').textContent = p.kind === 'doc' ? SITE(p.type) : [tr('laptop.site'), p.kind === 'past' ? tr('laptop.past') : p.kind === 'search' ? p.q : ''].filter(Boolean).join(' › ');
  el.dataset.page = p.kind;
}
/** 화면 하나를 연다. keep: 지나온 길에 새로 적지 않는다 (앞뒤로 오갈 때) */
async function go(p, keep = false) {
  if (p.kind === 'doc') {
    const r = await api.openDoc(p.id).catch((e) => { toast(e.message, 'warn'); }); if (!r) return;
    Object.assign(p, { title: r.doc.title, type: r.doc.type, r }); later = r.event ?? later;
    const i = tabs.findIndex((t) => t.id === p.id); if (i > 0) tabs[i] = p; else { tabs.push(p); if (tabs.length > DOCS + 1) tabs.splice(1, 1); }
  } else tabs[0] = p;
  if (!keep) { hist = [...hist.slice(0, at + 1), p]; at = hist.length - 1; }
  draw(); if (p.r?.clue) { sfx.clue(); tellClues([p.r.clue]); p.r.clue = null; }
}
function draw() {
  const p = page(); chrome(); body.innerHTML = PAGE[p.kind](p); web.scrollTop = 0;
  if (p.kind === 'home' || p.kind === 'search') { input.value = p.q ?? ''; if (!TOUCH) { input.focus(); input.select(); } } else input.blur();
  const first = body.querySelector(p.kind === 'search' ? '.hits [data-doc]' : p.kind === 'home' ? '.none' : '[data-word], [data-doc], .warrant'); pick(first ?? (p.kind === 'home' ? input : null), true);   // 이어서 Enter 로 열 수 있게
}
function step(n) { if (busy || !hist[at + n]) return; at += n; const p = page(); locked(() => go(p, true)); }
async function locked(work) { if (busy) return; busy = true; try { await work(); } finally { busy = false; } }

// ---------------------------------------------------------------- 화면
const row = (d, extra = '') => `<a class="${seen(d.id) ? 'seen' : ''}${d.locked ? ' locked' : ''}" data-doc="${d.id}"><small>${TYPE(d.type)}</small><span>${esc(plain(d.title))}</span>${extra}</a>`;
const PAGE = {
  home() {
    const words = [...store.state.searched ?? []].reverse().slice(0, 5); const docs = [...store.state.read ?? []].reverse().slice(0, 5);
    return `<div class="start">${words.length ? `<ul class="words"><li class="h">${tr('laptop.past_words')}</li>${words.map((q) => `<li data-again="${esc(q)}"><span>${esc(q)}</span><time>${lookedOn(`q:${q}`)}</time></li>`).join('')}</ul>` : `<p class="intro">${tr('laptop.intro')}</p>`}
      ${known().length ? `<section class="known"><h3>${tr('laptop.known')}</h3><p>${known().map((q) => `<a class="kw${(store.state.searched ?? []).includes(q) ? ' seen' : ''}" data-word="${esc(q)}">${esc(q)}</a>`).join('')}</p></section>` : ''}
      ${docs.length ? `<section class="recent"><h3>${tr('laptop.past_docs')}</h3>${docs.map((d) => row(d)).join('')}</section>` : ''}</div>`;
  },
  search(p) {
    const f = p.f ?? 'all'; const in_ = (r) => f === 'all' || (GROUP[r.type] ?? 'log') === f; const said = p.said.map((s) => `<p class="said"><b>${esc(s.name)}</b><span>${esc(s.text)}</span></p>`).join('');
    const have = ['all', ...['news', 'mail', 'log'].filter((g) => p.results.some((r) => (GROUP[r.type] ?? 'log') === g)), ...(said ? ['said'] : [])];
    const hits = p.results.filter(in_).map((r) => `<li class="${seen(r.id) ? 'seen' : ''}" data-doc="${r.id}"><small>${SITE(r.type)}</small><div><b>${esc(plain(r.title))}</b><time>${date(r.date)}</time>${seen(r.id) ? `<em>${[tr('laptop.seen'), lookedOn(`d:${r.id}`)].filter(Boolean).join(' · ')}</em>` : ''}${r.kept ? `<em class="kept">${tr('laptop.kept')}</em>` : ''}</div>
      <p class="${r.locked ? 'lk' : ''}">${esc(r.locked ? LOCK[r.unlock] ?? tr('laptop.closed') : r.snippet)}</p></li>`).join('');
    const none = p.results.length ? '' : `<p class="nothing">${tr('laptop.none', esc(p.q))}${p.meant ? '' : tr('laptop.try')}</p>${p.meant ? `<p>${tr('laptop.meant', `<a class="kw" data-word="${esc(p.meant)}">${esc(p.meant)}</a>`)}</p>` : ''}`;
    return `<nav>${have.map((g) => `<a class="${g === f ? 'on' : ''}" data-f="${g}">${tr(`laptop.f_${g}`)}</a>`).join('')}</nav>
      <div class="cols">${f === 'said' ? `<div class="hits">${said}</div>` : `<div class="hits">${none}<ul>${hits}</ul></div>${said && f === 'all' ? `<aside><h3>${tr('laptop.said')}</h3>${said}</aside>` : ''}`}</div>`;
  },
  past() {
    const group = (list, key, line) => { let last = null; return [...list].reverse().map((x) => { const d = lookedOn(key(x)); const h = d && d !== last ? `<h4>${d}</h4>` : ''; last = d; return h + line(x); }).join('') || `<p class="nothing">${tr('laptop.empty')}</p>`; };
    return `<div class="past"><h2>${tr('laptop.past')}</h2><div class="cols"><section><h3>${tr('laptop.words')}</h3>${group(store.state.searched ?? [], (q) => `q:${q}`, (q) => `<a data-again="${esc(q)}"><span>${esc(q)}</span></a>`)}</section>
      <section><h3>${tr('laptop.past_docs')}</h3>${group(store.state.read ?? [], (d) => `d:${d.id}`, (d) => row(d))}</section></div></div>`;
  },
  doc(p) {
    const { doc: d, related: rel } = p.r; const [site, part] = SITE(d.type).split(' › '); const mail = d.type === 'mail' && d.title.match(/\((.+?)(?: → (.+?))?\)$/); const me = tr('name.jaekyung');
    const title = mail ? plain(d.title).replace(mail[0], '').trim() : plain(d.title); const note = !d.locked && kept(d.clue) ? `<em class="kept">${tr('laptop.kept')}</em>` : '';
    const text = d.locked ? `<p class="lk">${tr(d.unlock === 'warrant' ? 'laptop.locked_warrant' : 'laptop.locked_server')}</p>${d.unlock === 'warrant' ? `<button class="warrant" tabindex="-1" data-warrant="${d.id}">${tr('laptop.warrant')}</button>` : ''}` : lines(d);
    const head = mail ? `<dl>${[['from', mail[1]], ['to', mail[2] ?? ''], ['date', date(d.date)]].filter(([, v]) => v).map(([k, v]) => `<dt>${tr(`laptop.${k}`)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>` : '';
    const more = rel?.length ? `<aside><h3>${tr('laptop.related')}</h3>${rel.map((x) => row(x, x.locked ? `<em class="lk">${LOCK[x.unlock] ?? ''}</em>` : x.kept ? `<em class="kept">${tr('laptop.kept')}</em>` : '')).join('')}</aside>` : '';
    const side = mail ? `<div class="side"><b>${tr('laptop.box', me)}</b><span class="${mail[1] === me ? '' : 'on'}">${tr('laptop.inbox')}</span><span class="${mail[1] === me ? 'on' : ''}">${tr('laptop.outbox')}</span></div>` : '';
    return `<div class="site ${kind(d.type)}">${mail ? '' : `<div class="mast"><b>${site}</b><span>${part}</span></div>`}<div class="cols">${side}<article><h2>${esc(title)}</h2>${mail ? note : `<small>${date(d.date)}${note}</small>`}${head}${text}</article>${more}</div></div>`;
  },
};
/** 글을 그 기록답게 짠다: 시각이 찍힌 줄은 칸을 맞추고, 메신저는 보낸 사람을 앞에 세운다. 글은 한 자도 고치지 않는다 */
function lines(d) {
  const all = d.body.split('\n'); const cell = (k, v, cls = '') => `<div class="ln ${cls}"><span>${esc(k)}</span><span>${linkify(v)}</span></div>`;
  if (d.type === 'chat') return all.map((l) => { const m = l.match(SENDER); return m ? `<div class="ln msg"><span>${m[1]}</span><b>${esc(m[2] ?? '')}</b><span>${linkify(m[3])}</span></div>` : cell('', l); }).join('');
  if (['log', 'record', 'hr'].includes(d.type)) return all.map((l) => {
    if (l.startsWith('※')) return cell('※', l.slice(1).trim(), 'aside'); const t = l.match(/^((?:(?:D-\d+|[월화수목금토일]요일|(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day),?\s+)?\d{1,2}:\d\d(?:~\d{1,2}:\d\d)?)\s+(.*)$/); if (t) return cell(t[1], t[2], 'row');
    const k = l.match(LABEL); return k ? cell(k[1], k[2], 'row') : `<div class="ln head">${linkify(l)}</div>`;
  }).join('');
  return `<pre>${linkify(d.body)}</pre>`;
}

// ---------------------------------------------------------------- 찾기
async function find(q) {
  el.dataset.page = 'search'; body.innerHTML = `<p class="nothing busy">${tr('laptop.busy')}</p>`; input.value = q;
  try { const r = await api.search(q); await go({ kind: 'search', q, results: r.results, said: r.said, meant: r.meant }); } catch (err) { sfx.deny(); toast(err.message, 'warn'); draw(); input.value = q; }
}
/** 검색창에 한 글자씩 타닥타닥 쳐 넣고 엔터 */
async function type(q) {
  el.dataset.page = 'search'; body.innerHTML = ''; input.value = ''; input.classList.add('typing');
  for (const ch of q) { input.value += ch; if (ch !== ' ') sfx.key(); await wait(55 + Math.random() * 60); }
  await wait(180); sfx.enter(); input.classList.remove('typing'); await find(q);
}
async function warrant(id) {
  try {
    const r = await api.warrant(id); sfx.clue(); toast(tr('laptop.warrant_ok'), 'clue'); await go(page(), true);
    if (r.event) { later = null; laptop.close(); onEvent(r.event); }
  } catch (e) { sfx.deny(); toast(e.message, 'warn'); }
}

// ---------------------------------------------------------------- 조작
form.addEventListener('submit', (e) => { e.preventDefault(); if (TOUCH) input.blur(); const q = input.value.trim(); if (!q || busy) return; sfx.enter(); locked(() => find(q)); });
el.addEventListener('click', (e) => {
  const hit = (s) => e.target.closest(s); if (busy) return; let t;
  if (hit('.close')) return laptop.close();
  if ((t = hit('[data-shut]'))) { const gone = tabs.splice(+t.dataset.shut, 1)[0]; sfx.click(); if (gone === page()) locked(() => go(tabs[tabs.length - 1])); else chrome(); return; }
  if ((t = hit('[data-tab]'))) { const p = tabs[+t.dataset.tab]; if (p !== page()) { sfx.click(); locked(() => go(p)); } return; }
  if (hit('.prev')) { sfx.click(); return step(-1); } if (hit('.next')) { sfx.click(); return step(1); }
  if (hit('.fresh, .url')) { sfx.click(); locked(() => go({ kind: 'home' })); return; }
  if (hit('.hist')) return past();
  if ((t = hit('[data-word]'))) return void locked(() => type(t.dataset.word));
  if ((t = hit('[data-again]'))) { sfx.click(); return void locked(() => find(t.dataset.again)); }
  if ((t = hit('[data-doc]'))) { sfx.click(); return void locked(() => go({ kind: 'doc', id: t.dataset.doc })); }
  if ((t = hit('[data-f]'))) { sfx.click(); page().f = t.dataset.f; draw(); return; }
  if ((t = hit('[data-warrant]'))) locked(() => warrant(t.dataset.warrant));
});
function past() { sfx.click(); locked(() => go({ kind: 'past' })); }
addEventListener('keydown', (e) => {                       // 글 치는 칸이 없는 화면에서만 글자가 단축키다
  if (!laptop.isOpen() || busy || e.repeat || e.metaKey || e.ctrlKey || e.altKey || input.getClientRects().length) return;
  if (e.code === 'KeyH') past(); else if (e.key === 'Backspace') step(-1); else return; e.preventDefault(); e.stopPropagation();
}, true);
menu({
  on: () => laptop.isOpen(), input, sent: () => page()?.q, view: () => web,
  items: () => [...el.querySelectorAll('.tabs li, .bar button'), input, ...body.querySelectorAll('[data-f], [data-again], [data-word], [data-doc], .warrant')],
});

export const laptop = {
  setEventHandler(fn) { onEvent = fn; },
  onClose(fn) { afterClose = fn; },
  isOpen: () => !el.classList.contains('hidden'),
  toggle() { this.isOpen() ? this.close() : this.open(); },
  open() {
    sfx.open(); el.classList.remove('hidden');
    if (shown !== store.sid || !hist.length) { shown = store.sid; const p = { kind: 'home' }; tabs = [p]; hist = [p]; at = 0; }
    draw();
  },
  close() { sfx.close(); el.classList.add('hidden'); input.blur(); afterClose(); const ev = later; later = null; if (ev) onEvent(ev); },
};
