// 수사 수첩 = 추리 보드. 증거와 증언이 압정으로 꽂히고, 카드끼리 실로 잇는다.
//  · 가는 실: 이미 드러난 사실로 저절로 이어진다 (board_plan.js linksOf)
//  · 굵은 실: 플레이어의 메모. 맞고 틀림을 말하지 않는다. 같은 두 장을 한 번 더 이으면 툭 떨어진다
//  · 들이밀어서 정말 모순이었던 증언과 증거의 실은 팽팽하게 남는다 (proven)
// 들이밀기 때는 '증언 → 증거' 순서로 고른다. 규칙은 board_plan.js, 그림은 board_art.js.
import { store } from '../api.js';
import { sfx } from '../audio.js';
import { Quake } from '../lens.js';
import { settings } from '../settings.js';
import { WORLD, cardsOf, linksOf, wish, fit, toward, nameOf } from './board_plan.js';
import { cork, frame, paper, photo, pin, thread } from './board_art.js';

const el = document.getElementById('notebook'); const $ = (s) => el.querySelector(s);
const view = $('.view'); const board = $('.board'); const reader = $('.reader'); const hint = $('.hint'); const foot = $('.foot'); const read = $('.read');
const LIST = { person: $('.people'), say: $('.testimonies'), clue: $('.clues') };
const under = $('.under').getContext('2d'); const over = $('.over').getContext('2d');
const PAD = [8, 22, 8, 18];               // 나무 틀 두께 [왼쪽, 위, 오른쪽, 아래] (css/board.css 의 .view 와 같다)
const NOTCH = 3;                          // 압정이 꽂히는 자리 (카드 위 끝에서)
const DROP = 170;                         // 새 카드가 내려와 꽂히기까지 (ms)

let picking = null;                       // 들이밀 것 고르는 중 { resolve, step, npc, lie_id, mode, from }
let afterClose = () => {};
let cards = []; let links = [];           // 지금 카드와 저절로 이어진 실
const live = new Map();                   // key → { card, li, at: [x, y] }
let sel = null; let zoom = 1; let tie = null;   // 고른 카드, 1 가까이 · 0.5 멀리, 잇는 중인 실 { from, to: [x, y] }
let open = false; let ready = false; const waiting = new Set();   // waiting: 아직 안 꽂힌 새 카드
let moves = []; let quake = null; let raf = 0; let last = 0;       // 팽팽해지거나 떨어지는 실

// ------------------------------------------------------------------ 저장: 카드 자리와 실은 이 판(sid)에 남는다
const KEY = 'whiteout.board'; const blank = (sid) => ({ sid, at: {}, mine: [], proven: [], seen: [], spot: {} });
let note = blank(null);
function recall() {
  const sid = store.state?.sid ?? store.sid; if (note.sid === sid) return;
  let old = null; try { old = JSON.parse(localStorage.getItem(KEY)); } catch { /* 저장소를 못 쓰면 이번 판에만 남는다 */ }
  note = old?.sid === sid ? { ...blank(sid), ...old } : blank(sid); live.forEach((c) => c.li.remove()); live.clear(); sel = null; if (WORLD[1] !== 640) { WORLD[1] = 640; pave(); }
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
  li.append(cv, tag('b', card.name), tag('p', card.type === 'say' ? `"${card.text}"` : card.sub || card.text), tag('i', '', 'pin'));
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
  mark(); save(); $('.count').textContent = `증거 ${store.state.clues.length} · 증언 ${store.state.testimonies.length}`;
  if (fresh.length) nail(fresh); draw();
}

/** 고를 수 있는 카드인가 */
function can(card) {
  if (tie) return card.key !== tie.from;
  if (!picking) return true;
  return picking.step === 'testimony' ? card.type === 'say' && card.npc === picking.npc && !card.broken : card.type === 'clue';
}
/** 고른 카드·고를 수 있는 카드·사람을 골랐을 때 이어진 카드를 표시한다 */
function mark() {
  const who = !picking && !tie && sel?.startsWith('p:') ? sel : null; const kin = who && new Set([who, ...links.concat(note.mine, note.proven).filter((l) => l.includes(who)).flat()]);
  board.classList.toggle('gather', !!who && kin.size > 1);
  for (const [k, c] of live) for (const [name, on] of [['sel', k === sel], ['pick', !!picking && can(c.card)], ['kin', !!kin?.has(k)], ['wait', waiting.has(k)]]) c.li.classList.toggle(name, on);
  const c = live.get(sel)?.card; const shown = picking && c && can(c); read.classList.toggle('hidden', !shown);
  if (shown) { const u = unit() * zoom; read.classList.toggle('up', middle(live.get(sel))[1] * u - view.scrollTop > view.clientHeight * 0.55); }   // 고른 카드를 덮지 않게 반대쪽에
  if (shown) read.replaceChildren(tag('b', c.type === 'say' ? `${c.name}의 증언` : c.name), tag('p', c.type === 'say' ? `"${c.text}"` : c.text));
  foot.replaceChildren(tag('span', c && !picking ? (c.type === 'say' ? `${c.name}의 증언` : c.name) : ''), ...keysNow().flatMap(([k, t]) => [tag('kbd', k), tag('em', t)]));
}
const keysNow = () => (tie ? [['방향키', '이을 카드'], ['Space', '꽂기'], ['Esc', '놓기']] : picking ? [['방향키', '고르기'], ['Space', '내밀기'], ['Esc', '그만두기']]
  : [['방향키', '고르기'], ['Space', '읽기'], ['T', '실 잇기'], ['Shift+방향키', '옮기기'], ['Z', zoom === 1 ? '전체 보기' : '가까이']]);

// ------------------------------------------------------------------ 보는 자리
const size = () => [view.clientWidth, view.clientHeight];
/** 판 위의 점을 화면 가운데로 */
function lookAt([x, y], smooth = true) { const u = unit() * zoom; const [w, h] = size(); view.scrollTo({ left: x * u - w / 2, top: y * u - h / 2, behavior: smooth ? 'smooth' : 'instant' }); }
/** 카드가 화면 밖이거나 가장자리에 걸렸으면 따라간다 */
function follow(key) {
  const c = live.get(key); if (!c) return; const u = unit() * zoom; const [w, h] = size(); const m = 14 * u; const low = picking ? 74 * unit() : 0; const [x, y] = c.at.map((v) => v * u); const [cw, ch] = c.card.size.map((v) => v * u);
  const go = (a, b, now, len) => (a - m < now ? a - m : b + m > now + len ? b + m - len : now);
  view.scrollTo({ left: go(x, x + cw, view.scrollLeft, w), top: go(y, y + ch, view.scrollTop, h - low), behavior: 'smooth' });
}
function magnify(z, at) {
  const [w, h] = size(); const was = unit() * zoom; const c = at ?? (live.has(sel) ? middle(live.get(sel)) : [(view.scrollLeft + w / 2) / was, (view.scrollTop + h / 2) / was]);
  zoom = z; board.style.setProperty('--zoom', z); el.classList.toggle('wide', z < 1); $('.far').firstChild.textContent = z === 1 ? '전체 보기' : '가까이 보기'; lookAt(c, false); mark();
}
/** 카드가 다 들어오는 보기. 가까이서 다 보이면 가까이, 아니면 전체 */
function survey() {
  const all = [...live.values()]; const lo = [0, 1].map((i) => Math.min(...all.map((c) => c.at[i]))); const hi = [0, 1].map((i) => Math.max(...all.map((c) => c.at[i] + c.card.size[i])));
  const [w, h] = size().map((v) => v / unit()); magnify(hi[0] - lo[0] <= w - 8 && hi[1] - lo[1] <= h - 8 ? 1 : 0.5, [0, 1].map((i) => (lo[i] + hi[i]) / 2));
}
function choose(key, chase = true) { if (key === sel) return; sel = key; if (chase && key) follow(key); if (tie && key) tie.to = pinOf(key); mark(); draw(); }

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

function startTie(from, to) { if (reading()) shut(); tie = { from, to: to ?? null }; sel = from; sfx.lift(); setHint(); mark(); draw(); }
function endTie(key) {
  const { from, to } = tie; tie = null; setHint();
  if (!key || key === from) { if (to) fall(pinOf(from), to); sel = from; } else {
    const i = has(note.mine, from, key); if (i >= 0) { note.mine.splice(i, 1); fall(pinOf(from), pinOf(key)); } else { note.mine.push([from, key]); pull([from, key], false); } sel = key; save();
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
function lift(key) {
  const c = live.get(key); if (!c) return; const { card } = c; sel = key; const box = $('.in'); const page = $('.page'); box.replaceChildren(); sfx.lift();
  const line = (t, cls) => box.append(tag('p', t, cls)); box.append(tag('h4', card.type === 'say' ? `${card.name}의 증언` : card.name));
  if (card.type === 'person') {
    line(card.sub, 'sub'); const said = cards.filter((v) => v.npc === card.id); const seen = links.filter(([a, b]) => b === key && a[0] === 'c').map(([a]) => live.get(a).card.name);
    for (const t of said) line(`"${t.text}"`, t.broken ? 'lie' : 'quote'); if (seen.length) line(`이름이 나온 증거: ${seen.join(', ')}`, 'sub'); if (!said.length && !seen.length) line('아직 아는 것이 없다.', 'sub');
  } else if (card.type === 'say') { line(`"${card.text}"`, card.broken ? 'lie' : 'quote'); if (card.broken) line('거짓말로 드러났다.', 'sub'); } else line(card.text);
  const pic = !!PHOTO[card.kind]; reader.classList.remove('hidden'); reader.classList.toggle('with-pic', pic); box.scrollTop = 0; page.querySelector('canvas')?.remove();
  const h = Math.max(pic ? 112 : 70, Math.ceil(box.offsetHeight / unit())); const cv = paper(card.kind === 'face' ? 'photo' : card.kind, 340, h, card.key); page.style.setProperty('--h', h); page.prepend(cv); if (pic) photo(cv, card, [14, 16, 92, 78]).catch(() => {});
  page.style.animation = 'none'; void page.offsetWidth; page.style.animation = ''; follow(key); mark(); draw();
}
function shut() { reader.classList.add('hidden'); sfx.lift(); }

// ------------------------------------------------------------------ 들이밀기
function setHint() {
  hint.classList.toggle('hidden', !picking && !tie); $('.count').classList.toggle('hidden', !!(picking || tie));
  if (tie) { hint.textContent = '어느 카드에 이을까? 이미 이은 카드를 고르면 실을 뗀다.'; return; }
  if (!picking) return; const who = nameOf(store.state, picking.npc);
  hint.textContent = picking.step === 'testimony' ? `① ${who}의 어느 증언이 이상해?` : picking.mode === 'share' ? `${who}에게 어떤 정보를 먼저 알려줄까? 상대가 어떻게 쓸지는 몰라.` : '② 무엇으로 반박할까?';
}
function take(key) {
  const { card } = live.get(key);
  if (picking.step === 'testimony') { sfx.click(); picking.lie_id = card.lie; picking.step = 'clue'; picking.from = key; sel = null; setHint(); mark(); draw(); return; }
  if (picking.done) return; picking.done = true; const res = picking.mode === 'share' ? { clue: card.id } : { clue: card.id, lie_id: picking.lie_id };
  sel = key; pull([picking.from ?? `p:${picking.npc}`, key], true); setTimeout(() => finish(res), 240);   // 실이 팽팽해지는 걸 보고 닫힌다
}
function finish(result) { const p = picking; if (!p) return; picking = null; hide(); if (!result) sfx.close(); p.resolve(result); }
function hide() { open = false; tie = null; moves = []; quake = null; hand = null; board.style.translate = ''; reader.classList.add('hidden'); el.classList.remove('picking'); el.classList.add('hidden'); setHint(); }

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
  if (!open || e.metaKey || e.ctrlKey || e.altKey) return; const dir = ARROW[e.code]; const go = e.code === 'Space' || e.key === 'Enter'; let used = true;
  if (dir && reading() && dir[1]) $('.in').scrollBy({ top: dir[1] * 40 * unit(), behavior: 'smooth' });
  else if (dir && e.shiftKey && !tie && !reading()) nudge(dir);
  else if (dir) step(dir);
  else if (go && e.repeat) used = true;                                               // 꾹 누르고 있다고 열고 닫기를 되풀이하지 않는다
  else if (go && reading()) shut();
  else if (go && tie) endTie(sel);
  else if (go && picking) { if (live.has(sel) && can(live.get(sel).card)) take(sel); }
  else if (go) { if (sel) lift(sel); }
  else if (e.key === 'Escape') { if (reading()) shut(); else if (tie) endTie(null); else notebook.close(); }
  else if (e.code === 'KeyT') { if (tie) endTie(null); else if (sel && !picking) startTie(sel); }
  else if (e.code === 'KeyZ') { if (!reading()) magnify(zoom === 1 ? 0.5 : 1); }
  else used = e.code === 'KeyL' || e.code === 'KeyP';                                 // 수첩을 연 채로 다른 창을 겹쳐 열지 않는다
  if (used) { e.preventDefault(); e.stopPropagation(); }
}
addEventListener('keydown', onKey, true);

// ------------------------------------------------------------------ 마우스: 카드는 끌어서 옮기고, 압정은 끌어서 잇고, 판은 끌어서 둘러본다
let hand = null; let stirred = false;     // stirred: 연 뒤로 마우스를 움직였나 (가만히 놓인 마우스 밑의 카드가 저절로 골라지지 않게)
const spot = (e) => { const r = board.getBoundingClientRect(); return [((e.clientX - r.left) / r.width) * WORLD[0], ((e.clientY - r.top) / r.height) * WORLD[1]]; };
const cardAt = (e) => document.elementFromPoint(e.clientX, e.clientY)?.closest?.('#notebook .card')?.dataset.key ?? null;
view.addEventListener('pointerdown', (e) => {
  if (e.button || reading()) return; const key = e.target.closest('.card')?.dataset.key ?? null; const [x, y] = spot(e); const at = key && live.get(key).at;
  hand = { key, x: e.clientX, y: e.clientY, grip: key && [x - at[0], y - at[1]], scroll: [view.scrollLeft, view.scrollTop], pin: !!e.target.closest('.pin') && !picking && !tie, moved: false };
});
addEventListener('pointermove', (e) => {
  if (!open) return; if (!stirred) { stirred = true; const k = cardAt(e); if (k && !hand && !tie && !reading() && !waiting.has(k) && can(live.get(k).card)) choose(k, false); }
  if (tie && !hand) { tie.to = spot(e); const k = cardAt(e); sel = k ?? tie.from; mark(); draw(); return; }
  if (!hand) return; if (!hand.moved && Math.hypot(e.clientX - hand.x, e.clientY - hand.y) <= 5) return;
  if (!hand.moved) { hand.moved = true; if (hand.pin) startTie(hand.key, spot(e)); else if (hand.key && !picking && !tie) { sfx.lift(); live.get(hand.key).li.classList.add('held'); choose(hand.key, false); } }
  if (tie) { tie.to = spot(e); const k = cardAt(e) ?? tie.from; if (k !== sel) { sel = k; mark(); } draw(); return; }
  if (hand.key && !picking) { const c = live.get(hand.key); const p = spot(e); put(c, p.map((v, i) => Math.round(Math.max(0, Math.min(WORLD[i] - c.card.size[i], v - hand.grip[i]))))); draw(); return; }
  view.scrollTo({ left: hand.scroll[0] - (e.clientX - hand.x), top: hand.scroll[1] - (e.clientY - hand.y), behavior: 'instant' });
});
addEventListener('pointerup', (e) => {
  const h = hand; hand = null; if (!open || !h) return;
  if (!h.moved) { if (h.pin) startTie(h.key, spot(e)); else if (tie) endTie(h.key); else if (h.key) press(h.key); return; }
  if (tie) { endTie(cardAt(e)); return; }
  if (h.key && !picking) { const c = live.get(h.key); c.li.classList.remove('held'); if (!free(c.at, c.card.size, h.key)) put(c, fit(boxes(h.key), middle(c), c.card.size, 2) ?? note.at[h.key]); note.at[h.key] = c.at; save(); sfx.pin(); jolt(2, 110); draw(); }
});
addEventListener('pointercancel', () => { if (hand?.key) live.get(hand.key)?.li.classList.remove('held'); hand = null; });
function press(key) { const { card } = live.get(key); if (!picking) lift(key); else if (can(card)) take(key); }
view.addEventListener('mouseover', (e) => { const k = e.target.closest('.card')?.dataset.key; if (!stirred || !k || hand || tie || waiting.has(k) || !can(live.get(k).card)) return; choose(k, false); });

$('.close').addEventListener('click', () => notebook.close());
$('.far').addEventListener('click', () => magnify(zoom === 1 ? 0.5 : 1));
$('.tie').addEventListener('click', () => startTie(sel));
$('.back').addEventListener('click', shut);
reader.addEventListener('click', (e) => { if (e.target === reader) shut(); });

export const notebook = {
  isOpen: () => open,
  toggle() { if (open) this.close(); else this.open(); },
  open() {
    sfx.open(); document.activeElement?.blur?.(); open = true; el.classList.remove('hidden'); el.classList.toggle('picking', !!picking); setHint(); recall();
    stirred = false; if (!ready) { ready = true; pave(); frame($('.rim'), PAD); }
    render(); survey(); if (picking) { sel = null; mark(); draw(); }
  },
  close() { if (picking) { finish(null); return; } sfx.close(); hide(); afterClose(); },
  onClose(fn) { afterClose = fn; },
  /** 들이밀 증거 고르기 → {clue, lie_id} 또는 null */
  pick(npc, mode = 'present') {
    return new Promise((resolve) => {
      const say = mode === 'present' && cardsOf(store.state, () => null).some((c) => c.type === 'say' && c.npc === npc && !c.broken);
      picking = { resolve, npc, mode, step: say ? 'testimony' : 'clue', lie_id: null, from: null }; this.open();
    });
  },
  /** 조사해서 나온 증거: 그 물건의 현장 사진으로 꽂힌다 */
  snap(clue, spotId) { recall(); note.spot[clue] = spotId; save(); },
  /** 들이민 증거가 그 증언과 정말 어긋났다 → 둘 사이의 실이 팽팽하게 남는다 */
  proven({ clue, lie_id }) { const t = store.state.testimonies.find((v) => v.lie_id && v.lie_id === lie_id); if (!t) return; recall(); const p = [`t:${t.id}`, `c:${clue}`]; if (has(note.proven, ...p) < 0) note.proven.push(p); save(); },
  render() { if (open) render(); },
};
