// 게임 속 노트북: 사내 문서와 지금까지 들은 말을 의미 검색(VectorDB)하고, 문서 속 링크를 따라 파고든다.
// - 들은 말은 친 말과 뜻이 가까운 것만 그대로 보여 준다. 어긋나는지는 알려 주지 않는다
// - 문서 속 밑줄 낱말: 누르면 검색창에 자동으로 타자가 쳐지고 검색된다 (무료)
// - 관련 문서: 바로 연다. 어떤 문서는 검색에 안 뜨고 여기서만 이어진다
// - 지난 기록: 찾아본 말과 본 문서가 저장과 함께 남는다. 다시 봐도 횟수를 쓰지 않는다
// - 지나온 길(빵부스러기)로 되돌아간다. 본 문서는 보라색, 안 본 문서는 NEW
import { LANG, tr } from '../i18n.js';
import { api, store } from '../api.js';
import { sfx } from '../audio.js';
import { toast, tellClues } from './fx.js';
import { ico, menu, pick } from './kit.js';

const el = document.getElementById('laptop');
const form = el.querySelector('.searchbar');
const input = form.querySelector('input');
const leftEl = el.querySelector('.win-bar .left');
const trailEl = el.querySelector('.trail');
const results = el.querySelector('.results');
const docEl = el.querySelector('.doc');
const TYPE = { log: tr('doc.log'), record: tr('doc.record'), mail: tr('doc.mail'), notice: tr('doc.notice'), chat: tr('doc.chat'), news: tr('doc.news'), hr: tr('doc.hr'), web: tr('doc.web'), file: tr('doc.file') };
const LOCK = { warrant: tr('laptop.need_warrant'), server: tr('laptop.need_server') };
const icon = (type) => ico(`t-${TYPE[type] ? type : 'file'}`);
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

let onEvent = () => {}; let later = null;      // later: 문서를 다 읽고 닫으면 알릴 일
let afterClose = () => {};
let trail = [];            // [{kind:'search', q, results, free} | {kind:'doc', id, title}]
let busy = false;
let shown = null;          // 지금 화면이 어느 판의 것인가. 다른 판을 열면 처음 화면부터
const visited = { has: (id) => !!store.state?.read?.some((d) => d.id === id) };
let terms = [];
let termRe = null;
api.glossary().catch(() => null).then((list) => {
  if (!list) return;                // 못 불러왔으면 낱말 풀이 없이 간다
  terms = list;
  const words = list.map((x) => x.term).sort((a, b) => b.length - a.length).map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  termRe = new RegExp(`(${words.join('|')})`, 'g');
});

const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

const SENDER = new RegExp(`^(\\d\\d:\\d\\d)\\s+(?:([^:(]{1,${Math.round(8 * LANG.stretch)}}):\\s*)?(.*)$`); const LABEL = new RegExp(`^([^:0-9]{1,${Math.round(10 * LANG.stretch)}}):\\s+(.*)$`);   // 메신저의 보낸 사람, 기록의 칸 이름
function linkify(text) {
  const safe = esc(text);
  if (!termRe) return safe;
  return safe.replace(termRe, (w) => {
    const q = terms.find((v) => v.term === w)?.q ?? w;
    return `<a class="kw" data-q="${esc(q)}">${w}</a>`;
  });
}

function refreshLeft() {
  leftEl.innerHTML = `${ico('mag')}${tr('laptop.left', store.state?.searches_left ?? '-')}`;
}

// ---------------------------------------------------------------- 지나온 길
function renderTrail() {
  trailEl.innerHTML = (trail.length ? `<a class="home"><span>${tr('laptop.past')}</span></a><span>›</span>` : '') + trail.map((c, i) => {
    const label = c.kind === 'search' ? `${ico('mag')}<span>${esc(c.q)}</span>` : `${ico('file')}<span>${esc(c.title)}</span>`;
    return i === trail.length - 1 ? `<b>${label}</b>` : `<a data-i="${i}">${label}</a>`;
  }).join('<span>›</span>');
  trailEl.querySelector('.home')?.addEventListener('click', () => { if (busy) return; sfx.click(); showHome(); });
  trailEl.querySelectorAll('a[data-i]').forEach((a) => {
    a.onclick = () => {
      sfx.click();
      const i = +a.dataset.i;
      trail = trail.slice(0, i + 1);
      const c = trail[i];
      if (c.kind === 'search') showResults(c);
      else openDoc(c.id, { push: false });
    };
  });
}

function push(crumb) {
  trail.push(crumb);
  if (trail.length > 7) trail = trail.slice(-7);
}

// ---------------------------------------------------------------- 검색
/** 제목 앞뒤의 표시: 잠긴 자물쇠, 아직 안 본 문서 */
const mark = (locked, seen, title) => `${locked ? ico('lock') : ''}<span>${esc(title)}</span>${!seen && !locked ? '<i class="new-tag">NEW</i>' : ''}`;
const KEPT = `<i class="kept">${tr('laptop.kept')}</i>`;
function resultRow(r) {
  const d = document.createElement('div');
  const seen = visited.has(r.id);
  d.className = 'result' + (r.locked ? ' locked' : '') + (seen ? ' seen' : '');
  d.innerHTML = `${icon(r.type)}<div class="t">${mark(r.locked, seen, r.title)}${r.kept ? KEPT : ''}</div><time>${r.date ?? ''}</time>
    <div class="m"><b>${TYPE[r.type] ?? r.type}</b>${esc(r.locked ? LOCK[r.unlock] ?? tr('laptop.closed') : r.snippet)}</div>`;
  d.onclick = () => openDoc(r.id);
  return d;
}

function showResults(crumb) {
  renderTrail();
  docEl.classList.add('hidden');
  results.classList.remove('hidden');
  results.innerHTML = crumb.free ? `<p class="free">${ico('link')}${tr('laptop.hint_free')}</p>` : '';
  if (crumb.said.length) results.innerHTML += `<h4>${tr('laptop.said')}</h4>${crumb.said.map((s) => `<p class="said"><b>${esc(s.name)}</b><span>${esc(s.text)}</span></p>`).join('')}<h4>${tr('laptop.docs')}</h4>`;
  if (!crumb.results.length) results.innerHTML += `<p class="muted">${tr('laptop.none', esc(crumb.q))}${crumb.said.length ? '' : tr('laptop.not_cost')}${crumb.meant ? '' : tr('laptop.try')}</p>${crumb.meant ? `<p>${tr('laptop.meant', `<a class="kw meant" data-q="${esc(crumb.meant)}">${esc(crumb.meant)}</a>`)}</p>` : ''}`;
  results.querySelectorAll('.meant').forEach((a) => { a.onclick = () => autoType(a.dataset.q); });
  for (const r of crumb.results) results.appendChild(resultRow(r));
  results.scrollTop = 0; if (crumb.results.length) pick(results.querySelector('.result'), true);   // 이어서 Enter 로 열 수 있게
}

/** 처음 화면: 쓰는 법과 지난 기록. 새것이 앞에 온다 */
function showHome() {
  trail = []; renderTrail(); input.value = '';
  docEl.classList.add('hidden'); results.classList.remove('hidden');
  const words = [...store.state.searched ?? []].reverse(); const docs = [...store.state.read ?? []].reverse();
  results.innerHTML = `<p class="muted">${tr('laptop.intro')}</p>`
    + (words.length ? `<h4>${tr('laptop.past_words')}</h4><p class="past">${words.map((q) => `<a class="kw meant" data-q="${esc(q)}">${esc(q)}</a>`).join('')}</p>` : '')
    + (docs.length ? `<div class="related"><h4>${tr('laptop.past_docs')}</h4><ul>${docs.map((d) => `<li class="seen" data-id="${d.id}">${icon(d.type)}<span class="ty">${TYPE[d.type] ?? d.type}</span><span>${esc(d.title)}</span></li>`).join('')}</ul></div>` : '');
  results.querySelectorAll('.meant').forEach((a) => { a.onclick = () => { if (busy) return; sfx.click(); input.value = a.dataset.q; runSearch(a.dataset.q); }; });
  results.querySelectorAll('.related li').forEach((li) => { li.onclick = () => openDoc(li.dataset.id); });
  results.scrollTop = 0;
}

async function runSearch(q) {
  results.classList.remove('hidden');
  docEl.classList.add('hidden');
  results.innerHTML = `<p class="muted">${tr('laptop.busy')}</p>`;
  try {
    const r = await api.search(q);
    const crumb = { kind: 'search', q, results: r.results, said: r.said, free: r.free, meant: r.meant };
    push(crumb);
    showResults(crumb);
  } catch (err) {
    sfx.deny();
    toast(err.message, 'warn');
    results.innerHTML = '';
  }
  refreshLeft();
}

/** 검색창에 한 글자씩 타닥타닥 쳐 넣고 엔터 */
async function autoType(q) {
  if (busy) return;
  busy = true;
  input.value = '';
  input.classList.add('typing');
  for (const ch of q) {
    input.value += ch;
    if (ch !== ' ') sfx.key();
    await wait(55 + Math.random() * 60);
  }
  await wait(180);
  sfx.enter();
  input.classList.remove('typing');
  await runSearch(q);
  busy = false;
}

// ---------------------------------------------------------------- 문서
/** 글을 그 기록답게 짠다: 시각이 찍힌 줄은 칸을 맞추고, 메신저는 보낸 사람을, 메일은 주고받은 사람을 앞에 세운다. 글은 한 자도 고치지 않는다 */
function setBody(d) {
  const lines = d.body.split('\n'); const cell = (k, v, cls = '') => `<div class="ln ${cls}"><span>${esc(k)}</span><span>${linkify(v)}</span></div>`;
  if (d.type === 'mail') { const m = d.title.match(/\((.+?) → (.+?)\)/); return `${m ? cell(tr('laptop.from'), m[1], 'to') + cell(tr('laptop.to'), m[2], 'to') : ''}<pre>${linkify(d.body)}</pre>`; }
  if (d.type === 'chat') return lines.map((l) => { const m = l.match(SENDER); return m ? `<div class="ln msg"><span>${m[1]}</span><b>${esc(m[2] ?? '')}</b><span>${linkify(m[3])}</span></div>` : cell('', l); }).join('');
  if (['log', 'record', 'hr'].includes(d.type)) return lines.map((l) => {
    if (l.startsWith('※')) return cell('※', l.slice(1).trim(), 'aside'); const at = l.match(/^((?:D-\d+\s+)?\d{1,2}:\d\d(?:~\d{1,2}:\d\d)?)\s+(.*)$/); if (at) return cell(at[1], at[2], 'row');
    const k = l.match(LABEL); return k ? cell(k[1], k[2], 'row') : `<div class="ln head">${linkify(l)}</div>`;
  }).join('');
  return `<pre>${linkify(d.body)}</pre>`;
}
async function openDoc(id, { push: doPush = true } = {}) {
  if (busy) return;
  sfx.click();
  const r = await api.openDoc(id).catch((e) => { toast(e.message, 'warn'); });
  if (!r) return;
  const d = r.doc;
  if (doPush) push({ kind: 'doc', id: d.id, title: d.title });
  renderTrail();
  results.classList.add('hidden');
  docEl.classList.remove('hidden');
  docEl.scrollTop = 0;
  if (d.locked) {
    const how = d.unlock === 'warrant'
      ? `<p>${tr('laptop.locked_warrant')}</p><button class="btn warrant">${tr('laptop.warrant')}</button>`
      : `<p>${tr('laptop.locked_server')}</p>`;
    docEl.innerHTML = `<h3>${ico('lock')}${esc(d.title)}</h3>${how}`;
    docEl.querySelector('.warrant')?.addEventListener('click', () => warrant(d.id));
    return;
  }
  const rel = (r.related || []).map((x) => {
    const seen = visited.has(x.id);
    return `<li class="${x.locked ? 'locked' : ''} ${seen ? 'seen' : ''}" data-id="${x.id}">
      ${icon(x.type)}<span class="ty">${TYPE[x.type] ?? x.type}</span>${mark(x.locked, seen, x.title)}${x.locked ? `<em>${LOCK[x.unlock] ?? ''}</em>` : x.kept ? KEPT : ''}</li>`;
  }).join('');
  docEl.innerHTML = `<div class="sheet ${d.type}"><header>${icon(d.type)}<span>${TYPE[d.type] ?? d.type}</span><time>${d.date ?? ''}</time></header><h3>${esc(d.title)}</h3>${setBody(d)}</div>
    ${rel ? `<div class="related"><h4>${ico('link')}${tr('laptop.related')}</h4><ul>${rel}</ul></div>` : ''}`;
  docEl.querySelectorAll('a.kw').forEach((a) => { a.onclick = () => autoType(a.dataset.q); });
  docEl.querySelectorAll('.related li').forEach((li) => { li.onclick = () => openDoc(li.dataset.id); });
  if (store.state.clues.some((c) => c.id === d.clue)) docEl.querySelector('header').insertAdjacentHTML('beforeend', KEPT);
  if (r.clue) { sfx.clue(); tellClues([r.clue]); }
  later = r.event ?? later;
}

async function warrant(id) {
  try {
    const r = await api.warrant(id);
    sfx.clue();
    toast(tr('laptop.warrant_ok'), 'clue');
    trail.pop();
    await openDoc(id);
    if (r.event) { later = null; laptop.close(); onEvent(r.event); }
  } catch (e) {
    sfx.deny();
    toast(e.message, 'warn');
  }
}

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const q = input.value.trim();
  if (!q || busy) return;
  sfx.enter();
  await runSearch(q);
});
const lastQuery = () => trail.findLast((c) => c.kind === 'search')?.q;

el.querySelector('.close').addEventListener('click', () => laptop.close());

menu({
  on: () => laptop.isOpen(), input, sent: () => lastQuery(), view: () => (docEl.classList.contains('hidden') ? results : docEl),
  items: () => [input, ...el.querySelectorAll('.trail a, .results .meant, .result, .doc .warrant, .doc .kw, .related li')].filter((x) => x.getClientRects().length),
});

export const laptop = {
  setEventHandler(fn) { onEvent = fn; },
  onClose(fn) { afterClose = fn; },
  isOpen: () => !el.classList.contains('hidden'),
  toggle() { this.isOpen() ? this.close() : this.open(); },
  open() { sfx.open(); refreshLeft(); if (shown !== store.sid || !trail.length) { shown = store.sid; showHome(); } else renderTrail(); el.classList.remove('hidden'); input.focus(); },
  close() { sfx.close(); el.classList.add('hidden'); input.blur(); afterClose(); const ev = later; later = null; if (ev) onEvent(ev); },
};
