// 「기억을 잃은 목격자」의 흐름: 눈을 뜬다 → 병실과 복도를 오가며 듣고, 떠올리고, 보여 준다 → 최후의 진술 → 결말.
// 규칙과 대본은 서버에 있다 (backend/app/witness.py, content/witness/). 여기는 순서와 화면만 맡는다.
import { recast } from '../busts.js';
import { tr } from '../i18n.js';
import './places.js';
import { ai, bus, store } from '../api.js';
import { bgm, sfx, stopBgm } from '../audio.js';
import { PLACES } from '../places.js';
import { answer, closeDialog, converse, intro, isOpen as talking, playAs, press, say } from '../ui/dialog.js';
import { closeUp } from '../ui/closeup.js';
import { offer } from '../ui/offer.js';
import { INTO, fadeOut, fadeIn, shake, toast } from '../ui/fx.js';
import { dayEnd } from '../ui/night.js';
import { lapse, showLives } from '../ui/lives.js';
import { lookBack } from '../ui/lookback.js';
import { goHome, pause } from '../ui/pause.js';
import { goBack } from '../days.js';
import { panel } from '../ui/panel.js';
import { reopen, rest, start, view } from '../stage.js';
import { witness } from './api.js';
import { picture } from './art.js';
import { book } from './book.js';
import { closeFilm, film, filmOpen, preload } from './film.js';
import { BED, seat } from './places.js';
import { match, matchOpen } from './match.js';
import { recall, recallOpen } from './recall.js';
import { lights, roof, roofOpen } from './roof.js';
import { afterTalk } from '../visit.js';

const $ = (s) => document.querySelector(s); const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const hud = $('#whud'); const prompt = $('#prompt');
let playing = false; let acting = false; let saveNow = () => {};

const free = () => playing && !acting && !store.busy && !talking() && !recallOpen() && !book.isOpen() && !pause.isOpen() && !filmOpen() && !roofOpen() && !matchOpen();
const cast = () => store.state.people;

bus.addEventListener('arrive', () => { if (free()) interact(); });   // 눌러서 걸어온 끝 (js/world.js)
bus.addEventListener('witness', ({ detail: s }) => { hud.querySelector('.lead').textContent = s.lead; hud.querySelector('[data-w=next]').classList.toggle('hidden', !s.leave); });
/** 새로 얻은 것을 알린다 */
const got = (r) => { if (r.clue) { sfx.clue(); closeUp(picture(r.clue.id), r.clue.name, { note: INTO(), ms: 1700 }); } };

const lines = (rows) => rows.map((l) => ({ who: l.who, text: l.text, id: l.who === tr('me') ? 'me' : l.id, sfx: l.sfx, portrait: l.face === undefined ? (l.who === tr('me') ? undefined : null) : `${l.who === tr('me') ? 'yeoreum' : l.id}_f${l.face}` }));
const tell = async (name) => say(lines(await witness.scene(name)));

/** 한 가지 일을 하는 동안 다른 일을 막는다. 그 일로 장이 넘어가면 이어서 보여 준다 */
async function act(work, last = false) {
  if (acting) return; acting = true; let bad = false;
  try { const ev = await work(); if (ev?.type === 'chapter') await chapter(ev.n); else if (ev?.type === 'final') await statement(); }
  catch (e) { bad = true; store.busy = false; view()?.release?.(); sfx.deny(); toast(e.message, 'warn'); } finally { acting = false; }
  if (last || bad || !wrapUp()) watch();
}

/** 상장 전야의 wrapDay 와 같다: 꼭 할 것을 다 했으면 장마다 한 번 묻는다. 더 할 것이 하나도 없으면 묻지 않고 눈을 감는다. 형사가 따지러 오는 중이면 그 뒤에 */
let offered = '';
function wrapUp() {
  const s = store.state; if (!free() || !s?.enough || (s.detective?.ask && detHere())) return false;
  const all = s.enough === 'all'; const key = `${store.sid}:${s.chapter}`; if (!all && offered === key) return false;
  offered = key; act(async () => { await wait(700); if (all) await say([{ who: tr('me'), text: tr('witness.all_done') }]); return goOn(all ? null : tr('witness.next_now')); }, true); return true;
}

const memories = () => store.state.clues.filter((c) => c.kind === 'memory').map((c) => c.id);
const remember = () => act(async () => {
  const had = memories(); const ev = await recall(store.state.lead); const back = memories().find((m) => !had.includes(m));
  if (ev?.type === 'roof') await onRoof(null); else if (back && lights(back)) { await wait(2900); await onRoof(back); }      // 필름이 걷힌 다음
  return ev;
});
async function onRoof(memory) { sfx.rain(0.8); await roof(memory); tune(); }
/** 이 장은 여기까지. 덜 했으면 막힌다 */
const sleepOn = () => act(() => goOn(store.state.enough ? undefined : ''));
/** 「힌트를 본다」: 지금 할 것 하나를 혼잣말로 */
const hint = () => act(async () => { const { text } = await witness.hint(); if (text) await say([{ who: tr('me'), text: `(${text})`, id: 'me' }]); }, true);
/** ask: 묻는 말. null 이면 안 묻는다 */
async function goOn(ask) {
  const n = store.state.chapter; const go = n === 2 ? witness.close : () => witness.next(n); const r = ask === null ? await go() : await goBack(tr('witness.next'), go, witness.hint, ask);
  if (r?.close) { await asleep(r.close); return (await witness.next(n)).event; }
  return r?.event;
}
/** 내가 눈을 감은 사이: 그동안 인물끼리 만난다. 화면에는 누가 만났는지만 나온다 */
async function asleep({ title, remark, met }) {
  const s = store.state; prompt.classList.add('hidden'); await fadeOut(); hud.classList.add('hidden'); showLives(false); await night(3);
  let wake = null; const on = new Promise((r) => { wake = r; }); const n = (k) => s.clues.filter((c) => c.kind === k).length;
  const off = dayEnd({ title, remark, met, sum: [['quill', tr('sum.memories', n('memory'), s.memories_total)], ['quill', tr('sum.said', s.testimonies.length)]], acts: [[tr('witness.wake'), wake], [tr('pause.save'), saveNow], [tr('go.home'), goHome]] });
  $('#lids').className = ''; await on; await fadeOut(); off(); hud.classList.remove('hidden'); showLives();
}

async function interact() {
  const v = view(); const t = v?.target; if (!t || !free()) return;
  if (t.kind === 'exit') { await v.travel(t.id); toast(PLACES[t.id].name, 'place'); if (t.id === 'hall' && store.state.rookie) await act(async () => { await say(lines((await witness.corridor()).lines)); }); watch(); return; }
  let left = false;
  await act(async () => {
    v.face(t.id);
    if (t.kind === 'npc') { const ev = await talk(t.id); left = !ev; return ev; }
    if (t.kind === 'extra') { await say(lines((await witness.rookie()).lines)); return null; }
    store.busy = true; v.focus(t.id, 'look'); sfx.lean();
    const [r] = await Promise.all([witness.look(t.id), wait(200)]);
    const read = (x) => say(x.lines.map((text) => ({ who: x.name, text, id: t.id, portrait: null }))); await read(r);
    if (r.match) { store.busy = true; if (!await match()) { store.busy = false; return null; } const f = await witness.look(t.id, true); got(f); await wait(500); await read(f); return f.event; }
    got(r); if (r.aside.length) await say(lines(r.aside)); return r.event;
  });
  if (left) comeOver(t.id);
}

/** 보여 줄 것을 상장 전야처럼 대화창 안에서 고른다. {id, name} 또는 null */
async function show(id) {
  const r = await offer(id, 'clue', { picture, memo: (c) => c.text.split('\n'), ask: tr('final.show', cast()[id].name) });
  return r && { id: r.clue, name: store.state.clues.find((c) => c.id === r.clue).name };
}

/** 얘기를 끝낸 뒤: 그 사람이 누구에게 알릴지, 누가 나에게 올지 스스로 정한다. 형사가 전해 들으면 나를 보는 눈이 달라질 수 있다 */
const comeOver = (npc) => afterTalk(npc, { world: () => view()?.world, free, act, move: witness.move, talk: (id, opening) => talk(id, opening),
  take: async () => { const was = store.state.detective?.stance; const x = await witness.takeMove(); eyed(was, store.state.detective?.stance); return x; } });

function talk(id, opening = null) {
  const p = cast()[id]; const last = id === 'det' && store.state.final;
  let was = store.state.detective?.stance;
  return converse({
    id, name: p.name, greeting: opening ?? p.greeting,
    topics: () => [...cast()[id].topics, ...(last ? [{ id: 'final', label: tr('final.open'), new: true }] : [])],
    picture, pick: () => show(id),
    send: async (ask) => (ask.topic === 'final' ? { lines: [], event: { type: 'final' } } : witness.talk(id, ask)),
    after(r) { panel.show(r.panel); got(r); if (r.contradiction) setTimeout(tune, 2500); const now = store.state.detective?.stance; eyed(was, now); was = now; },
  });
}

// ------------------------------------------------------------------ 나를 수사하는 형사
let digging = false;
const eyed = (was, now) => { if (was && now && now !== was && playing) toast(tr(`det.look.${now}`), 'place'); };      // 형사의 태도가 달라졌다
const detHere = () => !!PLACES[view()?.world?.id]?.npcs.some((n) => n.id === 'det');
/** 새로 들은 말이 쌓였으면 형사가 뒤에서 수사하고 (backend/app/detective.py), 따질 게 생겼으면 같은 방에 있을 때 다가와 묻는다 */
function watch() {
  const d = store.state?.detective; if (!d || !playing) return;
  if (d.due && !digging) {
    digging = true; store.digging = 'det'; const sid = store.sid;
    witness.investigate().then((r) => {
      if (!r) return; panel.dug(r.now);
      eyed(r.was.stance, r.now.stance);
    }).catch(() => {}).finally(() => { digging = false; store.digging = null; if (store.sid === sid) watch(); });
  } else if (d.ask) wait(700).then(() => { if (free() && store.state.detective?.ask && detHere()) act(confront); });
}
/** 형사가 먼저 말을 건다. 그대로라고 하거나, 고쳐 말하거나, 직접 치거나, 증거를 내밀 수 있다. 그냥 나가면 대답을 피한 것이 된다 */
async function confront() {
  const p = cast().det; let told = false;
  store.busy = true; sfx.steps(); await view().world.approach('det'); view().face('det'); await wait(250);
  const r = await converse({
    id: 'det', name: p.name, says: true, greeting: store.state.detective.ask, picture, pick: () => show('det'),
    topics: () => ['fix', 'stand'].map((id) => ({ id, label: tr(`det.${id}`), heard: false })),
    send: async (ask) => { const a = await (ask.topic ? witness.settle(ask.topic) : witness.talk('det', ask)); if (!a.failed) { told = true; a.event ??= { type: 'settled' }; } return a; },
    after(a) { panel.show(a.panel); got(a); },
  });
  if (told) return r;
  const a = await witness.settle('silent'); await say(a.lines.map((l) => ({ who: p.name, id: 'det', portrait: `det_f${l.face}`, text: l.text }))); return a.event;
}

/** 지금 장에 맞는 곡과 빗소리 */
function tune() { if (!store.state) return; const n = store.state.chapter; bgm(n >= 4 ? 'maze' : n === 3 ? 'interro' : 'ward'); sfx.rain(n >= 4 ? 0.25 : 0.55); }

/** 눈을 감은 사이 누가 다녀간다. 까만 화면에 소리와 글만 나온다 (2장과 3장 사이는 하루 마감 화면 앞, asleep) */
async function night(n) { stopBgm(0.6); rest(); $('#black').classList.remove('hidden'); $('#lids').className = ''; await wait(500); await tell(`night${n}`); await wait(300); await fadeOut(0); $('#black').classList.add('hidden'); }
async function chapter(n) {
  playing = false; store.busy = true; prompt.classList.add('hidden'); await wait(300); await fadeOut();   // 대사가 나올 때까지 못 걷게
  if (n > 2) stopBgm(0.6);
  if (n !== 3) await night(n);
  seat(n); await reopen('ward', BED); await wait(500); await fadeIn(); view().face('det');
  if (n === 4) { sfx.heart(); shake(); }
  await tell(`ch${n}`);
  if (n === 3) for (const c of store.state.clues.filter((k) => ['BUTTON', 'MSG', 'GATE'].includes(k.id))) toast(tr('fx.kept_name', c.name), 'clue');
  tune(); playing = true;
}

// ------------------------------------------------------------------ 최후의 진술
/** 다섯 가지 설명 → 누구 → 거기 있었다는 증거 → 숨긴 까닭. 차례와 판정은 서버가 정한다 (witness.py finish). 누구를 짚어도 똑같이 묻는다 */
async function statement() {
  const has = (id) => store.state.clues.some((c) => c.id === id); const told = store.state.stated;                       // 다섯 가지를 이미 맞게 설명했으면 누구인지부터 이어서
  if (!has('FOOT') && await answer({ name: tr('me'), text: tr('final.bare'), options: [{ id: 'look', text: tr('final.look') }, { id: 'tell', text: tr('final.tell') }] }) !== 'tell') { closeDialog(); return; }
  playing = false; store.busy = true;
  if (!has('RESTORE')) { await tell('phone'); got(await witness.talk('det', { topic: 'restore' })); await wait(1900); store.busy = true;      // 복구된 메시지를 모르고는 답할 수 없는 물음이 있다
    if (await answer({ name: tr('me'), text: tr('final.texts'), options: [{ id: 'look', text: tr('final.look') }, { id: 'tell', text: tr('final.tell') }] }) !== 'tell') { closeDialog(); tune(); playing = true; return; }
  }
  if (!told) await tell('final'); store.busy = true; stopBgm(1); bgm('interro');
  const { ask, suspects } = await witness.questions(); const CONFESS = { id: 'confess', text: tr('final.confess'), dim: true };
  const det = (text, options, face = 0) => answer({ id: 'det', name: tr('name.det'), face, text, options });
  const hear = (text, opt) => say([{ who: tr('name.det'), id: 'det', portrait: 'det_f1', text }], opt);
  /** 자백은 되돌릴 수 없으니 한 번 더 묻는다 */
  const sure = async () => (await det(tr('final.sure'), [{ id: 'no', text: tr('final.wait') }, { id: 'yes', text: tr('final.yes'), dim: true }], 1)) === 'yes';
  const back = () => { tune(); playing = true; }; const later = () => { closeDialog(); toast(tr('final.later')); back(); };
  if (!told) {
    const answers = {};
    for (const q of ask) {
      for (;;) {
        const a = await det(q.q, [...q.options, CONFESS]); if (!a) { later(); return; }
        if (a !== 'confess') { answers[q.id] = a; break; }
        if (await sure()) { await witness.finish({ confess: true }); await ending('confess'); return; }
      }
    }
    const r = await witness.finish({ answers }); if (r.say) { await hear(r.say); await lapse(); back(); return; }
  }
  const who = await det(told ? tr('final.again') : tr('final.ask'), suspects.map((s) => ({ id: s.id, text: `${s.name} · ${s.role}` })), 1); if (!who) { later(); return; }
  const HEAD = { proof: tr('final.proof'), motive: tr('final.motive') }; const body = { culprit: who };
  for (;;) {
    const r = await witness.finish(body); if (r.ending) { await ending(r.ending); return; }
    await hear(r.say ?? r.ask, { keepOpen: true }); await lapse();
    const it = await book.pick({ head: HEAD[r.step], label: tr('final.hold_out'), mixed: true }); if (!it) { later(); return; }   // 약한 근거면 그 자리에서 다시 고른다
    body[r.step] = it.id;
  }
}

const END = { hold: [tr('end.hold.0'), tr('end.hold.1')], visitor: [tr('end.visitor.0'), tr('end.visitor.1')], confess: [tr('end.confess.0'), tr('end.confess.1')] };
async function ending(name) {
  playing = false; closeDialog(); hud.classList.add('hidden'); showLives(false);
  const all = await witness.scene(`end_${name}`); const plain = (rows) => rows.map((l) => (l.who ? `"${l.text}"` : l.text));
  if (name === 'hold') {
    sfx.bang(); shake(); await say(lines(all)); stopBgm(1.5); await fadeOut(); bgm('lullaby');
    const more = await witness.scene('end_hold2'); $('#lids').className = ''; await film('hold', plain(more), { keep: true });
  } else {
    const cut = name === 'visitor' ? 3 : 4; await say(lines(all.slice(0, cut))); stopBgm(1.5); await fadeOut(); $('#lids').className = '';
    if (name === 'visitor') sfx.steps(); await film(name === 'visitor' ? 'visitor' : 'bruise', plain(all.slice(cut)), { keep: true });
  }
  await fadeOut(900); closeFilm(); rest(); sfx.rain(0); if (name !== 'hold') bgm('lullaby'); $('#black').classList.remove('hidden'); $('#lids').className = ''; await lookBack(witness.lookback); finale(name); await wait(300); $('#black').classList.add('hidden');
}
function finale(name) {
  const s = store.state; const [title, note] = END[name]; const n = (k) => s.clues.filter((c) => c.kind === k).length; const st = s.stats ?? {};
  dayEnd({ title, note, sum: [['quill', tr('sum.memories', n('memory'), s.memories_total)], ['pin', tr('sum.found', n('clue'))], ['quill', tr('sum.broke', st.broke ?? 0, st.lies ?? 4)], ['quill', tr('sum.asked', st.asked ?? 0)]], acts: [[tr('go.home'), goHome]] });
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
export const calm = () => playing && !filmOpen() && !roofOpen() && !matchOpen();
export const nudge = () => witness.nudge();
function menuOpen() { if (!calm() || $('.end') || $('.modal:not(.hidden)') || $('#lids').className) return; pause.open(saveNow); }
hud.addEventListener('click', (e) => {
  const d = e.target.closest('[data-w]')?.dataset.w; if (!d) return; e.target.blur?.();
  if (d === 'menu') menuOpen(); else if (free()) ({ recall: remember, next: sleepOn, hint, book: () => book.toggle() })[d]();
});

/** 사건을 시작한다. old = 이어하기 (js/save.js 의 loadFrom()), 없으면 새 판. 부르는 동안 화면은 까맣다 */
export async function play(old, save) {
  recast({ det: 'minsanghyeok', sunja: 'parkmallye' });
  if (old) await begin(old, save); else await intro(() => begin(null, save));                                  // 새 판이면 1장의 첫 대화까지 건너뛸 수 있다
  if (store.state.ending) return;
  playing = true;
}
async function begin(old, save) {
  saveNow = save; playAs('yeoreum'); preload();
  document.querySelector('#panel .flow').classList.add('hidden');
  if (old) { witness.resume(old.state); store.seen = new Set(old.seen); }
  else { await say(lines(await witness.scene('opening'))); store.seen.clear(); await witness.newGame(); }
  const s = store.state; seat(s.chapter);
  if (s.ending) { bgm('lullaby'); await lookBack(witness.lookback); finale(s.ending); $('#black').classList.add('hidden'); return; }
  const spot = old?.spot && PLACES[old.spot.place] ? old.spot : { place: 'ward', ...BED };
  await start(spot); await fadeOut(0); $('#black').classList.add('hidden'); hud.classList.remove('hidden'); hud.querySelector('.hud-right').prepend($('#agents')); showLives(); tune(); await fadeIn();
  if (!old) { store.busy = true; view().face('det'); await tell('ch1'); }
}
/** 걸어 다닐 수 있는 때인가 */
export { free };
