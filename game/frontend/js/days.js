// 1일차 밤 다음부터 결말까지. 무엇이 나오고 무엇이 맞는지는 전부 서버가 정하고(backend/app/days.py), 여기는 지금 토막을 보여 주기만 한다.
// 장면(scene) · 돌아다니는 낮(free) · 고르는 심문(night) · 지목(final) · 하루 마감(close) · 끝 화면(end)
import { tr } from './i18n.js';
import { api, store } from './api.js';
import { bgm, sfx, stopBgm } from './audio.js';
import { enterInterro, leaveInterro, reopen, rest, view } from './stage.js';
import { answer, closeDialog, say, tale } from './ui/dialog.js';
import { closeUp } from './ui/closeup.js';
import { fadeOut, fadeIn } from './ui/fx.js';
import { choose, dayEnd } from './ui/night.js';
import { lookBack } from './ui/lookback.js';
import { lapse } from './ui/lives.js';
import { notebook } from './ui/notebook.js';
import { records } from './ui/records.js';
import { offer } from './ui/offer.js';
import { seal } from './ui/seal.js';
import { laptop } from './ui/laptop.js';
import { chatExtra, noRisers, write } from './ui/dialog.js';
import { dress } from './village/places.js';
import { openBag } from './village/bag.js';
import { gossip } from './village/gossip.js';
import { hanging, hung, scenery } from './village/show.js';
import { pointAt } from './village/room.js';
import { tellClues } from './ui/fx.js';
import { hear } from './village/sound.js';
import './village/jobs.js';

const $ = (s) => document.querySelector(s);
const now = () => store.state.beat;
let where = 'dark';              // 지금 화면: dark 까만 화면 · room 심문실 · world 걸어 다니는 장소
/** 까만 화면이나 걷는 화면에서 이야기를 넘겨받을 때, 지금 무엇이 보이는지 알려 준다 */
export const from = (what, beat = null, met = false) => { where = what; spoke = met; if (beat) last = beat; };
let spoke = false;               // 방금 말을 걸어서 시작하는 장면. 서 있는 자리 그대로 이어진다
let last = null;                 // 마지막으로 돌아다닌 토막. 문에 들어갔다 나오면 있던 자리에 선다

/** 화면을 바꾼다. 까매진 사이에 갈아 끼우고, 다 되면 밝힌다. free = 돌아다니는 낮이라 사람과 물건을 새로 세운다. pic = 까만 화면에 걸 그림 */
async function move(b, free = false, pic = '') {
  sfx.still(); const own = hear(b);
  if (!free && b.place === 'village_day' && view()?.world?.id === 'village_eve') b = { ...b, place: 'village_eve', seats: null };      // 저녁에 다시 들여다본 뒷마당은 저녁 빛이고, 낮 사람들은 들어갔다
  if (spoke) {
    spoke = false; const v = view();
    if (!free && v?.world?.id === b.place) { v.tight = !!b.tight; if (b.face) v.world.face(b.face); if (b.focus) v.focus(b.focus); return; }
  }
  const to = free ? 'world' : !b.place ? 'dark' : b.place === 'interro' ? 'room' : 'world';
  if (to === where && ((to === 'dark' && pic === hung) || (to === 'world' && !free && !b.seats && !b.face && !b.me && view()?.world?.id === b.place))) return;
  await fadeOut(); $('#dialog').classList.toggle('interro', to === 'room');
  if (where === 'room') await leaveInterro();
  if (to !== 'world') for (const id of ['#prompt', '#aim']) $(id)?.classList.add('hidden');      // 걷던 화면의 안내 글과 사람을 감싸던 모서리가 남지 않게
  if (to === 'dark') {
    $('#black').classList.remove('hidden'); if (where !== 'dark') rest(); if (!own) stopBgm(); where = to; scenery(pic); await hanging(pic);
    if (pic) await fadeIn(); else $('#lids').className = ''; return;
  }
  if (to === 'room') { await enterInterro(b.with, b.desk); bgm('interro'); }
  else {
    const w = view()?.world; const place = !free ? b.place : b.places && !b.places.includes(w?.id) ? b.places[0] : w?.id ?? 'office';
    if (dress(b)) await reopen(place, b.me && (!free || last !== b.id) ? { x: b.me[0], y: b.me[1], row: b.me[2] ? 'side' : 'down', flip: b.me[2] === 'left' } : w && { x: w.me.x, y: w.me.y, row: w.me.row, flip: w.me.flip });
    else await reopen(place, b.me ? { x: b.me[0], y: b.me[1], row: 'side', flip: false } : w?.id === place ? { x: w.me.x, y: w.me.y, row: w.me.row, flip: w.me.flip } : null);
  }
  $('#black').classList.add('hidden'); where = to; scenery(''); if (free) last = b.id; if (b.walk) view()?.world?.roam.guide(b.walk.id, b.walk.to);
  if (view()) view().tight = !!b.tight;
  if (b.face) view()?.world?.face(b.face);             // 누구와 마주 보고 시작하나
  if (b.focus) view()?.focus(b.focus);                 // 무엇에 다가가서 시작하나
  $('#hud').classList.toggle('hidden', !free);
  await fadeIn();
}

const tell = (lines) => tale(lines, where);

/** 장면 하나를 끝까지. 답은 서버가 본다. 틀리면 왜 아닌지 듣고 다시 고른다 */
async function scene(b, first) {
  for (;;) {
    const { lines, ask, pic } = first ?? await api.beat(); first = null; if (where === 'dark') scenery(pic ?? '');
    await tell(lines);
    if (!ask) break;
    if (ask.gossip) { await gossip(ask); continue; }
    if ('pic' in ask) scenery(ask.pic);
    if ('write' in ask) { const r = await api.answer(ask.at, await write({ id: ask.id === 'me' ? 'sodam' : ask.id, name: ask.who, face: ask.face, text: ask.text, label: ask.write, max: ask.max, wait: ask.wait, rise: ask.rise, book: (ask.rise || ask.book) && (() => leafThrough(ask.book)) })); if (r.ok === false) { sfx.deny(); await tell(r.lines); } continue; }
    if (ask.look) { await look({ ...ask, beat: b.id }); if (now().id !== b.id) { closeDialog(); return; } continue; }      // 고른 것이 곁길로 데려갔다
    for (let ok = false; !ok;) {
      const name = ask.id === 'me' ? tr('me') : ask.id === 'senior' ? tr('who.senior') : ask.who; const face = where !== 'room' && !['me', 'senior'].includes(ask.id) ? ask.id : null;
      const said = ask.slip ? [{ id: 'slip', text: `"${ask.slip}"` }] : [];      // 직접 물어서 들은 말실수를 짚는다
      if (ask.bare) closeDialog();
      let pick = ask.bare ? await pointAt(ask.options, ask.text) : await answer({ id: face, name, text: ask.text, face: ask.face, options: ask.pick ? [...said, { id: 'book', text: tr('day.pick') }] : [...said, ...ask.options, ...(ask.book ? [{ id: 'note', text: tr('keys.book') }] : [])], stay: true });
      if (pick === null) continue;
      if (pick === 'note') { await leafThrough(); continue; }
      if (ask.pick && pick !== 'slip') { pick = await evidence(); if (!pick) continue; }
      const r = await api.answer(ask.at, pick); ok = r.ok;
      if (r.slip) delete ask.slip; if (!ok) { if (!r.slip) sfx.deny(); await tell(r.lines); await lapse(); }
    }
  }
  noRisers();
  if (store.state.case === 'village') tellClues(store.state.clues);      // 글 없이 얻은 단서도 있다
  closeDialog();
}

/** 몇 개든 볼 수 있는 것 가운데 하나씩. 다 봤거나 나가는 것을 고르면 끝난다. 끝났는지는 서버가 안다 */
async function look(ask) {
  if (ask.bag) {
    closeDialog(); store.busy = true;
    try { await openBag(ask, (id) => api.answer(ask.at, id)); } finally { store.busy = false; }
    return;
  }
  for (let ok = false; !ok;) {
    const name = ask.id === 'me' ? tr('me') : ask.who;
    if (ask.look.some((o) => o.box)) closeDialog();
    const id = ask.look.some((o) => o.box) ? await pointAt(ask.look.map((o) => ({ ...o, text: o.text === '@out' ? tr('village.out') : o.text }))) : await answer({ id: ask.id === 'me' ? 'sodam' : ask.id, name, face: ask.face, text: ask.text, options: ask.look.map((o) => ({ id: o.id, text: o.text === '@out' ? tr('village.out') : o.text, heard: o.seen })), stay: true });
    if (id === null) continue; const o = ask.look.find((v) => v.id === id);
    if (o.talk) { closeDialog(); await api.answer(ask.at, id); await chatExtra(o.talk); return; }      // 얘기하는 동안 볼 것이 늘었을 수 있다. 다시 받아 온다
    const r = await api.answer(ask.at, id); ok = r.ok; o.seen = true; await tell(r.lines); if (r.state && now().id !== ask.beat) return;
  }
}

/** 고르다 말고 수첩을 본다. 덮으면 돌아온다 */
async function leafThrough(tab) { notebook.open(); if (tab === 'folk') records.show(tab); while (notebook.isOpen()) await new Promise((r) => { setTimeout(r, 80); }); }

/** 수첩에서 증거 하나. 안 고르고 닫으면 null */
async function evidence() {
  const got = await offer('jaekyung', 'clue'); if (!got) return null;
  const c = store.state.clues.find((v) => v.id === got.clue); closeUp(notebook.picture(c.id), c.name, { ms: 1100, away: 'them' }); return c.id;
}

/** 봉투: 이름 하나와 칸 셋. 칸에 맞는지만 말하고, 이름이 맞는지는 아무도 말하지 않는다 */
async function envelope(b) {
  const senior = (text) => tell([{ id: 'senior', text }]); const nameOf = (id) => store.state.clues.find((c) => c.id === id)?.name ?? id;
  const ask = (text, options) => answer({ id: null, name: tr('who.senior'), text, options, stay: true, tools: true });
  while (now().id === b.id) {
    const f = now(); const who = f.suspects.find((p) => p.id === f.name);
    const pick = await answer({ id: null, name: '', text: f.text, stay: true, tools: true, options: [
      { id: 'name', text: tr('pick.name', who?.name ?? tr('pick.empty')) },
      ...f.slots.map((x) => ({ id: x.id, text: tr('pick.slot', x.label, x.clues.length ? (x.full ? x.clues.map(nameOf).join(', ') : tr('pick.more', x.clues.map(nameOf).join(', '))) : tr(x.count > 1 ? 'pick.two' : 'pick.empty')) })), { id: 'close', text: tr('pick.close') }] });
    if (pick === null) continue;
    if (pick === 'name') {
      closeDialog();
      const id = await choose({ cls: 'interro-pick', title: tr('pick.title'), lead: f.text, people: f.suspects.map((p) => ({ ...p, role: tr(`role.${p.id}`) })), skip: f.none, tools: [[tr('keys.book'), 'N', () => notebook.open()], [tr('keys.laptop'), 'L', () => laptop.open()]] });
      const r = await api.final({ do: 'name', name: id }); if (r.line) await tell([{ id: null, text: r.line }]); if (r.done) await senior(r.done);
      if (id) continue;                               // 아무도 안 골랐으면 빈 봉투를 닫을지 바로 묻는다
    } else if (pick !== 'close') {
      const x = f.slots.find((v) => v.id === pick); if (x.full) { await tell([{ id: null, text: tr('pick.full') }]); continue; }
      const clue = await evidence(); if (clue) { const r = await api.final({ do: 'put', slot: x.id, clue }); if (!r.ok) sfx.deny(); if (r.line) await senior(r.line); if (r.done) await senior(r.done); }      // 안 맞는 증거는 안 들어간다. 그러니 뺄 것도 없다
      continue;
    }
    const g = now(); const gap = g.name && !g.slots.every((x) => x.full); const sure = await ask(g.closing, [...(gap && g.back ? [{ id: 'back', text: tr('pick.back') }] : []), { id: 'close', text: tr(gap ? 'pick.anyway' : 'pick.yes') }, { id: 'again', text: tr('pick.again') }]);
    if (sure === 'close') { closeDialog(); await seal(!!g.name || g.slots.some((x) => x.clues.length)); }
    if (sure === 'close' || sure === 'back') await api.final({ do: sure });
  }
  closeDialog();
}

/** 지금 토막부터 이어 간다. 돌아다니는 낮이 나오면 play() 를 부르고 끝난다. 할 일은 js/main.js 가 준다 */
export async function follow({ busy, play, night, home, ended, save }) {
  for (;;) {
    const b = now();
    if (b.kind === 'free') {
      if (b.due) { busy(); await api.next(b.id); continue; }
      await move(b, true); play(); return;
    }
    busy();
    if (b.kind === 'close') {      // 하루 마감: 그동안 인물끼리 만난다. 화면에는 누가 만났는지만 나온다
      await move(b); ended(); api.close().catch(() => {}); const s = store.state; let go = null; const on = new Promise((r) => { go = r; });
      const off = dayEnd({ title: b.title, sum: [...(s.clues.length ? [['pin', tr('sum.clues', s.clues.length)]] : []), ['quill', tr('sum.said', s.testimonies.length)]], remark: b.remark, met: b.met, acts: [[tr('day.go'), go], [tr('pause.save'), save], [tr('go.home'), home]] });
      await on; busy(); await fadeOut(); await api.next(b.id); off(); $('#lids').className = ''; where = 'dark'; continue;
    }
    if (b.kind === 'end') {
      const village = store.state.case === 'village'; await move({}); if (village) hear(b); await lookBack();
      const s = store.state; let gone = null; const redo = new Promise((r) => { gone = r; });
      const off = dayEnd({ title: b.title, sum: [['pin', tr('sum.clues', s.clues.length)], ['quill', tr('sum.said', s.testimonies.length)]], note: b.note ?? '', acts: [...(b.again ? [[tr(village ? 'village.redo' : 'day.redo'), gone]] : []), [tr('go.home'), home]] });
      if (!hear(b)) bgm('lullaby'); if (!b.again) return;
      await redo; await api.rewind(); off(); stopBgm(); where = 'dark'; continue;
    }
    const first = b.kind === 'scene' ? await api.beat() : null;      // 무슨 그림이 걸릴지 먼저 알아야 어두운 사이에 걸어 둔다
    await move(b, false, first?.pic ?? '');
    if (b.kind === 'final') { await envelope(b); continue; }
    if (b.kind === 'night') { await night(b.people); where = 'dark'; } else await scene(b, first);
    await api.next(b.id);
  }
}

/** 넘어가는 단추를 눌렀다. ask 로 한 번 묻고 (빈 말이면 안 묻고 바로), go 로 넘어가 본다. 덜 했으면 서버가 막는다 (backend 의 must): 주인공이 한마디 하고, 힌트를 볼지 고른다.
 *  무엇이 남았는지는 힌트를 골랐을 때만, 하나씩 나온다. label = 넘어가는 말. 돌려주는 것: 넘어갔으면 서버의 답, 아니면 null */
export async function goBack(label, go, hint, ask = tr('day.back_ask')) {
  const pick = (text, options) => answer({ id: null, name: '', text, options: [...options, { id: 'no', text: tr('day.stay') }], stay: true, still: true });      // 묻는 말, 막는 말, 힌트가 모두 같은 자리에 뜬다
  if (ask && await pick(ask, [{ id: 'yes', text: label }]) !== 'yes') { closeDialog(); return null; }
  try { const r = await go(); closeDialog(); return r; } catch (e) {
    if (e.code !== 'stuck') { closeDialog(); throw e; }
    if (await pick(e.message, [{ id: 'hint', text: tr('day.hint') }]) === 'hint') { const { text } = await hint(); if (text) await pick(text, []); }
    closeDialog(); return null;
  }
}

/** 지금은 못 가는 곳이면 까닭을 말하고 true */
export async function shut(place) {
  const b = now(); if (!b?.places || b.places.includes(place)) return false;
  await say([{ who: '', text: b.closed ?? '…' }]); return true;
}
