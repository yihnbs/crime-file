// 밤 병실의 증언 대결 (서버: backend/app/duel.py, 대본: content/witness/duel_<인물>.json).
// 증언을 한 줄씩 넘기며 캐묻거나 내민다. 무엇이 맞는지는 서버만 안다. 여기는 순서와 화면만 맡는다.
// 주소에 ?duel=mansu 를 붙이면 단서가 다 모인 상태로 바로 시작한다 (js/main.js).
import { SPEAK, tr } from '../i18n.js';
import { ApiError, bus, insist, reach, setAi, store } from '../api.js';
import { bgm, sfx, stopBgm } from '../audio.js';
import { BUST } from '../busts.js';
import { settings } from '../settings.js';
import { closeUp } from '../ui/closeup.js';
import { closeDialog, isOpen as talking, playAs, press as nextLine, say } from '../ui/dialog.js';
import { clash, closeEyes, openEyes, shake, toast } from '../ui/fx.js';
import { menu } from '../ui/kit.js';
import { dayEnd } from '../ui/night.js';
import { goHome, pause } from '../ui/pause.js';
import { picture, speaker } from './art.js';
import { book } from './book.js';

const root = document.getElementById('duel'); const $ = (s) => root.querySelector(s);
const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const el = (t, cls, text = '') => Object.assign(document.createElement(t), { className: cls, textContent: text });
const ui = { bust: $('.bust'), round: $('.round'), wary: $('.wary'), pips: $('.pips'), box: $('.say'), name: $('.say .who'), text: $('.say .words'), count: $('.say .count'), why: $('.why'), input: $('.why .field'), cards: $('.why .cards'), memo: $('.memo'), paper: $('.paper'), tip: $('.tip') };
const TUNE = ['ward', 'interro', 'tension'];
const STUCK = { miss: 2, idle: 75000 };                 // 이만큼 헛짚거나 오래 멈춰 있으면 문에 꽂힌 쪽지가 팔랑인다
let npc = 'mansu'; let at = 0; let busy = true; let on = false; let since = 0; let fresh = null; const heard = new Set();
const duel = () => store.state.duel;
const nameOf = (who) => ({ '': '', me: tr('me'), det: tr('name.det') }[who] ?? store.state.people[who].name);

// ------------------------------------------------------------------ 서버
function put(j) { store.state = j.state; store.sid = j.state.sid; setAi(j.ai); bus.dispatchEvent(new CustomEvent('witness', { detail: j.state })); return j; }
async function call(path, body = {}) {
  const r = await reach(`/api/w/duel/${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json', ...SPEAK }, body: JSON.stringify({ sid: store.sid, ...body }) });
  const j = await r.json().catch(() => ({})); if (!r.ok) throw new ApiError(r.status, j.detail); return put(j);
}

// ------------------------------------------------------------------ 화면
function face(f) { if (ui.bust.dataset.f === String(f)) return; ui.bust.dataset.f = f; ui.bust.style.setProperty('--f', f); ui.bust.style.animation = 'none'; void ui.bust.offsetWidth; ui.bust.style.animation = ''; }
/** 대본을 읽는다. 상대의 말은 가운데 큰 얼굴이 표정을 바꾸고, 나머지는 왼쪽에 작은 얼굴로 나온다 */
async function tell(rows) {
  root.classList.add('telling');
  try {
    for (const l of rows) {
      if (l.who === npc) face(l.face);
      await say([{ who: nameOf(l.who), id: l.who || undefined, text: l.text, mood: `f${l.face}`, portrait: !l.who || l.who === npc ? null : `${l.who === 'me' ? 'yeoreum' : l.who}_f${l.face}` }], { keepOpen: true });
    }
  } finally { closeDialog(); root.classList.remove('telling'); }
}
function wary() {
  const { wary: n, max } = duel(); const was = ui.pips.querySelectorAll('.on').length;
  ui.pips.replaceChildren(...Array.from({ length: max }, (_, i) => el('i', i < n ? 'on' : ''))); ui.wary.setAttribute('aria-label', tr('duel.wary_of', n, max));
  if (n > was) { ui.wary.classList.remove('up'); void ui.wary.offsetWidth; ui.wary.classList.add('up'); }
}
function draw() {
  const d = duel(); const l = d.lines[at = Math.max(0, Math.min(at, d.lines.length - 1))]; const why = d.stage === 'why';
  ui.round.textContent = d.title; wary(); ui.box.classList.toggle('hidden', d.stage !== 'say'); ui.why.classList.toggle('hidden', !why);
  if (d.stage === 'say') { face(l.face); ui.name.textContent = nameOf(npc); ui.text.textContent = l.text; ui.count.textContent = `${at + 1} / ${d.lines.length}`; ui.box.classList.toggle('new', fresh === l.id); if (fresh === l.id) fresh = null; }
  if (why) {
    const claim = d.lines.find((x) => x.id === d.at); const thing = store.state.clues.find((c) => c.id === d.shown);
    $('.why .claim').textContent = `"${claim.text}"`; $('.why .thing').textContent = thing.name; $('.why .pic').replaceChildren(picture(d.shown));
    $('.why form').classList.toggle('hidden', !!d.cards); $('.why .note').textContent = d.cards ? tr('duel.pick_why') : tr('duel.any_words');
    ui.cards.replaceChildren(...(d.cards ?? []).map((c) => { const b = el('button', 'btn', c.text); b.type = 'button'; b.dataset.card = c.id; return b; }));
  }
  helper();
}
/** 힌트 쪽지. 막혔을 때만 팔랑이고, 저절로 펼쳐지지는 않는다 */
/** 쪽지를 펼쳐 놓고 접을 때까지 기다린다. 증언은 뒤에 그대로 보인다 */
function read(text) {
  return new Promise((done) => {
    const fold = (e) => {
      if (e.type === 'keydown') { e.stopImmediatePropagation(); if (e.repeat || !['Enter', 'Space', 'Escape', 'KeyH'].includes(e.code)) return; }
      e.preventDefault(); e.stopPropagation(); removeEventListener('keydown', fold, true); root.removeEventListener('click', fold, true);
      ui.paper.classList.add('hidden'); root.classList.remove('reading'); sfx.close(); done();
    };
    ui.paper.firstElementChild.textContent = text; ui.paper.classList.remove('hidden'); root.classList.add('reading'); sfx.open();
    addEventListener('keydown', fold, true); root.addEventListener('click', fold, true);
  });
}
function helper() {
  ui.memo.classList.toggle('hidden', !settings.get('rookie') || !['say', 'why'].includes(duel()?.stage));
  ui.memo.classList.toggle('stuck', on && !busy && (duel().miss >= STUCK.miss || performance.now() - since > STUCK.idle));
}
setInterval(() => { if (on) helper(); }, 1000); settings.on('rookie', () => { if (on) helper(); });

// ------------------------------------------------------------------ 하는 일
const free = () => on && !busy && !talking() && !book.isOpen() && !pause.isOpen();
async function act(work) {
  if (!free()) return; busy = true; root.classList.add('busy'); ui.tip.classList.add('hidden');
  try { await work(); } catch (e) { closeDialog(); sfx.deny(); toast(e.message, 'warn'); } finally { busy = false; root.classList.remove('waiting', 'busy'); if (on) draw(); }
}
const go = (id) => { const i = duel().lines.findIndex((l) => l.id === id); if (i >= 0) { at = i; fresh = id; since = performance.now(); } };
function turn(d) { if (!free() || duel().stage !== 'say') return; const n = duel().lines.length; at = (at + d + n) % n; sfx.tick(); draw(); }
const ask = () => act(async () => { if (duel().stage !== 'say') return; const r = await call('press', { line: duel().lines[at].id }); await tell(r.lines); if (r.goto) { sfx.rush(); go(r.goto); } });
const show = () => act(async () => {
  if (duel().stage !== 'say') return; const l = duel().lines[at];
  const it = await book.pick({ head: `"${l.text}"`, label: tr('duel.hold_out'), mixed: true, said: true }); if (!it) return;
  const r = await call('show', { line: l.id, clue: it.id });
  const told = store.state.testimonies.find((t) => t.id === it.id); await closeUp(told ? speaker(told.npc) : picture(it.id), it.name, { ms: 700, away: 'them' });
  await follow(r);
});
async function answer(body) {
  root.classList.add('waiting'); const r = await call('why', body); root.classList.remove('waiting');
  if (r.kind === 'cards') { toast(tr('duel.no_ai'), 'note'); return; }
  if (body.text && r.kind !== 'near') ui.input.value = '';
  await follow(r, body.text ?? duelCard(body.card));
}
let lastCards = []; const duelCard = (id) => lastCards.find((c) => c.id === id)?.text;
/** 내민 뒤, 까닭을 말한 뒤에 벌어지는 일. said = 방금 내가 직접 한 말 */
async function follow(r, said) {
  if (said) { ui.why.classList.add('hidden'); await tell([{ who: 'me', face: 0, text: said }]); }
  if (r.kind === 'wrong' || r.kind === 'full') { sfx.deny(); wary(); }
  if (r.kind === 'turn') shake();
  if (r.lines.length) await tell(r.lines);
  if (r.goto) go(r.goto);
  if (r.kind === 'broke' || r.kind === 'won') await broke(r);
  if (r.kind === 'full') await again(r);
}
async function broke(r) {
  ui.box.classList.add('hidden'); ui.why.classList.add('hidden'); face(3); root.classList.add('close'); setTimeout(() => root.classList.add('shock'), 380);
  await clash(npc); await wait(900); root.classList.remove('close', 'shock'); wary();
  await tell(r.then); since = performance.now();
  if (r.kind === 'won') { await end(); return; }
  at = 0; await wait(300); await hear();
}
async function again(r) {
  ui.box.classList.add('hidden'); ui.why.classList.add('hidden'); await tell(r.then); await closeEyes(600);
  const n = await insist(() => call('again')); at = 0; face(0); draw(); ui.box.classList.add('hidden'); tune(); since = performance.now(); await openEyes(); await tell(n.lines);
}
/** 새 증언은 처음 한 번 끝까지 듣는다. 다시 할 때는 바로 넘겨 본다 */
async function hear() {
  const d = duel(); ui.round.textContent = d.title; root.classList.add('titled'); tune(); setTimeout(() => root.classList.remove('titled'), 1400); await wait(500);
  if (!heard.has(d.round)) { heard.add(d.round); await tell(d.lines.map((l) => ({ who: npc, face: l.face, text: l.text }))); }
}
const ROUNDS = ['where', 'roof', 'door']; const tune = () => bgm(TUNE[Math.max(0, ROUNDS.indexOf(duel().round))]);
const hint = () => act(async () => { if (!settings.get('rookie')) return; root.classList.add('waiting'); const r = await call('hint'); root.classList.remove('waiting'); since = performance.now(); await read(r.lines.map((l) => l.text).join('\n')); });
const giveUp = () => act(async () => { await call('back'); });
async function end() {
  on = false; await wait(600); stopBgm(1.5); await closeEyes(900); root.classList.add('hidden'); const s = duel().stats; sfx.rain(0); bgm('lullaby');
  dayEnd({ title: tr('duel.won'), note: tr('duel.won_note'), sum: [['quill', tr('duel.n_press', s.press)], ['pin', tr('duel.n_show', s.show)], ['bang', tr('duel.n_wrong', s.wrong)], ['tell', tr('duel.n_hint', s.hint)]], acts: [[tr('duel.retry'), () => location.reload()], [tr('go.home'), () => { location.href = location.pathname; }]] });
  await wait(200); document.getElementById('lids').className = '';
}

// ------------------------------------------------------------------ 입력
const DO = { prev: () => turn(-1), next: () => turn(1), ask, show, book: () => { if (free()) book.toggle(); }, hint, back: giveUp, menu: () => { if (free()) pause.open(() => toast(tr('duel.no_save'), 'warn')); } };
root.addEventListener('click', (e) => {
  const card = e.target.closest('[data-card]')?.dataset.card; if (card) { lastCards = duel().cards; act(() => answer({ card })); return; }
  const d = e.target.closest('[data-d]')?.dataset.d; if (d) DO[d]();
});
$('.why form').addEventListener('submit', (e) => { e.preventDefault(); const text = ui.input.value.trim(); if (text) act(() => answer({ text })); });
menu({
  on: () => free() && !document.querySelector('.modal:not(.hidden)'), items: () => [ui.input, ...root.querySelectorAll('.btn:not(.flip)')], input: ui.input,
  first: () => (duel().stage === 'say' ? $('[data-d=ask]') : duel().cards ? ui.cards.firstChild : ui.input),
  side: (d) => { if (duel().stage !== 'say') return false; turn(d); return true; }, esc: () => { if (duel().stage === 'why') giveUp(); else DO.menu(); return true; },
});
export function key(e) {
  if (e.target.tagName === 'INPUT' || e.metaKey || e.ctrlKey) return;
  if (e.code === 'Space' || e.key === 'Enter') { e.preventDefault(); nextLine(); return; }
  if (e.repeat) return; const d = { KeyQ: 'ask', KeyE: 'show', KeyN: 'book', KeyH: 'hint' }[e.code]; if (d) DO[d]();
}

/** 대결을 시작한다. 부르는 동안 화면은 까맣다 */
export async function play(id) {
  npc = id; const black = document.getElementById('black'); black.classList.remove('hidden');
  playAs('yeoreum', [tr('witness.eg.0')]); ui.bust.style.setProperty('--bust', `url(${new URL(`assets/bust_${npc}.png`, document.baseURI)})`); ui.bust.style.setProperty('--bw', BUST[npc][0]); ui.bust.style.setProperty('--bh', BUST[npc][1]);
  const start = el('div', 'duel-start'); start.append(el('b', 'ticket', tr('duel.start_title')), el('p', '', tr('duel.start_note'))); const b = el('button', 'btn', tr('duel.start')); b.type = 'button'; start.append(b); document.getElementById('stage').append(start);
  const m = { on: () => start.isConnected, items: () => [b] }; menu(m); await new Promise((r) => { b.onclick = r; }); start.remove();
  const r = await insist(() => call('new', { npc })); await closeEyes(200); black.classList.add('hidden'); root.classList.remove('hidden'); face(0); draw(); ui.box.classList.add('hidden'); sfx.rain(0.4); tune(); await openEyes();
  await tell(r.lines);
  if (duel().missing.length) { await read([tr('duel.lack'), ...duel().missing].join('\n')); }
  await hear(); since = performance.now(); on = true; busy = false; draw(); ui.tip.classList.remove('hidden');
}
