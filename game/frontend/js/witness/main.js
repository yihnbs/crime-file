// 「기억을 잃은 목격자」의 흐름: 눈을 뜬다 → 병실과 복도를 오가며 듣고, 떠올리고, 보여 준다 → 최후의 진술 → 결말.
// 규칙과 대본은 서버에 있다 (backend/app/witness.py, content/witness/). 여기는 순서와 화면만 맡는다.
import './places.js';
import { bus, store } from '../api.js';
import { bgm, sfx, stopBgm } from '../audio.js';
import { PLACES } from '../places.js';
import { answer, closeDialog, converse, intro, isOpen as talking, playAs, press, say } from '../ui/dialog.js';
import { closeEyes, keysBar, openEyes, shake, toast } from '../ui/fx.js';
import { dayEnd } from '../ui/night.js';
import { goHome, pause, quit } from '../ui/pause.js';
import { panel } from '../ui/panel.js';
import { reopen, rest, start, view } from '../stage.js';
import { witness } from './api.js';
import { book } from './book.js';
import { closeFilm, film, filmOpen, preload } from './film.js';
import { BED, seat } from './places.js';
import { recall, recallOpen } from './recall.js';

const $ = (s) => document.querySelector(s); const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const hud = $('#whud'); const prompt = $('#prompt');
let playing = false; let acting = false; let saveNow = () => {};

const free = () => playing && !acting && !store.busy && !talking() && !recallOpen() && !book.isOpen() && !pause.isOpen() && !filmOpen();
const cast = () => store.state.people;

bus.addEventListener('witness', ({ detail: s }) => { hud.querySelector('.lead').textContent = s.lead; });
/** 새로 얻은 것을 알린다 */
const got = (r) => { if (r.clue) { sfx.clue(); toast(`수첩에 적었다: ${r.clue.name}`, 'clue'); } };

const lines = (rows) => rows.map((l) => ({ who: l.who, text: l.text, id: l.who === '나' ? 'me' : l.id, portrait: l.face === undefined ? (l.who === '나' ? undefined : null) : `${l.who === '나' ? 'yeoreum' : l.id}_f${l.face}` }));
const tell = async (name) => say(lines(await witness.scene(name)));

/** 한 가지 일을 하는 동안 다른 일을 막는다. 그 일로 장이 넘어가면 이어서 보여 준다 */
async function act(work) {
  if (acting) return; acting = true;
  try { const ev = await work(); if (ev?.type === 'chapter') await chapter(ev.n); else if (ev?.type === 'final') await statement(); }
  catch (e) { store.busy = false; view()?.release?.(); sfx.deny(); toast(e.message, 'warn'); } finally { acting = false; }
}

const remember = () => act(() => recall(store.state.lead));

async function interact() {
  const v = view(); const t = v?.target; if (!t || !free()) return;
  if (t.kind === 'exit') { await v.travel(t.id); toast(PLACES[t.id].name, 'place'); return; }
  await act(async () => {
    v.face(t.id);
    if (t.kind === 'npc') return talk(t.id);
    store.busy = true; v.focus(t.id, 'look'); sfx.lean();
    const [r] = await Promise.all([witness.look(t.id), wait(200)]);
    await say(r.lines.map((text) => ({ who: r.name, text, id: t.id, portrait: null }))); got(r); return r.event;
  });
}

function talk(id) {
  const p = cast()[id]; const last = id === 'det' && store.state.final;
  return converse({
    id, name: p.name, greeting: p.greeting,
    topics: () => [...cast()[id].topics, ...(last ? [{ id: 'final', label: '할 말이 있어요', new: true }] : [])],
    pick: () => book.pick({ head: `${p.name}에게 무엇을 보여 줄까?` }),
    send: async (ask) => (ask.topic === 'final' ? { lines: [], event: { type: 'final' } } : witness.talk(id, ask)),
    after(r) { panel.show(r.panel); got(r); if (r.contradiction) setTimeout(tune, 2500); },
  });
}

/** 지금 장에 맞는 곡과 빗소리 */
function tune() { if (!store.state) return; const n = store.state.chapter; bgm(n >= 4 ? 'maze' : n === 3 ? 'interro' : 'ward'); sfx.rain(n >= 4 ? 0.25 : 0.55); }

async function chapter(n) {
  playing = false; store.busy = true; prompt.classList.add('hidden'); await wait(300); await closeEyes(700);   // 대사가 나올 때까지 못 걷게
  if (n > 2) stopBgm(0.6);
  seat(n); await reopen('ward', BED); await wait(500); await openEyes(); view().face('det');
  if (n === 4) { sfx.heart(); shake(); }
  await tell(`ch${n}`);
  if (n === 3) for (const c of store.state.clues.filter((k) => ['BUTTON', 'MSG', 'GATE'].includes(k.id))) toast(`수첩에 적었다: ${c.name}`, 'clue');
  tune(); playing = true;
}

// ------------------------------------------------------------------ 최후의 진술
async function statement() {
  playing = false; store.busy = true; await tell('final'); store.busy = true; stopBgm(1); bgm('interro');
  const { ask, suspects } = await witness.questions(); const answers = {}; let body = null; const CONFESS = { id: 'confess', text: '…제가 그랬어요.', dim: true };
  const det = (text, options, face = 0) => answer({ id: 'det', name: '민상혁', face, text, options });
  /** 자백은 되돌릴 수 없으니 한 번 더 묻는다 */
  const sure = async () => (await det('…지금 한 말, 진술로 적습니다. 맞습니까?', [{ id: 'no', text: '잠깐만요.' }, { id: 'yes', text: '네. 제가 그랬어요.', dim: true }], 1)) === 'yes';
  const later = () => { closeDialog(); toast('조금 더 생각해 보기로 했다.'); tune(); playing = true; };
  for (const q of ask) {
    for (;;) { const a = await det(q.q, [...q.options, CONFESS]); if (!a) { later(); return; } if (a !== 'confess') { answers[q.id] = a; break; } if (await sure()) { body = { confess: true }; break; } }
    if (body) break;
  }
  if (!body) {
    const who = await det('그럼 묻겠습니다. 거기 또 누가 있었습니까?', suspects.map((s) => ({ id: s.id, text: `${s.name} · ${s.role}` })), 1); if (!who) { later(); return; }
    const first = await witness.finish({ answers, culprit: who });
    let r = first;
    if (who === 'mansu' && !first.ending && !/앞뒤|설명/.test(first.say)) {                     // 이름은 맞았다. 물건을 내야 한다
      await say([{ who: '민상혁', id: 'det', portrait: 'det_f1', text: '그 사람이 거기 있었다는 걸 뭘로 보여 줄 겁니까?' }], { keepOpen: true });
      const proof = await book.pick({ head: '그 사람이 옥상에 있었다는 증거', label: '이걸 내민다' }); if (!proof) { later(); return; }
      r = await witness.finish({ answers, culprit: who, proof: proof.id });
    }
    if (!r.ending) { await say([{ who: '민상혁', id: 'det', portrait: 'det_f1', text: r.say }]); tune(); playing = true; return; }
    await ending(r.ending); return;
  }
  await witness.finish(body); await ending('confess');
}

const END = { hold: ['「붙잡은 손」', '나는 놓지 않았다.'], visitor: ['「한 명 더 있었다」', '진짜 그 사람은 아직 병실을 드나든다.'], confess: ['「내가 그랬어」', '손등의 멍이 무엇이었는지는 아무도 묻지 않았다.'] };
async function ending(name) {
  playing = false; closeDialog(); hud.classList.add('hidden');
  const all = await witness.scene(`end_${name}`); const plain = (rows) => rows.map((l) => (l.who ? `"${l.text}"` : l.text));
  if (name === 'hold') {
    sfx.bang(); shake(); await say(lines(all)); stopBgm(1.5); await closeEyes(700); bgm('lullaby');
    const more = await witness.scene('end_hold2'); $('#lids').className = ''; await film('hold', plain(more), { keep: true });
  } else {
    const cut = name === 'visitor' ? 2 : 4; await say(lines(all.slice(0, cut))); stopBgm(1.5); await closeEyes(700); $('#lids').className = '';
    if (name === 'visitor') sfx.steps(); await film(name === 'visitor' ? 'visitor' : 'bruise', plain(all.slice(cut)), { keep: true });
  }
  await closeEyes(900); closeFilm(); rest(); sfx.rain(0); if (name !== 'hold') bgm('lullaby'); finale(name); await wait(300); $('#lids').className = '';
}
function finale(name) {
  const s = store.state; const [title, note] = END[name]; const n = (k) => s.clues.filter((c) => c.kind === k).length;
  dayEnd({ title, note, sum: [['quill', `되찾은 기억 ${n('memory')}/${s.memories_total}`], ['pin', `모은 것 ${n('clue')}개`]], acts: [['메인 화면으로', goHome], ['끝내기', quit]] });
}

// ------------------------------------------------------------------ 입력
/** main.js 가 넘겨주는 자판. Space 로 대사 넘기기·조사·대화, R 떠올리기, N 수첩, P AI */
export function key(e) {
  if (e.key === 'Escape') { if (!e.repeat) menuOpen(); return; }
  if (e.target.tagName === 'INPUT') return;
  if (e.code === 'Space' || e.key === 'Enter') { e.preventDefault(); if (!e.repeat || talking()) { if (!press()) interact(); } return; }
  if (e.metaKey || e.ctrlKey || e.repeat) return;
  if (e.code === 'KeyP') panel.toggle(); else if (!free()) return; else if (e.code === 'KeyR') remember(); else if (e.code === 'KeyN') book.toggle();
}
/** 메뉴나 저장 칸을 띄워도 되는 때인가 (js/main.js 의 calm 이 나머지를 본다) */
export const calm = () => playing && !filmOpen();
function menuOpen() { if (!calm() || $('.modal:not(.hidden)') || $('#lids').className) return; pause.open(saveNow); }
hud.addEventListener('click', (e) => {
  const d = e.target.closest('[data-w]')?.dataset.w; if (!d) return; e.target.blur?.();
  if (d === 'panel') panel.toggle(); else if (d === 'menu') menuOpen(); else if (d === 'save') saveNow(); else if (free()) ({ recall: remember, book: () => book.toggle() })[d]();
});

/** 사건을 시작한다. old = 이어하기 (js/save.js 의 loadFrom()), 없으면 새 판. 부르는 동안 화면은 까맣다 */
export async function play(old, save) {
  if (old) await begin(old, save); else await intro(() => begin(null, save));                                  // 새 판이면 1장의 첫 대화까지 건너뛸 수 있다
  if (store.state.ending) return;
  playing = true; keysBar([['방향키', '이동'], ['Space', '조사 · 대화'], ['R', '떠올리기'], ['N', '수첩']]);
}
async function begin(old, save) {
  saveNow = save; playAs('yeoreum', { KeyN: book, KeyP: panel }); preload();
  document.querySelector('#panel .flow').classList.add('hidden');
  if (old) { witness.resume(old.state); store.seen = new Set(old.seen); }
  else { await say(lines(await witness.scene('opening'))); store.seen.clear(); await witness.newGame(); }
  const s = store.state; seat(s.chapter);
  if (s.ending) { finale(s.ending); $('#black').classList.add('hidden'); bgm('lullaby'); return; }
  const spot = old?.spot && PLACES[old.spot.place] ? old.spot : { place: 'ward', ...BED };
  await start(spot); await closeEyes(250); $('#black').classList.add('hidden'); hud.classList.remove('hidden'); tune(); await openEyes();
  if (!old) { store.busy = true; view().face('det'); await tell('ch1'); }
}
/** 걸어 다닐 수 있는 때인가 */
export { free };
