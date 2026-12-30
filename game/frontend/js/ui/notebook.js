// 수사 수첩의 추리 보드. 수첩을 열면 먼저 수사 기록(records.js)이 나오고, Z 로 여기로 온다. 들이밀 것을 고를 때는 바로 여기다. 증거와 증언이 압정으로 꽂히고, 카드끼리 실로 잇는다.
//  · 가는 실: 이미 드러난 사실로 저절로 이어진다 (board_plan.js linksOf)
//  · 굵은 실: 플레이어의 추리. 맞고 틀림을 말하지 않는다. 같은 두 장을 한 번 더 이으면 툭 떨어진다. 왜 이었는지 한 줄 적어 둘 수 있고,
//    증언과 증거를 이어 두면 들이밀 때 그 증거가 먼저 골라져 있다
//  · 들이밀어서 정말 모순이었던 증언과 증거의 실은 팽팽하게 남는다 (proven)
// 들이밀기 때는 '증언 → 증거' 순서로 고른다. 규칙은 board_plan.js, 그림은 board_art.js.
import { tr } from '../i18n.js';
import { store } from '../api.js';
import { sfx } from '../audio.js';
import { Quake } from '../lens.js';
import { settings } from '../settings.js';
import { WORLD, cardsOf, linksOf, wish, fit, toward, nameOf } from './board_plan.js';
import { PLACES } from '../places.js';
import { toast } from './fx.js';
import { cork, frame, paper, photo, pin, thread } from './board_art.js';
import { evidence } from './evidence.js';
import { records } from './records.js';

const el = document.getElementById('notebook'); const $ = (s) => el.querySelector(s);
const view = $('.view'); const board = $('.board'); const reader = $('.reader'); const hint = $('.hint'); const foot = $('.foot'); const read = $('.read');
const LIST = { person: $('.people'), say: $('.testimonies'), clue: $('.clues') };
const under = $('.under').getContext('2d'); const over = $('.over').getContext('2d');
const PAD = [8, 22, 8, 18];               // 나무 틀 두께 [왼쪽, 위, 오른쪽, 아래] (css/board.css 의 .view 와 같다)
const NOTCH = 3;                          // 압정이 꽂히는 자리 (카드 위 끝에서)
const DROP = 170;                         // 새 카드가 내려와 꽂히기까지 (ms)

/** 남의 말에 따옴표를 두른다. 말 안에 이미 따옴표가 있으면 그대로 */
const quote = (text) => (text.includes('"') ? text : `"${text}"`);
let picking = null;                       // 들이밀 것 고르는 중 { resolve, step, npc, lie_id, mode, from }
let afterClose = () => {};
let cards = []; let links = [];           // 지금 카드와 저절로 이어진 실
const live = new Map();                   // key → { card, li, at: [x, y] }
const ZOOM = [1, 0.75, 0.5];              // 가까이 · 조금 멀리 · 전체
let sel = null; let zoom = 1; let tie = null;   // 고른 카드, 보는 크기, 잇는 중인 실 { from, to: [x, y] }
let duo = null; let peek = null;          // 나란히 볼 첫 카드, 들이밀 때 마우스가 스친 (고를 수 없는) 카드
let open = false; let ready = false; const waiting = new Set();   // waiting: 아직 안 꽂힌 새 카드
let moves = []; let quake = null; let raf = 0; let last = 0;       // 팽팽해지거나 떨어지는 실

// ------------------------------------------------------------------ 저장: 카드 자리와 실은 이 판(sid)에 남는다
const KEY = 'whiteout.board'; const blank = (sid) => ({ sid, at: {}, mine: [], proven: [], seen: [], spot: {}, read: null, words: {} });   // read: 읽어 본 카드, words: 실에 적어 둔 말
let note = blank(null);
function recall() {
  const sid = store.state?.sid ?? store.sid; if (note.sid === sid) return;
  let old = null; try { old = JSON.parse(localStorage.getItem(KEY)); } catch { /* 저장소를 못 쓰면 이번 판에만 남는다 */ }
  note = old?.sid === sid ? { ...blank(sid), ...old } : { ...blank(sid), read: [] }; note.read ??= [...note.seen];   // 예전 기록에서는 꽂혀 있던 것을 다 읽은 셈 친다
  live.forEach((c) => c.li.remove()); live.clear(); sel = null; if (WORLD[1] !== 640) { WORLD[1] = 640; pave(); }
}
/** 판을 깐다. 자리가 모자라면 아래로 늘려서 다시 */
function pave() { board.style.setProperty('--H', WORLD[1]); cork($('.cork')); for (const g of [under, over]) [g.canvas.width, g.canvas.height] = WORLD; }
function grow() { WORLD[1] += 160; pave(); }
function save() { try { localStorage.setItem(KEY, JSON.stringify(note)); } catch { /* 위와 같다 */ } }

// ------------------------------------------------------------------ 카드
const unit = () => el.clientWidth / 640;                                              // 도트 한 칸이 화면에서 몇 픽셀인가
const pinOf = (key) => { const c = live.get(key); return c && [c.at[0] + (c.card.size[0] >> 1), c.at[1] + NOTCH]; };
const has = (list, a, b) => list.findIndex(([p, q]) => (p === a && q === b) || (p === b && q === a));
const PHOTO = { face: ([w, h]) => [5, 9, w - 10, h - 35], photo: ([w, h]) => [5, 9, w - 10, h - 38] };   // 종이 위 사진 자리
const tag = (name, text, cls) => { const e = document.createElement(name); e.textContent = text; if (cls) e.className = cls; return e; };

function dress(c) {
  const { card, li } = c; li.className = `card ${card.kind}${card.broken ? ' broken' : ''}${card.big ? ' big' : ''}`; li.innerHTML = '';
  const cv = paper(card.kind, ...card.size, card.key, { torn: card.broken }); if (PHOTO[card.kind]) photo(cv, card, PHOTO[card.kind](card.size)).catch(() => {});
  li.append(cv, tag('b', card.name), tag('p', card.type === 'say' ? quote(card.text) : card.sub || card.text), tag('i', '', 'pin'));
  li.setAttribute('role', 'button'); li.setAttribute('aria-label', `${card.name} ${card.text || card.sub}`); li.style.setProperty('--w', card.size[0]); li.style.setProperty('--h', card.size[1]); c.look = lookOf(card);
}
const lookOf = (card) => `${card.name}|${card.text}|${card.broken}|${card.kind}`;
function put(c, at) { c.at = at; c.li.style.setProperty('--x', at[0]); c.li.style.setProperty('--y', at[1]); }
const middle = (c) => [c.at[0] + c.card.size[0] / 2, c.at[1] + c.card.size[1] / 2];
const boxes = (but) => [...live].filter(([k, c]) => k !== but && c.at).map(([, c]) => [...c.at, ...c.card.size]);
const free = ([x, y], [w, h], but) => x >= 0 && y >= 0 && x + w <= WORLD[0] && y + h <= WORLD[1] && boxes(but).every(([a, b, c, d]) => x + w <= a || a + c <= x || y + h <= b || b + d <= y);

/** 상태에 맞춰 카드를 맞춘다. 새 카드는 관련된 사람 곁 빈자리에 */
function render() {
  if (!store.state) return; recall();
  cards = cardsOf(store.state, (id) => note.spot[id]); links = linksOf(store.state, cards); const keys = new Set(cards.map((c) => c.key));
  for (const [k, c] of live) if (!keys.has(k)) { c.li.remove(); live.delete(k); }
  const fresh = []; const order = { person: 0, say: 0, clue: 0 };
  for (const card of cards) {
    let c = live.get(card.key);
    if (!c) {
      c = { card, li: document.createElement('li'), at: null }; c.li.dataset.key = card.key; const where = Object.fromEntries([...live].map(([k, v]) => [k, middle(v)]));
      const saved = note.at[card.key]; while (saved && saved[1] + card.size[1] > WORLD[1]) grow();
      let at = saved && free(saved, card.size) ? saved : null; while (!at) { at = fit(boxes(), wish(card, links, where), card.size); if (!at) grow(); } put(c, at); note.at[card.key] = c.at; live.set(card.key, c);
      if (!note.seen.includes(card.key)) { note.seen.push(card.key); if (!card.at) fresh.push(card.key); }   // 처음부터 꽂혀 있는 얼굴 다섯은 연출 없이
    }
    c.card = card; if (c.look !== lookOf(card)) dress(c);
    const list = LIST[card.type]; const i = order[card.type]++; if (list.children[i] !== c.li) list.insertBefore(c.li, list.children[i] ?? null);
  }
  if (!live.has(sel)) sel = null;
  mark(); save(); $('.count').textContent = tr('board.count', store.state.clues.length, store.state.testimonies.length);
  if (fresh.length) nail(fresh); draw();
}

/** 고를 수 있는 카드인가 */
function can(card) {
  if (tie) return card.key !== tie.from; if (duo) return card.key !== duo;
  if (!picking) return true;
  return picking.step === 'testimony' ? card.type === 'say' && card.npc === picking.npc && !card.broken : card.type === 'clue';
}
/** 고른 카드·고를 수 있는 카드·사람을 골랐을 때 이어진 카드를 표시한다 */
/** 이 카드를 두고 내가 이미 알아낸 것: 맞대서 깨뜨린 말과, 실에 내가 적어 둔 말. 새로 풀어 주지 않는다 */
function learned(key) {
  const mate = (l) => cards.find((c) => c.key === (l[0] === key ? l[1] : l[0])); const mine = (l) => l.includes(key) && mate(l);
  return [...note.proven.filter(mine).map((l) => { const o = mate(l); return o.type === 'say' ? tr('board.broke', o.name, quote(o.text)) : tr('board.broken_by', o.name); }),
    ...note.mine.filter((l) => mine(l) && note.words[wordKey(l)]).map((l) => { const o = mate(l); return tr('board.wrote', o.type === 'say' ? tr('board.said_by', o.name) : o.name, note.words[wordKey(l)]); })];
}
function memoOf(c) { const key = `note.${c.id}`; const own = c.type !== 'person' && store.state.case !== 'village' ? tr(key) : key; return own !== key ? own.split('\n') : (c.text || c.sub).split(/\n|(?<=[가-힣a-z\d)]\.)\s+(?=[^)])/); }
/** 아래 종이에 적힌 메모. 한 줄에 사실 하나. 따로 적어 둔 메모(lang 의 note.*)가 없으면 증거의 글을 문장마다 나눈다. 말은 그대로 옮긴다 */
function jotted(c, more) {
  const ul = document.createElement('ul'); const lines = c.type === 'say' ? [quote(c.text)] : memoOf(c);
  ul.append(...lines.map((t) => tag('li', t)), ...more.map((t) => tag('li', t, 'learned'))); ul.classList.toggle('two', lines.length + more.length > 3); return ul;
}
function mark() {
  const who = !picking && !tie && sel?.startsWith('p:') ? sel : null; const kin = who && new Set([who, ...links.concat(note.mine, note.proven).filter((l) => l.includes(who)).flat()]);
  board.classList.toggle('gather', !!who && kin.size > 1);
  for (const [k, c] of live) for (const [name, on] of [['sel', k === sel], ['pick', !!picking && can(c.card)], ['kin', !!kin?.has(k)], ['wait', waiting.has(k)], ['fresh', !picking && c.card.type !== 'person' && !note.read.includes(k)], ['base', k === duo]]) c.li.classList.toggle(name, on);
  const top = (picking && peek) || sel; const c = live.get(top)?.card; const shown = c && !tie && !reading() && (picking ? peek || can(c) : c.text || duo); read.classList.toggle('hidden', !shown);   // 카드에는 이름만 있거나 글씨가 작으니, 고른 카드의 글을 늘 아래에 크게
  if (shown) read.replaceChildren(tag('b', c.type === 'say' ? tr('board.said_by', c.name) : c.name), jotted(c, learned(top)));
  view.style.setProperty('--low', shown ? `${read.offsetHeight + 8 * unit()}px` : '0px');
  foot.replaceChildren(tag('span', c && !picking ? (c.type === 'say' ? tr('board.said_by', c.name) : c.name) : ''), ...keysNow().flatMap(([k, t]) => [tag('kbd', k), tag('em', t)]));
}
const keysNow = () => (duo ? [[tr('keys.arrows'), tr('keys.pick')], ['Space', tr('board.beside')], ['Esc', tr('keys.quit')]] : tie ? [[tr('keys.arrows'), tr('board.to_tie')], ['Space', tr('board.pin')], ['Esc', tr('board.drop')]] : picking ? [[tr('keys.arrows'), tr('keys.pick')], ['Space', tr('board.hold')], ['Esc', tr('keys.quit')]]
  : [[tr('keys.arrows'), tr('keys.pick')], ['Space', tr('keys.read')], ['T', tr('board.tie')], ['C', tr('board.beside')], ...(threadOf(sel) ? [['M', tr('board.note')]] : []), ['Z', FAR()]]);
const FAR = () => (zoom === ZOOM.at(-1) ? tr('board.near') : tr('board.far')); const further = () => ZOOM[(ZOOM.indexOf(zoom) + 1) % ZOOM.length];

// ------------------------------------------------------------------ 보는 자리
const size = () => [view.clientWidth, view.clientHeight];
/** 판 위의 점을 화면 가운데로 */
function lookAt([x, y], smooth = true) { const u = unit() * zoom; const [w, h] = size(); view.scrollTo({ left: x * u - w / 2, top: y * u - h / 2, behavior: smooth ? 'smooth' : 'instant' }); }
/** 카드가 화면 밖이거나 가장자리에 걸렸으면 따라간다 */
function follow(key) {
  const c = live.get(key); if (!c) return; const u = unit() * zoom; const [w, h] = size(); const m = 14 * u; const low = read.classList.contains('hidden') ? 0 : read.offsetHeight + 8 * unit(); const [x, y] = c.at.map((v) => v * u); const [cw, ch] = c.card.size.map((v) => v * u);
  const go = (a, b, now, len) => (a - m < now ? a - m : b + m > now + len ? b + m - len : now);
  view.scrollTo({ left: go(x, x + cw, view.scrollLeft, w), top: go(y, y + ch, view.scrollTop, h - low), behavior: 'smooth' });
}
/** at: 가운데에 놓을 점. on: [화면 x, y] 이면 그 자리에 있던 점이 그대로 그 밑에 남는다 (휠) */
function magnify(z, at, on) {
  const [w, h] = size(); const was = unit() * zoom; const [ox, oy] = on ?? [w / 2, h / 2]; const under = [(view.scrollLeft + ox) / was, (view.scrollTop + oy) / was]; const c = at ?? (!on && live.has(sel) ? middle(live.get(sel)) : under);
  zoom = z; board.style.setProperty('--zoom', z); el.classList.toggle('wide', z === 0.5); el.classList.toggle('mid', z === 0.75); $('.far').firstChild.textContent = FAR(); const u = unit() * z;
  if (on) view.scrollTo({ left: c[0] * u - ox, top: c[1] * u - oy, behavior: 'instant' }); else lookAt(c, false); mark();
}
/** 카드가 다 들어오는 가장 가까운 보기. 들이밀 때는 고를 수 있는 카드만 다 보이면 된다 */
function survey() {
  const some = [...live.values()].filter((c) => !picking || can(c.card)); const all = some.length ? some : [...live.values()]; const lo = [0, 1].map((i) => Math.min(...all.map((c) => c.at[i]))); const hi = [0, 1].map((i) => Math.max(...all.map((c) => c.at[i] + c.card.size[i])));
  const [w, h] = size().map((v) => v / unit()); const low = picking ? 100 : 8; magnify(ZOOM.find((z) => (hi[0] - lo[0]) * z <= w - 8 && (hi[1] - lo[1]) * z <= h - low) ?? ZOOM.at(-1), [0, 1].map((i) => (lo[i] + hi[i]) / 2));
}
function choose(key, chase = true) { if (peek) { peek = null; if (key === sel) mark(); } if (key === sel) return; sel = key; if (tie && key) tie.to = pinOf(key); mark(); if (chase && key) follow(key); draw(); }

// ------------------------------------------------------------------ 실
const len = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const rest = (a, b) => 2 + len(a, b) * 0.03;                                          // 내가 이은 실이 처지는 만큼
function draw() {
  if (!open) return; under.clearRect(0, 0, ...WORLD); over.clearRect(0, 0, ...WORLD); const up = (k) => live.has(k) && !waiting.has(k); const lit = [];
  for (const [a, b] of links) { if (!up(a) || !up(b)) continue; const p = pinOf(a); const q = pinOf(b); if (!picking && !tie && (a === sel || b === sel)) lit.push([p, q]); else thread(under, p, q, 5 + len(p, q) * 0.05, 'dim'); }
  for (const [p, q] of lit) thread(under, p, q, 5 + len(p, q) * 0.05, 'lit');  // 켜져도 카드 뒤로 지나간다 — 사진 속 얼굴과 글씨를 가리지 않게
  const busy = new Set(moves.filter((m) => m.kind === 'pull').map((m) => m.pair.join()));
  for (const [list, tight] of [[note.mine, false], [note.proven, true]]) for (const l of list) { if (busy.has(l.join()) || !up(l[0]) || !up(l[1])) continue; const p = pinOf(l[0]); const q = pinOf(l[1]); thread(over, p, q, tight ? 0 : rest(p, q), 'mine'); }
  for (const m of moves) thread(over, m.a, m.b, m.sag, 'mine');
  if (tie && up(tie.from) && tie.to) { const p = pinOf(tie.from); thread(over, p, tie.to, 10 + len(p, tie.to) * 0.08, 'mine'); }
  for (const [k] of live) if (up(k)) pin(over, ...pinOf(k));
  tags(busy);
}
function run() { if (!raf && open) { last = performance.now(); raf = requestAnimationFrame(loop); } }
function loop(now) {
  raf = 0; const dt = Math.min((now - last) / 1000, 0.05); last = now; if (!open) { moves = []; quake = null; return; }
  for (const m of moves) {
    m.t += dt;
    if (m.kind === 'pull') { m.sag = m.rest + m.slack * Math.exp(-11 * m.t) * Math.cos(34 * m.t); m.done = m.t > 0.42; }
    else { const y = 520 * m.t * m.t; const k = Math.max(0.35, 1 - m.t); const mid = (m.a0[0] + m.b0[0]) / 2; m.a = [mid + (m.a0[0] - mid) * k, m.a0[1] + y]; m.b = [mid + (m.b0[0] - mid) * k, m.b0[1] + y * 1.25]; m.sag = 10 + 40 * m.t; m.done = m.t > 0.9; }
  }
  moves = moves.filter((m) => !m.done);
  if (quake) { const at = quake.step(dt); board.style.translate = at ? `${at[0] * unit()}px ${at[1] * unit()}px` : ''; if (!at) quake = null; }
  draw(); if (moves.length || quake) raf = requestAnimationFrame(loop);
}
function jolt(px, ms) { const s = px * settings.get('shake'); if (s >= 0.5) { quake = new Quake(s, ms); run(); } }
/** 실이 팽팽해진다 */
function pull(pair, tight) { const [a, b] = pair.map(pinOf); const slack = 12 + len(a, b) * 0.12; moves.push({ kind: 'pull', pair, a, b, rest: tight ? 0 : rest(a, b), slack, sag: slack, t: 0 }); sfx.taut(); run(); }
/** 실이 툭 떨어진다 */
function fall(a, b) { moves.push({ kind: 'fall', a0: a, b0: b, a, b, sag: 10, t: 0 }); sfx.slack(); run(); }

// 내가 이은 실에 적어 둔 말: 실 한가운데 매달린 꼬리표
const LABEL = document.createElement('ul'); LABEL.className = 'words'; board.append(LABEL);
const wordKey = (l) => [...l].sort().join('~'); const threadOf = (key) => key && note.mine.find((l) => l.includes(key));
function tags(busy) {
  const list = note.mine.filter((l) => note.words[wordKey(l)] && !busy.has(l.join()) && live.has(l[0]) && live.has(l[1]));
  while (LABEL.children.length > list.length) LABEL.lastChild.remove(); while (LABEL.children.length < list.length) LABEL.append(tag('li', ''));
  list.forEach((l, i) => { const e = LABEL.children[i]; const [p, q] = l.map(pinOf); e.textContent = note.words[wordKey(l)]; e.pair = l; e.style.setProperty('--x', (p[0] + q[0]) / 2); e.style.setProperty('--y', (p[1] + q[1]) / 2 + rest(p, q)); });
}
const memo = document.createElement('form'); memo.className = 'jot hidden'; memo.innerHTML = `<label>${tr('board.why')}</label><input class="field" maxlength="24" autocomplete="off" placeholder="${tr('board.why_ph')}" aria-label="${tr('board.why_label')}"><button class="btn">${tr('board.write')}<kbd>Enter</kbd></button>`; el.append(memo);
let jotting = null; const jot = memo.querySelector('input');
function write(l) { if (!l) return; jotting = l; jot.value = note.words[wordKey(l)] ?? ''; memo.classList.remove('hidden'); foot.classList.add('hidden'); jot.focus({ preventScroll: true }); }
function wrote(keep) { if (!jotting) return; const k = wordKey(jotting); const v = jot.value.trim(); if (keep) { if (v) note.words[k] = v; else delete note.words[k]; save(); if (v) sfx.pin(); } jotting = null; jot.blur(); memo.classList.add('hidden'); foot.classList.remove('hidden'); mark(); draw(); }
memo.addEventListener('submit', (e) => { e.preventDefault(); wrote(true); });

function startTie(from, to) { if (reading()) shut(); tie = { from, to: to ?? null }; sel = from; sfx.lift(); setHint(); mark(); draw(); }
function endTie(key) {
  const { from, to } = tie; tie = null; setHint();
  if (!key || key === from) { if (to) fall(pinOf(from), to); sel = from; } else {
    const i = has(note.mine, from, key); if (i >= 0) { delete note.words[wordKey(note.mine[i])]; note.mine.splice(i, 1); fall(pinOf(from), pinOf(key)); } else { note.mine.push([from, key]); pull([from, key], false); setTimeout(() => { if (open && !tie) write([from, key]); }, 320); } sel = key; save();
  }
  mark(); draw();
}

// ------------------------------------------------------------------ 새 카드가 꽂힌다
function nail(keys) {
  const all = !!picking; const gap = all ? 0 : Math.min(220, 1100 / keys.length); keys.forEach((k) => waiting.add(k));
  if (!all) sel = keys.at(-1); mark();
  keys.forEach((k, i) => setTimeout(() => {
    const c = live.get(k); if (!c || !open) { waiting.delete(k); mark(); return; } c.li.classList.remove('wait'); c.li.classList.add('drop');
    setTimeout(() => { waiting.delete(k); c.li.classList.remove('drop'); mark(); if (open) { sfx.pin(); jolt(3, 150); draw(); } }, DROP);
  }, all ? 0 : 260 + i * gap));
}

// ------------------------------------------------------------------ 크게 읽기
const reading = () => !reader.classList.contains('hidden');
/** 종이 한 장을 크게. wide: 종이 폭 */
function sheet(key, wide) {
  const { card } = live.get(key); const page = tag('div', '', 'page'); const box = tag('div', '', 'in'); page.append(box); page.style.setProperty('--pw', wide);
  const line = (t, cls) => box.append(tag('p', t, cls)); box.append(tag('h4', card.type === 'say' ? tr('board.said_by', card.name) : card.name));
  if (card.type === 'person') {
    line(card.sub, 'sub'); const said = cards.filter((v) => v.npc === card.id); const seen = links.filter(([a, b]) => b === key && a[0] === 'c').map(([a]) => live.get(a).card.name);
    for (const t of said) line(quote(t.text), t.broken ? 'lie' : 'quote'); if (seen.length) line(tr('board.named', seen.join(', ')), 'sub'); if (!said.length && !seen.length) line(tr('board.nothing'), 'sub');
  } else if (card.type === 'say') { line(quote(card.text), card.broken ? 'lie' : 'quote'); if (card.broken) line(tr('board.broken'), 'sub'); } else line(card.text);
  const pic = !!PHOTO[card.kind]; page.classList.toggle('with-pic', pic); $('.pages').append(page);
  const h = Math.max(pic ? 112 : 70, Math.ceil(box.offsetHeight / unit())); const cv = paper(card.kind === 'face' ? 'photo' : card.kind, wide, h, card.key); page.style.setProperty('--h', h); page.prepend(cv); if (pic) photo(cv, card, [14, 16, 92, 78]).catch(() => {});
  if (!note.read.includes(key)) { note.read.push(key); save(); }
}
/** 카드를 들어 크게 읽는다. other 가 있으면 두 장을 나란히 */
function lift(key, other = null) {
  if (!live.has(key)) return; sel = key; $('.pages').replaceChildren(); sfx.lift(); reader.classList.remove('hidden'); reader.classList.toggle('two', !!other);
  if (other) { sheet(other, 292); sheet(key, 292); } else sheet(key, 340); follow(key); mark(); draw();
}
function shut() { reader.classList.add('hidden'); sfx.lift(); mark(); }
/** 나란히 볼 두 번째 카드를 고른다 */
function beside(key) { if (!key || picking) return; if (reading()) shut(); duo = key; sfx.click(); setHint(); mark(); }
function endBeside(key) { const a = duo; duo = null; setHint(); if (key && key !== a) lift(key, a); else { sel = a; mark(); } }

// ------------------------------------------------------------------ 들이밀기
function setHint() {
  hint.classList.toggle('hidden', !picking && !tie && !duo); $('.count').classList.toggle('hidden', !!(picking || tie || duo)); if (duo) { hint.textContent = tr('board.beside_what'); return; }
  if (tie) { hint.textContent = tr('board.tie_what'); return; }
  if (!picking) return; const who = nameOf(store.state, picking.npc);
  hint.textContent = picking.step === 'testimony' ? tr('board.which_say', who) : picking.mode === 'share' ? tr('board.which_tell', who) : picking.mode === 'clue' ? tr('pick.which') : tr('board.which_clue');
}
function take(key) {
  const { card } = live.get(key);
  if (picking.step === 'testimony') { sfx.click(); picking.lie_id = card.id; picking.step = 'clue'; picking.from = key; peek = null; const mine = note.mine.filter((l) => l.includes(key)).flat().find((k) => k[0] === 'c' && live.has(k)); sel = mine ?? null; setHint(); survey(); mark(); draw(); return; }   // 내가 실로 이어 둔 증거가 있으면 그것부터
  if (picking.done) return; picking.done = true; const res = picking.mode === 'share' ? { clue: card.id } : { clue: card.id, lie_id: picking.lie_id };
  sel = key; const from = picking.from ?? `p:${picking.npc}`; if (live.has(from)) pull([from, key], true); setTimeout(() => finish(res), 240);   // 실이 팽팽해지는 걸 보고 닫힌다. 아직 아무 말도 안 들은 조연은 판에 없어서 실도 없다
}
/** 한 번 펼쳐 봤으면 새것이 아니다. NEW 는 저번에 덮은 뒤로 들어온 것에만 붙는다 */
function settle() { const more = [...live.keys()].filter((k) => !note.read.includes(k)); if (more.length) { note.read.push(...more); save(); } }
function finish(result) { const p = picking; if (!p) return; picking = null; hide(); if (!result) sfx.close(); p.resolve(result); }
function hide() { open = false; tie = null; duo = null; peek = null; if (jotting) wrote(false); moves = []; quake = null; hand = null; board.style.translate = ''; reader.classList.add('hidden'); el.classList.remove('picking'); el.classList.add('hidden'); setHint(); }

// ------------------------------------------------------------------ 자판. 열려 있는 동안은 보드가 먼저 받는다
const ARROW = { ArrowUp: [0, -1], KeyW: [0, -1], ArrowDown: [0, 1], KeyS: [0, 1], ArrowLeft: [-1, 0], KeyA: [-1, 0], ArrowRight: [1, 0], KeyD: [1, 0] };
function step(dir) {
  const list = [...live].filter(([k, c]) => !waiting.has(k) && can(c.card)).map(([key, c]) => ({ key, x: middle(c)[0], y: middle(c)[1] })); if (!list.length) return;
  const [w, h] = size(); const u = unit() * zoom; const eye = { x: (view.scrollLeft + w / 2) / u, y: (view.scrollTop + h / 2) / u }; const now = live.has(sel) ? middle(live.get(sel)) : null;
  const next = now ? toward(list, { key: sel, x: now[0], y: now[1] }, dir) : list.reduce((a, b) => (len([b.x, b.y], [eye.x, eye.y]) < len([a.x, a.y], [eye.x, eye.y]) ? b : a));
  if (next) { sfx.tick(); if (reading()) lift(next.key); else choose(next.key); }
}
function nudge([dx, dy]) {
  const c = live.get(sel); if (!c || picking) return; let [x, y] = c.at; const [w, h] = c.card.size;
  do { x += dx * 8; y += dy * 8; if (x < 0 || y < 0 || x + w > WORLD[0] || y + h > WORLD[1]) return; } while (!free([x, y], c.card.size, sel));
  put(c, [x, y]); note.at[sel] = c.at; save(); sfx.tick(); follow(sel); draw();
}
function onKey(e) {
  if (open && jotting) { if (e.key === 'Escape') { e.preventDefault(); wrote(false); } e.stopPropagation(); return; }
  if (!open || e.metaKey || e.ctrlKey || e.altKey) return; const dir = ARROW[e.code]; const go = e.code === 'Space' || e.key === 'Enter'; let used = true;
  if (dir && reading() && dir[1]) $('.pages').lastChild.querySelector('.in').scrollBy({ top: dir[1] * 40 * unit(), behavior: 'smooth' });
  else if (dir && e.shiftKey && !tie && !reading()) nudge(dir);
  else if (dir) step(dir);
  else if (go && e.repeat) used = true;                                               // 꾹 누르고 있다고 열고 닫기를 되풀이하지 않는다
  else if (go && reading()) shut();
  else if (go && tie) endTie(sel); else if (go && duo) { if (sel !== duo) endBeside(sel); }
  else if (go && picking) { if (live.has(sel) && can(live.get(sel).card)) take(sel); }
  else if (go) { if (sel) lift(sel); }
  else if (e.key === 'Escape') { if (reading()) shut(); else if (tie) endTie(null); else if (duo) endBeside(null); else back(); }
  else if (e.code === 'KeyT') { if (tie) endTie(null); else if (sel && !picking) startTie(sel); }
  else if (e.code === 'KeyZ') { if (!reading()) magnify(further()); }
  else if (e.code === 'KeyC') { if (duo) endBeside(null); else if (!tie) beside(sel); }
  else if (e.code === 'KeyM') { if (!reading() && !picking && !tie && !duo) write(threadOf(sel)); }
  else used = e.code === 'KeyL' || e.code === 'KeyP';                                 // 수첩을 연 채로 다른 창을 겹쳐 열지 않는다
  if (used) { e.preventDefault(); e.stopPropagation(); }
}
addEventListener('keydown', onKey, true);

// ------------------------------------------------------------------ 마우스: 카드는 끌어서 옮기고, 압정은 끌어서 잇고, 판은 끌어서 둘러본다
let hand = null; let stirred = false;     // stirred: 연 뒤로 마우스를 움직였나 (가만히 놓인 마우스 밑의 카드가 저절로 골라지지 않게)
const spot = (e) => { const r = board.getBoundingClientRect(); return [((e.clientX - r.left) / r.width) * WORLD[0], ((e.clientY - r.top) / r.height) * WORLD[1]]; };
const cardAt = (e) => document.elementFromPoint(e.clientX, e.clientY)?.closest?.('#notebook .card')?.dataset.key ?? null;
view.addEventListener('pointerdown', (e) => {
  if (e.button || reading() || jotting) return; const label = e.target.closest('.words li'); if (label) { if (!picking && !tie && !duo) write(label.pair); return; } const key = e.target.closest('.card')?.dataset.key ?? null; const [x, y] = spot(e); const at = key && live.get(key).at;
  hand = { key, x: e.clientX, y: e.clientY, grip: key && [x - at[0], y - at[1]], scroll: [view.scrollLeft, view.scrollTop], pin: !!e.target.closest('.pin') && !picking && !tie, moved: false };
});
addEventListener('pointermove', (e) => {
  if (!open) return; if (!stirred) { stirred = true; const k = cardAt(e); if (k && !hand && !tie && !reading() && !waiting.has(k) && can(live.get(k).card)) choose(k, false); }
  if (tie && !hand) { tie.to = spot(e); const k = cardAt(e); sel = k ?? tie.from; mark(); draw(); return; }
  if (!hand) return; if (!hand.moved && Math.hypot(e.clientX - hand.x, e.clientY - hand.y) <= 5) return;
  if (!hand.moved) { hand.moved = true; if (hand.pin) startTie(hand.key, spot(e)); else if (hand.key && !picking && !tie && !duo) { sfx.lift(); live.get(hand.key).li.classList.add('held'); choose(hand.key, false); } }
  if (tie) { tie.to = spot(e); const k = cardAt(e) ?? tie.from; if (k !== sel) { sel = k; mark(); } draw(); return; }
  if (hand.key && !picking && !duo) { const c = live.get(hand.key); const p = spot(e); put(c, p.map((v, i) => Math.round(Math.max(0, Math.min(WORLD[i] - c.card.size[i], v - hand.grip[i]))))); draw(); return; }
  view.scrollTo({ left: hand.scroll[0] - (e.clientX - hand.x), top: hand.scroll[1] - (e.clientY - hand.y), behavior: 'instant' });
});
addEventListener('pointerup', (e) => {
  const h = hand; hand = null; if (!open || !h) return;
  if (!h.moved) { if (h.pin) startTie(h.key, spot(e)); else if (tie) endTie(h.key); else if (duo) { if (h.key) endBeside(h.key); } else if (h.key) press(h.key); return; }
  if (tie) { endTie(cardAt(e)); return; }
  if (h.key && !picking && !duo) { const c = live.get(h.key); c.li.classList.remove('held'); if (!free(c.at, c.card.size, h.key)) put(c, fit(boxes(h.key), middle(c), c.card.size, 2) ?? note.at[h.key]); note.at[h.key] = c.at; save(); sfx.pin(); jolt(2, 110); draw(); }
});
addEventListener('pointercancel', () => { if (hand?.key) live.get(hand.key)?.li.classList.remove('held'); hand = null; });
function press(key) { const { card } = live.get(key); if (!picking) lift(key); else if (can(card)) take(key); }
view.addEventListener('mouseover', (e) => { const k = e.target.closest('.card')?.dataset.key; if (!stirred || hand || tie || (k && waiting.has(k))) return; const ok = k && can(live.get(k).card); const over = picking && k && !ok ? k : null; if (over !== peek) { peek = over; mark(); } if (ok) choose(k, false); });
// 휠로 멀리, 가까이. 마우스가 있는 자리는 그대로 둔다
let spun = 0; let spunAt = 0;
view.addEventListener('wheel', (e) => {
  e.preventDefault(); if (reading() || jotting) return; const now = performance.now(); if (now - spunAt > 250) spun = 0; spunAt = now; spun += e.deltaMode ? e.deltaY * 40 : e.deltaY; if (Math.abs(spun) < 60) return;
  const to = ZOOM[ZOOM.indexOf(zoom) + Math.sign(spun)]; spun = 0; if (!to) return; const b = view.getBoundingClientRect(); magnify(to, null, [e.clientX - b.left, e.clientY - b.top]); draw();
}, { passive: false });

$('.close').addEventListener('click', () => back());
$('.far').addEventListener('click', () => magnify(further()));
$('.duo').addEventListener('click', () => beside(sel));
$('.tie').addEventListener('click', () => startTie(sel));
$('.back').addEventListener('click', shut);
reader.addEventListener('click', (e) => { if (e.target === reader) shut(); });

/** 보드에서 물러난다: 수사 기록에서 왔으면 거기로, 들이미는 중이면 그만둔다 */
function back() { if (picking) finish(null); else { sfx.click(); settle(); hide(); list(); } }
function list() {
  recall(); const mate = (key) => note.proven.find((l) => l.includes(key))?.find((k) => k !== key);
  records.open({ close: () => notebook.close(), board: () => { sfx.open(); records.hide(); unfold(); }, memo: memoOf, proof: (key) => mate(key)?.slice(2),
    fresh: (key) => !note.read.includes(key), saw: (key) => { if (!note.read.includes(key)) { note.read.push(key); save(); } },
    learned: (key) => { cards = cardsOf(store.state, (id) => note.spot[id]); return learned(key); } });
}
function unfold() {
  open = true; el.classList.remove('hidden'); el.classList.toggle('picking', !!picking); $('.close').firstChild.textContent = tr(picking ? 'go.close' : 'book.back'); setHint(); recall();
  stirred = false; if (!ready) { ready = true; pave(); frame($('.rim'), PAD); }
  render(); survey(); if (picking) { sel = null; mark(); draw(); }
}

export const notebook = {
  isOpen: () => open || records.isOpen(),
  toggle() { if (this.isOpen()) this.close(); else this.open(); },
  open() { sfx.open(); document.activeElement?.blur?.(); if (picking) unfold(); else list(); },
  close() { if (picking) { finish(null); return; } sfx.close(); if (open) settle(); hide(); records.hide(); afterClose(); },
  onClose(fn) { afterClose = fn; },
  /** 들이밀 증거 고르기 → {clue, lie_id: 맞댈 증언} 또는 null. 그 증언이 거짓말인지는 서버만 안다. mode 'clue' 는 증거만 고른다 */
  pick(npc, mode = 'present') {
    return new Promise((resolve) => {
      const say = mode === 'present' && cardsOf(store.state, () => null).some((c) => c.type === 'say' && c.npc === npc && !c.broken);
      picking = { resolve, npc, mode, step: say ? 'testimony' : 'clue', lie_id: null, from: null }; this.open();
    });
  },
  /** 그 증거의 그림. 화면 앞으로 들어 올릴 때 쓴다 (closeup.js) */
  picture(id) { const c = store.state.clues.find((v) => v.id === id); return c ? evidence(c.id, c.name) : null; },
  /** 조사해서 나온 증거: 그 물건의 현장 사진으로 꽂힌다. 2일차부터 생긴 자리는 사진이 없어서 서류로 꽂힌다 */
  snap(clue, spotId) { if (!Object.values(PLACES).some((p) => p.spots.some((s) => s.id === spotId))) return; recall(); note.spot[clue] = spotId; save(); },
  /** 들이민 증거가 그 증언과 정말 어긋났다 → 둘 사이의 실이 팽팽하게 남는다 */
  proven({ clue, lie_id } = {}) { const t = store.state.testimonies.find((v) => v.id === lie_id); if (!t?.broken) return; recall(); const p = [`t:${t.id}`, `c:${clue}`]; if (has(note.proven, ...p) >= 0) return; note.proven.push(p); note.read = note.read.filter((k) => !p.includes(k)); save();      // 새로 안 것이 적혔다. 두 카드에 NEW 가 다시 붙는다
    setTimeout(() => { sfx.pin(); toast(tr('board.updated', store.state.clues.find((c) => c.id === clue)?.name ?? ''), 'clue'); }, 1400); },
  render() { if (open) render(); else if (records.isOpen()) records.render(); },
};
