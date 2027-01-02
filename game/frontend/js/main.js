// 전체 흐름: 메인 화면(이어하기 · 새로 시작 · 환경설정 · 끝내기) → 사건 고르기 → 그 사건의 첫 화면 → 오프닝 전화 → 도착 → 사무실 수사 → 부검 전화(반전 1) → 1일차 끝
import { tr } from './i18n.js';
import { ai, api, askAi, bus, store } from './api.js';
import { unlock, sfx, bgm, stopBgm } from './audio.js';
import { view, prepare, start, rest, enterInterro, leaveInterro } from './stage.js';
import { answer, playAs, say, press, intro, skipped, tale, talk, chatExtra, isOpen as dialogOpen, closeDialog, inTalk, deferEvent, NPCS } from './ui/dialog.js';
import { PLACES } from './places.js';
import { notebook } from './ui/notebook.js';
import { laptop } from './ui/laptop.js';
import { panel, AI_SAID } from './ui/panel.js';
import { toast, tellClues, shake, fadeOut, fadeIn } from './ui/fx.js';
import { leaveWord, showHud } from './ui/hud.js';
import { choose, dayEnd } from './ui/night.js';
import { chosen, lapse, showLives } from './ui/lives.js';
import * as days from './days.js';
import { homeScreen, homeSound, closeHome, settled } from './ui/home.js';
import { titleScreen, stopTitle } from './ui/title.js';
import { chooseCase, closeCases } from './ui/cases.js';
import { titleMenu } from './ui/plot.js';
import { openNews, closeNews } from './ui/news.js';
import { pause, goHome, quit } from './ui/pause.js';
import * as mood from './mood.js';
import { cutOff, dayOf, loadFrom, putAside, resume, saveTo, slots } from './save.js';
import { pickSlot, slotsOpen } from './ui/slots.js';
import { openOptions, optionsOpen } from './ui/options.js';
import { logOpen } from './ui/log.js';
import { hangUp, ringing } from './ui/call.js';
import { watchLost } from './nudge.js';
import { afterTalk } from './visit.js';
import * as witness from './witness/main.js';
import { VILLAGE_START, edgeLine } from './village/places.js';
import { witnessTitle, closeWitnessTitle } from './witness/title.js';
import { villageTitle, closeVillageTitle } from './village/title.js';
import './ui/desk.js';
import './ui/pad.js';
import './ui/upright.js';

const $ = (s) => document.querySelector(s);
const show = (s) => $(s).classList.remove('hidden');
const hide = (s) => $(s).classList.add('hidden');
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

// ------------------------------------------------------------------ HUD
bus.addEventListener('state', ({ detail: s }) => {
  showHud(s); $('#hud .lead').textContent = s.lead ?? '';
  if (notebook.isOpen()) notebook.render();
  mood.onState(s);
});
document.querySelectorAll('[data-open]').forEach((b) => b.addEventListener('click', () => {
  if (dialogOpen() && !inTalk()) return;
  ({ notebook, laptop, panel })[b.dataset.open].toggle();
}));

/** 다른 화면을 띄워도 되는 때인가. 대화나 심문 중에는 되고, 컷신이나 화면이 바뀌는 동안에는 안 된다 */
const calm = () => !$('#dialog').classList.contains('asked') && (guest ? witness.calm() : ['play', 'night'].includes(phase)) && !document.querySelector('.modal:not(.hidden)') && !$('#lids').className && $('#black').classList.contains('hidden');
/** 저장해도 되는 때인가. 이야기가 나오거나 심문하는 중에도 된다. 다시 켜면 마지막으로 고른 자리부터 이어진다 (backend 의 s.at) */
const canSave = () => calm() || (!!store.state && !store.over && (guest ? witness.calm() : ['play', 'night', 'cutscene'].includes(phase)) && !document.querySelector('.modal:not(.hidden), #seal, #phone') && !$('#lids').className);
const keepBtn = $('#keep'); keepBtn.onclick = () => saveNow(); if (!/Mac/.test(navigator.platform)) keepBtn.querySelector('kbd').textContent = 'Ctrl+S';
setInterval(() => keepBtn.classList.toggle('hidden', !(['night', 'cutscene'].includes(phase) && canSave())), 250);
watchLost({ walking: () => (guest ? witness.calm() : phase === 'play'), calm: () => calm() && !store.busy && !interacting && !leaving && !dialogOpen(), ask: () => (guest ? witness.nudge() : api.nudge()) });
let saving = false;
/** 저장 칸을 골라 저장한다. 게임 중 메뉴에서 불렀으면 끝나고 메뉴로 돌아간다 */
async function saveNow() {
  if (!store.state || saving || slotsOpen() || optionsOpen() || logOpen()) return;
  if (!pause.isOpen() && !(phase === 'end' && !$('#lids').className) && !canSave()) { sfx.deny(); toast(tr('save.not_now'), 'warn'); return; }
  saving = true;
  try { const n = await pickSlot({ saving: true }); if (n) { await saveTo(n); sfx.clue(); toast(tr('save.done', n), 'save'); } }
  catch { sfx.deny(); toast(tr('save.fail'), 'warn'); } finally { saving = false; }
}
/** 게임 중 메뉴 */
function openMenu() { if (canSave()) pause.open(saveNow); }
$('[data-menu]').addEventListener('click', openMenu);

// AI 가 꺼져 있거나 끊겼으면 메인 화면에서부터 알린다
const aiNote = () => { $('#home .ai-note').textContent = AI_SAID[ai.state] ?? ''; }; bus.addEventListener('ai', aiNote);

// 꼭 되어야 하는 부름이 서버를 기다리는 동안 (js/api.js 의 insist)
bus.addEventListener('offline', () => toast(tr('net.offline'), 'warn'));

// ------------------------------------------------------------------ 입력
let guest = null;                 // 다른 사건을 하는 중이면 그 사건의 자판 처리
document.addEventListener('keydown', (e) => {
  if ((e.metaKey || e.ctrlKey) && e.code === 'KeyS') { e.preventDefault(); if (!e.repeat) saveNow(); return; }
  if (store.over) { if ((e.code === 'Space' || e.key === 'Enter') && press()) e.preventDefault(); return; }      // 생명칸이 다 꺼졌다. 대사만 넘긴다
  if (guest) { guest(e); return; }
  const typingInInput = e.target.tagName === 'INPUT';
  if (e.key === 'Escape') {
    if (notebook.isOpen()) notebook.close();
    else if (laptop.isOpen()) laptop.close();
    else if (!e.repeat) openMenu();
    return;
  }
  if (typingInInput) return;
  if (e.code === 'Space' || e.key === 'Enter') {
    e.preventDefault();
    if (press()) return;
    const modalOpen = document.querySelector('.modal:not(.hidden)');
    if (!store.busy && !modalOpen && phase === 'play') interact();
    return;
  }
  if (phase !== 'play' || (dialogOpen() && !inTalk()) || pause.isOpen() || e.metaKey || e.ctrlKey) return;
  // 한글 입력 상태에서도 먹게 글자가 아니라 자판 자리(code)로 본다 (js/keys.js 와 같다)
  if (e.code === 'KeyN') { if (!laptop.isOpen()) notebook.toggle(); }
  if (e.code === 'KeyL' && store.state.case !== 'village') { if (!notebook.isOpen()) setTimeout(() => laptop.toggle()); }   // 한 박자 뒤에 연다. 바로 열면 누른 글자가 검색창에 찍힌다
  if (e.code === 'KeyP') panel.toggle();
});

bus.addEventListener('arrive', () => { if (!guest && phase === 'play' && !store.busy && !document.querySelector('.modal:not(.hidden)')) interact(); });   // 눌러서 걸어온 끝 (js/world.js)
bus.addEventListener('edge', async ({ detail }) => { if (guest || phase !== 'play' || store.busy || interacting) return; interacting = true; try { await say([{ who: '', text: edgeLine(detail) }]); } finally { interacting = false; } });   // 맵 끝 (js/village/places.js)
let phase = 'boot';
let interacting = false;

async function interact() {
  const scene = view();
  const t = scene?.target;
  if (!t || interacting) return;
  const obj = t.id === 'jiho' && scene.world?.id === 'server' ? 'server_door' : t.id;      // 서버실의 문지호: 정해진 대화라 물건처럼 조사한다
  interacting = true;
  try {
    const b = store.state.beat;
    if (b?.meet?.includes(t.id)) {                        // 말을 걸면 다음 장면이 시작된다
      scene.face(t.id); phase = 'cutscene'; await api.next(b.id, t.id); await goDays('world', true);
    } else if (t.kind === 'npc') {
      scene.face(t.id);
      const ev = await talk(t.id);
      if (ev) await handleEvent(ev); else comeOver(t.id);
    } else if (t.enter && await prepare(t.enter)) {      // 3D 를 못 여는 컴퓨터에서는 문 앞에서 얘기한다
      sfx.door(); await scene.travel(t.enter); toast(PLACES[t.enter].name, 'place');
    } else if (t.kind === 'extra' && obj === t.id) {
      scene.face(t.id);
      const ev = await chatExtra(t.id);
      if (ev) await handleEvent(ev); else if (store.state.case === 'village') comeOver(t.id);
    } else if (t.kind === 'exit' && PLACES[t.id]) {
      if (await days.shut(t.id)) return;
      await scene.travel(t.id);
      toast(PLACES[t.id].name, 'place');
    } else {
      store.busy = true;
      scene.face(t.id); if (t.kind !== 'exit') { scene.focus(t.id, obj === t.id ? 'look' : 'talk'); sfx.lean(); } else sfx.door();          // 마을의 문은 다른 장소가 아니라 장면으로 이어진다
      let r;
      try {
        [r] = await Promise.all([api.investigate(obj), wait(200)]);   // 글보다 카메라가 먼저 움직인다
      } catch (e) {
        store.busy = false; scene.release();
        sfx.deny();
        toast(e.message, 'warn');
        return;
      }
      if (r.clue) { sfx.clue(); notebook.snap(r.clue.id, t.id); }
      if (r.text) await say([{ who: r.name, text: r.text }], { keepOpen: !!r.after?.length }); else store.busy = false;
      if (r.after?.length) { await tale(r.after); closeDialog(); }
      if (r.clue) tellClues([r.clue]);
      if (r.event) await handleEvent(r.event);
    }
  } finally {
    interacting = false;
  }
  await wrapDay();
}

/** 얘기를 끝낸 뒤: 그 사람이 누구에게 알릴지, 누가 나에게 올지 스스로 정한다 */
const comeOver = (npc) => afterTalk(npc, { world: () => view()?.world, free: () => phase === 'play' && !store.busy && !interacting && !leaving && calm(), act: visited,
  move: api.move, take: api.takeMove, talk: (id, opening, mine) => (store.state.case === 'village' ? chatExtra(id, { opening, mine }) : talk(id, { opening })) });

/** 누가 먼저 찾아온 동안에는 다른 것을 못 하고, 얘기가 끝나면 내가 말을 건 것과 똑같이 이어진다 */
async function visited(run) {
  interacting = true;
  try { const ev = await run(); if (ev) await handleEvent(ev); } finally { interacting = false; }
  await wrapDay();
}

/** 2일차부터 결말까지는 js/days.js 가 끌고 간다. from: 지금 보이는 화면 */
async function goDays(from, met = false) {
  showLives();
  days.from(from, null, met);
  await days.follow({
    busy() { phase = 'cutscene'; mood.suspend(true); hide('#hud'); hide('#prompt'); },
    play() { phase = 'play'; showLives(); mood.suspend(false); mood.dayBgm(); },
    night, home: goHome, save: saveNow,
    ended() { phase = 'end'; },
  });
}
let leaving = false;
$('[data-back]').addEventListener('click', async () => {
  if (leaving || interacting || store.busy || phase !== 'play' || !store.state.leave || !calm()) return;
  leaving = true;
  const b = store.state.beat;
  try {
    const r = await days.goBack(leaveWord(store.state), () => (b ? api.next(b.id) : api.endDay()), api.hint, store.state.enough === '' && store.state.case !== 'village' ? '' : undefined);
    if (r && b) { phase = 'cutscene'; await goDays('world'); } else if (r?.event) await handleEvent(r.event);
  } catch (e) { sfx.deny(); toast(e.message, 'warn'); } finally { leaving = false; }
});

/** 상장 전야와 마을: 꼭 볼 것을 다 봤으면 한 번 묻는다. 더 볼 것이 하나도 없으면 묻지 않고 돌아간다. 그 전에는 아무 말도 안 한다 */
let offered = '';
async function wrapDay() {
  const s = store.state; if (leaving || store.busy || phase !== 'play' || !s?.enough || !s.leave || s.interro || !calm()) return;
  const b = s.beat; const town = s.case === 'village'; const all = s.enough !== 'ready'; const key = `${s.sid}:${b?.id ?? 'day1'}`; if (!all && offered === key) return;
  leaving = true; offered = key; const go = () => (b ? api.next(b.id) : api.endDay());
  try {
    let r;
    if (all) { if (s.enough !== 'go') await say([{ who: town ? '' : tr('me'), text: tr(town ? 'day.town_done' : 'day.all_done') }]); r = await go(); } else r = await days.goBack(leaveWord(s), go, api.hint, tr(town ? 'day.town_now' : 'day.back_now'));
    if (r && b) { phase = 'cutscene'; await goDays('world'); } else if (r?.event) await handleEvent(r.event);
  } catch (e) { sfx.deny(); toast(e.message, 'warn'); } finally { leaving = false; }
}

async function handleEvent(ev) {
  if (ev.type === 'scene') { phase = 'cutscene'; await goDays('world'); return; }
  if (ev.type === 'talk') { const next = await chatExtra(ev.npc); if (next) await handleEvent(next); return; }
  if (ev.type === 'beat') { phase = 'cutscene'; await api.next(store.state.beat.id); await goDays('world'); return; }
  if (ev.type !== 'autopsy') return;
  phase = 'cutscene'; showLives();
  mood.suspend(true);
  hide('#prompt'); hide('#hud');
  await wait(600);
  stopBgm();
  await fadeOut();
  show('#black');
  rest();
  $('#lids').className = '';
  await wait(500);
  await phoneCall(await getScene('autopsy'), 'autopsy');
  sfx.heart();
  shake();
  tellClues(store.state.clues);   // 부검에서 새로 나온 것 전부
  await wait(800);
  sfx.heart();
  await wait(1400);
  await evening();
}

/** 심문 → 하루 끝 */
async function evening() {
  await night();
  await fadeOut();
  endOfDay();
  await wait(400);
  await fadeIn();
}

// ------------------------------------------------------------------ 밤: 하루 한 번 심문
const SUSPECTS = ['sua', 'boss', 'sunja'];

const pickSuspect = (ids) => choose({ cls: 'interro-pick', title: tr('night.title'), lead: tr('night.lead'), people: ids.map((id) => ({ id, ...NPCS[id] })), skip: tr('night.skip') });

async function night(ids = SUSPECTS) {
  const going = store.state.interro;   // 심문하다가 껐으면 그 사람부터 이어서
  if (!going && !store.state.can_interrogate) return;
  phase = 'night'; showLives();
  const npc = going?.npc ?? await pickSuspect(ids);
  if (!npc) return;
  if (!going) await api.interrogate(npc);
  tellClues(store.state.clues);   // 대화 중에 낮이 끝났으면 부검 증거가 여기서 들어온다
  await fadeOut();
  await enterInterro(npc);
  hide('#black');
  hide('#prompt');
  hide('#hud');
  bgm('interro');
  await fadeIn();
  await say([{ who: tr('me'), text: tr('night.start', NPCS[npc].name), portrait: null }]);
  await talk(npc, { room: 'interrogation' });
  await api.interrogateEnd();
  stopBgm();
  await fadeOut();
  await leaveInterro();
  show('#black');
  rest();
  $('#lids').className = '';
}

function endOfDay() {
  phase = 'end';
  hide('#hud');
  const s = store.state;
  const more = s.has_next;       // 다음 날이 있으면 이어 간다. 없으면 여기서 끝이다
  let gone = false;              // 어두워지는 동안 또 눌러도 한 번만
  const tomorrow = async () => { if (gone) return; gone = true; stopBgm(0.6); await fadeOut(); await api.next(); shut(); show('#black'); $('#lids').className = ''; await goDays('dark'); };
  const shut = dayEnd({ title: tr('day.end'), sum: [['pin', tr('sum.clues', s.clues.length)], ['quill', tr('sum.said', s.testimonies.length)]], remark: more && api.remark().then((r) => r.text), acts: [...(more ? [[tr('day.go'), tomorrow], [tr('pause.save'), saveNow]] : []), [tr('go.home'), goHome]] });
  bgm('lullaby');
}

// ------------------------------------------------------------------ 시작
const scenes = {};
['opening', 'arrival', 'autopsy'].forEach((n) => api.scene(n).then((l) => { scenes[n] = l; }));
const getScene = async (n) => scenes[n] || (scenes[n] = await api.scene(n));

/** 벨이 울리다가 '철컥' 받는다. 첫 줄(벨소리 대사)은 울리는 동안 띄운다. */
/** 대본을 읽다가 ask 가 달린 줄에서는 플레이어가 답을 고른다. 맞는지는 서버가 본다. 틀리면 왜 아닌지 듣고 다시 고른다. 형사가 대신 풀지 않는다 */
async function recite(lines, scene) {
  const at = lines.findIndex((l) => l.ask); if (at < 0) { await say(lines); return; }
  const { who, text, ask, n } = lines[at]; await say(lines.slice(0, at), { keepOpen: true });
  for (let ok = false; !ok;) {
    const k = await answer({ id: who || null, name: who, text, options: ask.map((o, i) => ({ id: String(i), text: o.text })), stay: true });
    if (k === null) continue;
    const r = await api.quiz(scene, n, +k); ok = r.ok; if (!ok) sfx.deny(); await say(r.lines.map((l) => ({ ...l, portrait: null })), { keepOpen: true }); await lapse();
  }
  await recite(lines.slice(at + 1), scene);
}
async function phoneCall(lines, scene = '') {
  const [ringLine, ...rest] = lines;   // 효과음은 scenes.json 각 줄의 sfx
  const pick = ringing();
  await say([{ ...ringLine, portrait: null }], { keepOpen: true });
  if (skipped()) { await pick(); hangUp(); await say(rest); return; }        // 도입부를 건너뛰는 중이면 받는 소리도 없이 지난 대화에만 남긴다
  await pick();
  sfx.lineOn();
  await wait(300);
  await recite(rest.map((l, i) => ({ ...l, portrait: null, n: i + 1 })), scene);
  sfx.lineOff(); hangUp();
}

async function opening() {
  show('#black');
  await phoneCall(await getScene('opening'));
  await wait(500);
}

/** 고른 사건의 첫 화면. 시작하면 true, 다른 사건을 고르러 가면 false */
async function caseTitle(id) {
  stopBgm(0.6);
  if (id === 'village') { if (await titleMenu(id, 'vtitle', tr('title.arrive'), villageTitle)) return true; closeVillageTitle(); return false; }
  if (id === 'witness') { if (await titleMenu(id, 'wtitle', tr('title.wake'), witnessTitle)) return true; closeWitnessTitle(); return false; }
  if (await titleMenu(id, 'title', tr('title.start'), titleScreen)) return true;
  stopTitle(); hide('#title'); return false;
}

/** 메인 화면과 사건 고르기. 저장된 판이 없으면 이어하기는 흐리게 나오고 못 고른다. {which: 고른 사건의 id, old: 이어할 판 (새 판이면 null)} */
async function menu() {
  const cut = cutOff(); const go = chosen() ?? (cut ? 0 : null); if (go !== null) try { const old = await loadFrom(go); show('#black'); return { which: old.case, old }; } catch { sfx.deny(); toast(tr('save.load_fail'), 'warn'); }      // 생명칸이 다 꺼져서 고른 데로, 또는 하던 중에 창이 새로 열려서 그 자리로
  let full; let count; let auto = []; let old = null; let pick = null; let at = null;
  while (!pick) {
    ({ slots: full, count } = await slots()); auto = full.filter((d) => d.n <= 0); const top = auto[0] ?? full[0];              // 칸을 지우고 돌아왔을 수 있으니 매번 다시 읽는다
    pick = await homeScreen([{ id: 'load', label: tr('home.load'), note: top ? dayOf(top) : tr('home.none'), off: !top }, { id: 'new', label: tr('home.new') }, { id: 'options', label: tr('options.title') }, { id: 'quit', label: tr('go.quit'), ask: tr('home.quit_ask') }], at);
    at = pick;
    if (pick === 'options') { await openOptions(); pick = null; continue; }
    if (pick === 'quit') { await quit(); await new Promise(() => {}); }   // 꺼진 화면에서 다시 켜면 처음부터 새로 연다
    if (pick === 'load') {                                                                              // 직접 저장한 칸이 있으면 고르고, 자동 저장뿐이면 바로 이어 한다
      const n = full.length > 1 ? await pickSlot() : top.n;
      if (n === null) { pick = null; continue; }
      try { old = await loadFrom(n); pick = old.case; break; } catch { sfx.deny(); toast(tr('save.load_fail'), 'warn'); pick = null; continue; }
    }
    const free = Array.from({ length: count }, (_, i) => i + 1).find((n) => !full.some((d) => d.n === n)) ?? null;
    do {
      closeHome(); bgm('maze'); const got = await chooseCase({ saves: Object.fromEntries(auto.map((d) => [d.case, d])), free }); closeCases(); pick = got?.id ?? null;                 // 뒤로 가면 null: 다시 메인 화면
      if (got?.old) { try { old = await loadFrom(got.old.n); break; } catch { sfx.deny(); toast(tr('save.load_fail'), 'warn'); pick = null; } }
    } while (pick && !(await caseTitle(pick)));
    const was = pick && !old && auto.find((d) => d.case === pick);                                    // 처음부터 다시: 하던 판은 빈 저장 칸에 남긴다
    if (was && !was.kept && free) try { await putAside(free, was); } catch { sfx.deny(); toast(tr('save.slots_fail'), 'warn'); stopTitle(); hide('#title'); closeWitnessTitle(); closeVillageTitle(); pick = null; }
  }
  stopBgm(1.5);
  await fadeOut(400);
  show('#black');
  stopTitle(); hide('#title'); closeWitnessTitle(); closeVillageTitle(); closeHome();
  $('#lids').className = '';
  return { which: pick, old };
}

async function arrival() {
  const lines = await getScene('arrival');
  for (const [i, l] of lines.entries()) {
    if (!skipped() && AT[i]) view()?.focus?.(AT[i], AT[i] === 'body' ? 'look' : 'talk');
    await say([{ ...l, portrait: l.portrait ?? null }], { keepOpen: true });
  }
  closeDialog();
}
const AT = ['body', 'boss', null, 'boss', 'sunja', null, 'sua', 'me'];      // 줄마다 카메라가 보는 곳. null 이면 말하는 사람 (dialog.js 의 look)

/** 다음 날 아침 뉴스. 보는 동안 12층을 열어 두고, 뉴스가 꺼지면 그대로 현장이 보인다 */
async function morning() {
  const open = start(); const lines = await getScene('news');
  if (!skipped()) await openNews();
  await say(lines.map((l) => ({ ...l, portrait: null })));
  await open; hide('#black'); await closeNews();
}

/** 브라우저는 처음 누르기 전까지 소리를 막는다. 어디든 처음 누르는 순간 켠다 */
function firstTouch() {
  const on = () => { ['keydown', 'pointerdown'].forEach((t) => document.removeEventListener(t, on, true)); unlock(); homeSound(); };
  ['keydown', 'pointerdown'].forEach((t) => document.addEventListener(t, on, true));
}

async function main() {
  firstTouch(); askAi();
  laptop.setEventHandler((ev) => (inTalk() ? deferEvent(ev) : handleEvent(ev)));
  const pick = menu();              // 켜자마자 메인 화면
  settled.then(() => prepare());    // 로고 화면이 버벅이지 않게 끝난 다음, 메뉴를 보는 동안 3D 사무실을 만들어 둔다
  const { which, old } = await pick;
  if (which === 'witness') { guest = witness.key; await witness.play(old, saveNow); return; }
  if (which === 'village') { await villageCase(old); return; }
  if (old) { await goOn(old); return; }
  await intro(async () => {
    await opening();
    await api.newGame(); store.seen.clear(); tellClues(store.state.clues, true);
    await morning();
    await arrival();
  });
  toWork();
}

/** 「수상한 마을」. 처음부터 끝까지 정해진 토막이라 js/days.js 가 다 끌고 간다 */
async function villageCase(old) {
  playAs('sodam');
  if (old) resume(old); else { await api.newGame('village'); store.seen.clear(); }
  tellClues(store.state.clues, true); phase = 'cutscene'; mood.suspend(true);
  await start(old?.spot?.place?.startsWith('village') ? old.spot : VILLAGE_START); rest();
  if (old) days.from('dark', store.state.beat.id);
  await goDays('dark');
}

/** 저장된 판을 이어서. 낮이면 서 있던 자리에서, 밤이면 부검 전화나 하던 심문부터 */
async function goOn(old) {
  resume(old); tellClues(store.state.clues, true);
  await start(old.spot);
  if (store.state.phase === 'day' && !store.state.beat) { await wake(); return; }
  phase = 'cutscene'; mood.suspend(true); rest();
  if (store.state.beat) { await goDays('dark'); return; }
  if (store.state.can_interrogate) await handleEvent({ type: 'autopsy' }); else await evening();
}

/** 검은 화면이 밝아지고 수사를 시작한다 */
async function wake() {
  await fadeOut(0);               // 이미 까만 화면이다. 덮어 두고 치운다
  hide('#black');
  show('#hud');
  await fadeIn();               // 천천히 밝아지며 현장이 보인다
  toWork();
}
/** 여기서부터 직접 걷는다 */
function toWork() {
  show('#hud');
  phase = 'play'; showLives();
  mood.dayBgm();
}

main();
