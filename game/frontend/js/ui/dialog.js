// 대화창: 대본 대사 넘기기(say)와 NPC와의 대화(talk).
import { cut, tr } from '../i18n.js';
import { ai, api, bus, store } from '../api.js';
import { HOLD, sfx } from '../audio.js';
import { settings } from '../settings.js';
import { speakAs, voice } from '../voice.js';
import * as mood from '../mood.js';
import { toast, tellClues, clash } from './fx.js';
import { BUST, FACE, MUG, artOf } from '../busts.js';
import { panel } from './panel.js';
import { notebook } from './notebook.js';
import { offer } from './offer.js';
import { laptop } from './laptop.js';
import { closeUp } from './closeup.js';
import { leaf, scenery } from '../village/show.js';
import { view } from '../stage.js';
import { fatal, lapse } from './lives.js';
import { ico, menu, peek, pick as aim } from './kit.js';
import { note } from './log.js';
import { hangUp, lineTag, takeCall } from './call.js';
import { NPCS } from '../people.js';

export { NPCS };
let ME = 'det';         // '나'의 얼굴
/** 이 사건의 '나'. 사건을 시작할 때 한 번 부른다 */
export function playAs(id) { ME = id; speakAs(id); wear(); }
const idOf = (name) => (name === tr('me') ? 'me' : Object.keys(NPCS).find((id) => NPCS[id].name === name) ?? name);   // 대본의 이름 → 인물 id

const el = document.getElementById('dialog');
const $ = (s) => el.querySelector(s);
const portrait = $('.portrait');
const nameEl = $('.name');
const textEl = $('.text');
const nextEl = $('.next');
const talkEl = $('.talk');
const choicesEl = $('.choices');
const freeForm = $('.free');
const freeInput = $('.free input');
const leftEl = $('.left'); const trailEl = $('.trail');
const wear = () => $('.ask-open').style.setProperty('--me', `url(${new URL(`assets/spr_${ME}_fine.png`, document.baseURI)})`); wear();   // 내 말 앞에 선 내 얼굴

const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });

let advance = null;     // 대사 넘김 대기 중일 때의 resolve
let typing = null;      // 타자 중일 때 즉시 완성 함수

/** 얼굴: 대화창 전용 흉상 시트(표정 4칸, js/busts.js MUG)에서 한 칸. key = '<인물>_<표정>' */
function setPortrait(key) {
  const [who, ...rest] = (key || '').split('_');
  if (!key || !BUST[who]) { portrait.classList.add('hidden'); el.classList.remove('with-portrait'); portrait.dataset.who = ''; return; }
  const e = rest.join('_');
  const f = /^f\d$/.test(e) ? Number(e[1]) : (FACE[e] ?? 0);   // 'f2' 처럼 칸 번호로도
  if (portrait.dataset.who !== who) {          // 사람이 바뀔 때만 톡 튀어나온다
    portrait.dataset.who = who;
    portrait.style.setProperty('--bust', `url(${new URL(`assets/bust_${artOf(who)}_l.png`, document.baseURI)})`); portrait.style.setProperty('--bw', MUG[0]); portrait.style.setProperty('--bh', MUG[1]);
    portrait.style.animation = 'none'; void portrait.offsetWidth; portrait.style.animation = '';
  }
  portrait.style.setProperty('--f', f);
  portrait.classList.remove('hidden');
  el.classList.add('with-portrait');
}

/** 한 글자씩 찍는다. who 의 목소리와 face(표정)의 박자로 (js/voice.js). who 가 없으면 지문 */
function type(text, who = null, face = 'normal') {
  const say = voice(who, face); note(nameEl.textContent, text);          // 지난 대화에 남긴다 (js/ui/log.js)
  if (settings.get('textSpeed') >= 50) { textEl.textContent = text; say.speak(text, 0); return Promise.resolve(); }   // 글자 속도 '한 번에'
  return new Promise((resolve) => {
    let i = 0; let t = 0;
    const done = () => { clearTimeout(t); textEl.textContent = text; typing = null; resolve(); };
    const next = () => {
      textEl.textContent = text.slice(0, i + 1); say.speak(text, i);
      if (i + 1 >= text.length) { done(); return; }
      t = setTimeout(next, say.wait(text, i++));
    };
    textEl.textContent = ''; typing = done; t = setTimeout(next, 30);
  });
}

/** 카메라를 말하는 사람에게. 장면이 없거나(까만 화면) 그 자리에 없는 사람이면 가만히 있는다 */
function look(id) { view()?.focus?.(id, 'talk'); }

let struck = false;     // 모순 조명이 켜져 있나
/** 모순 연출. 도는 동안 대화창을 걷어서 얼굴만 보이게 한다 */
async function strike(id) {
  struck = true;
  try { await clash(id, () => el.classList.add('clash')); } finally { el.classList.remove('clash'); }
}
/** 모순 조명을 평소대로. 다음 질문을 하거나 대화가 끝날 때 */
function calm() { if (struck) view()?.light?.('normal'); struck = false; }

function waitAdvance() {
  nextEl.classList.remove('hidden');
  return new Promise((r) => { advance = () => { advance = null; nextEl.classList.add('hidden'); r(); }; });
}

/** 내가 치거나 고른 말은 이미 아는 말이다. 다 나오면 잠깐 뒤에 저절로 넘어간다. 그 사이에 눌러도 넘어간다 */
async function passBy(text) {
  await Promise.race([wait(400 + 20 * text.length), new Promise((r) => { advance = r; })]); advance = null;
}

/** 스페이스/엔터/클릭: 타자 중이면 완성, 대기 중이면 다음 줄. 처리했으면 true. */
export function press() {
  if (typing) { typing(); return true; }
  if (advance) { sfx.click(); advance(); return true; }
  return false;
}
$('.box').addEventListener('click', (e) => { if (!e.target.closest('.talk')) press(); });

export function isOpen() { return !el.classList.contains('hidden'); }

/** 빈칸에 옅게 깔리는 보기. 용의자는 사람마다 다르다. 말투만 알려 주고 답은 안 알려 준다 */
function open() { if (!isOpen()) { freeInput.value = ''; freeInput.placeholder = tr('talk.free'); } el.classList.remove('hidden'); store.busy = true; }
function close() {
  el.classList.add('hidden'); talkEl.classList.add('hidden'); lineTag(null); freeInput.blur();   // 닫히자마자 누른 N·L 이 글자로 새지 않게
  setPortrait(null); store.busy = false; trailEl.replaceChildren();
  view()?.release?.(); calm();             // 다가갔던 카메라와 조명은 대화창이 닫히면 늘 제자리로
}

/** 걸어 다니면서 엿듣는 한마디 {id, name, text}. 나는 멈추지 않고, 넘길 것도 없다. null 이면 걷는다 */
export function overhear(l) {
  typing?.(); el.classList.toggle('hidden', !l); if (!l) { setPortrait(null); return; }
  talkEl.classList.add('hidden'); nextEl.classList.add('hidden'); nameEl.textContent = l.name; lineTag(null); setPortrait(`${l.id}_normal`); type(l.text, l.id);
}

// ------------------------------------------------------------------ 도입부 건너뛰기
let skip = null;        // 도입부가 아니면 null, 도입부면 false, 건너뛰기를 눌렀으면 true
export const skipped = () => skip === true;
/** 도입부를 튼다. 도는 동안 오른쪽 위에 '건너뛰기'가 뜨고, 누르면 남은 대사는 안 보여 주고 지난 대화에만 적는다 */
export async function intro(work) {
  const b = document.createElement('button'); b.id = 'skip'; b.type = 'button'; b.className = 'btn'; b.innerHTML = `${tr('talk.skip')}<kbd>Esc</kbd>`;
  const go = () => { if (skip) return; skip = true; b.remove(); typing?.(); advance?.(); };
  const key = (e) => { if (e.key !== 'Escape') return; e.preventDefault(); e.stopImmediatePropagation(); if (!e.repeat && !skip) { sfx.click(); go(); } };
  skip = false; b.onclick = go; document.getElementById('stage').append(b); addEventListener('keydown', key, true);
  try { await work(); } finally { skip = null; b.remove(); removeEventListener('keydown', key, true); }
}

/** 대본 대사 여러 줄. lines: [{who, text, portrait?}] */
export async function say(lines, { keepOpen = false } = {}) {
  open();
  talkEl.classList.add('hidden');
  for (const l of lines) {
    if (skip) { note(l.who || '', l.text); continue; }
    nameEl.textContent = l.who || ''; lineTag(l.who === tr('who.senior') ? 'senior' : null);
    const face = l.portrait !== undefined ? l.portrait : l.who === tr('me') ? `${ME}_normal` : null; const id = l.id ?? (l.who && idOf(l.who));
    setPortrait(face); if (id) look(id);
    if (l.sfx) sfx[l.sfx]?.();
    await type(l.text, id, face?.split('_')[1]);
    if (skip) continue;
    await (l.picked ? passBy(l.text) : waitAdvance());      // 방금 내가 고른 말(picked)만 저절로 넘어가고, 나머지는 늘 플레이어가 넘긴다
  }
  if (!keepOpen) close();
}

/** 서버가 보낸 줄(backend/app/days.py)을 말한다. id 는 말하는 사람. 얻은 증거는 그 줄에서 바로 알린다.
 *  where: world 걷는 장소 · dark 까만 화면 · room 심문실 (초상화 대신 방 안의 얼굴이 표정을 바꾼다) */
export async function tale(lines, where = 'world') {
  for (const l of lines) {
    if (l.up) stoodUp(l.up); if ('pic' in l) scenery(l.pic);
    if (l.come) { el.classList.add('hush'); await view()?.world?.roam.gather(l.come); el.classList.remove('hush'); }      // 사람들이 걸어와 설 때까지 기다린다
    if (l.wait) { el.classList.add('hush'); await wait(l.wait); el.classList.remove('hush'); continue; }
    if (l.paper) { open(); el.classList.add('hush'); if (l.sfx) sfx[l.sfx]?.(); note('', l.text); const off = leaf(l.text); await waitAdvance(); off(); el.classList.remove('hush'); if (l.clue) { sfx.clue(); tellClues([l.clue, ...(l.more ?? [])]); } continue; }
    if (!l.text && !l.sfx) continue;
    if (l.clash) { talkEl.classList.add('hidden'); await strike(l.clash); } else if (l.id === 'me') calm();      // 거짓말이 깨지는 줄
    if (l.sfx === 'hangup') hangUp();
    if (l.sfx === 'pickup') { open(); el.classList.add('hush'); await takeCall(); el.classList.remove('hush'); }
    if (!l.text) { sfx[l.sfx]?.(); await wait(500); continue; }                    // 소리만 나는 줄 (전화 끊는 소리)
    const hold = HOLD[l.sfx]; if (hold) { sfx[l.sfx](); el.classList.add('hush'); await wait(hold); el.classList.remove('hush'); }
    const { id } = l; const man = id && id !== 'me' && id !== 'senior';
    if (where === 'room' && man) view()?.setEmotion?.(l.face ?? 'normal');
    const portrait = l.show ? `${l.show}_${l.face ?? 'normal'}` : man && where !== 'room' ? `${id}_${l.face ?? 'normal'}` : id === 'me' && (where === 'world' || ME === 'sodam') ? (l.face ? `${ME}_${l.face}` : undefined) : null;      // show: 지문인데 이 사람 얼굴을 띄워 둔다
    await say([{ who: id === 'me' ? tr('me') : id === 'senior' ? tr('who.senior') : l.who, id: man ? id : undefined, text: l.text, sfx: hold || l.sfx === 'pickup' ? undefined : l.sfx, portrait, picked: l.picked }], { keepOpen: true }); sfx.still();      // 넘기면 그 줄의 긴 소리(전화벨, 두드림)도 멈춘다
    if (l.clue) { sfx.clue(); tellClues([l.clue, ...(l.more ?? [])]); }
  }
}

// ------------------------------------------------------------------ 대화
let current = null;   // { npc, pendingEvent, resolve }

function setBusy(on) {
  if (on) trailEl.replaceChildren();
  el.classList.toggle('asked', on); el.classList.remove('thinking');   // 답을 기다리는 점(■■■)은 질문을 다 말한 뒤에 켠다 (ponder)
  talkEl.querySelectorAll('button, input').forEach((b) => { b.disabled = on; });
}

function refreshLeft() {
  if (current.room) {
    const left = store.state.interro?.left ?? 0;
    leftEl.textContent = left > 0 ? tr('talk.left5', left) : tr('talk.no_time');
    choicesEl.querySelectorAll('button').forEach((b) => { b.disabled = left <= 0; });
    freeInput.disabled = left <= 0;
    for (const b of [freeForm.querySelector('button'), $('.present'), $('.share')]) b.disabled = left <= 0;
    return;
  }
  leftEl.textContent = '';                                                          // 낮에는 얼마든지 묻는다
  for (const b of [...choicesEl.querySelectorAll('button'), freeInput, freeForm.querySelector('button'), $('.present'), $('.share')]) b.disabled = false;
}

/** AI 가 꺼져 있거나 끊겼으면 말하는 칸 아래에 그렇다고 적는다. 정해진 대답을 AI 의 대답으로 알지 않게 */
const aiEl = $('.ai');
function showAi() { aiEl.className = `ai ${ai.state}`; aiEl.textContent = { off: tr('panel.off'), lost: tr('panel.lost') }[ai.state] ?? ''; aiEl.title = ai.why ?? ''; }
bus.addEventListener('ai', showAi); showAi();

/** 직접 친 말에 답을 못 들었다. 친 말을 칸에 도로 넣어 Enter 한 번으로 다시 묻게 한다 */
function giveBack(text, npc, name) {
  sfx.deny(); toast(tr('talk.no_answer'), 'warn');
  nameEl.textContent = name; textEl.textContent = '…'; look(npc); freeInput.value = text;
}

function nearby(npc) {
  return view()?.nearbyOf?.(npc) ?? [];
}

/** 이어지는 대화 (backend/app/weave.py). 한 줄씩 넘기고, 고를 말이 나오면 골라서 send(번호) 로 이어 받는다. 마지막 답을 돌려준다.
 *  who = {id, name}, room = 심문실이면 그 장면. late: 뒤에 이어질 줄(after)이 있으면 수첩 알림은 그걸 다 들은 다음에 부른 쪽이 띄운다 */
async function trade(r, { id, name }, send, room = null, late = false) {
  for (;;) {
    let last = null;
    for (const l of r.weave) {
      if (last) await (last === r.weave[0] && last.who === 'me' ? passBy(last.text) : waitAdvance());      // 첫 줄이 내 말이면 방금 내가 고른 말이다
      const me = l.who === 'me'; const his = l.who === id; const face = typeof l.face === 'number' ? `f${l.face}` : l.face ?? 'normal'; last = l;
      talkEl.classList.add('hidden'); if (l.clash) await strike(id); else if (me) calm();
      nameEl.textContent = me ? tr('me') : his ? name : ''; setPortrait(me ? `${ME}_${l.face ?? 'think'}` : his && !room ? `${id}_${face}` : null); if (room && his) room.setEmotion(face);
      if (!struck) look(me ? 'me' : his ? id : null); await type(l.text, me ? 'me' : his ? id : null, me ? l.face ?? 'think' : face); if (!late || !r.after?.length) jot(l.noted);
    }
    if (last) await waitAdvance();                         // 마지막 말도 다 읽고 넘긴 다음에 메뉴가 뜬다
    if (last && !r.ask && last.who !== id) { nameEl.textContent = name; textEl.textContent = ''; setPortrait(room ? null : `${id}_normal`); look(id); }      // 내 말로 끝났으면 그 말이 메뉴 위에 남지 않게
    if (!r.ask) return r;
    for (let next = null; !next;) {
      const plain = el.classList.contains('plain'); el.classList.add('plain', 'answer', 'stay'); const got = await topicMenu(r.ask.map((text, i) => ({ id: String(i), label: text }))); el.classList.remove('answer', 'stay'); el.classList.toggle('plain', plain);
      talkEl.classList.add('hidden');
      try { next = await send(+got.topic); } catch (e) { sfx.deny(); toast(e.message, 'warn'); if (e.status === 409) return { ...r, weave: [], ask: null }; }      // 409: 앞에 보낸 것이 이미 닿았다
      if (next) r = next;
    }
  }
}
/** 새로 적은 증언을 알린다 */
function jot(ids) { for (const id of ids ?? []) { const t = store.state.testimonies.find((x) => x.id === id); if (t?.slip) sfx.jot(); else if (t) toast(tr('talk.noted', cut(t.text)), 'note'); } }

async function ask(opts, echo) {
  const { npc } = current;
  opts = current.room ? { ...opts, room: current.room } : { ...opts, nearby: nearby(npc) };
  setBusy(true);
  const before = textEl.textContent;
  let r;
  try {
    r = await hear(api.talk(npc, opts), echo, opts.present ? 'sharp' : 'think', () => ponder(npc));
  } catch (e) {
    setBusy(false);
    sfx.deny();
    toast(e.message, 'warn'); if (opts.text) freeInput.value = opts.text;                                             // 친 말은 돌려준다
    nameEl.textContent = NPCS[npc].name; textEl.textContent = before; talkEl.classList.remove('hidden'); look(npc);   // 못 물어봤으니 아까 화면으로
    if (!current.room) setPortrait(`${npc}_normal`); else setPortrait(null);
    if (e.code === 'no_ap') endTalk();
    else refreshLeft();
    return;
  }
  setBusy(false);
  if (r.failed && opts.text) { giveBack(opts.text, npc, NPCS[npc].name); if (current.room) setPortrait(null); else setPortrait(`${npc}_normal`); renderChoices(r.choices); talkEl.classList.remove('hidden'); refreshLeft(); return; }
  if (r.contradiction && opts.present) notebook.proven(opts.present);
  await showReply(r.weave ? { ...r, choice: opts.choice } : r);
}

/** 내 말을 하고 대답을 받는다. 대답이 먼저 와 있어도 내 말이 끝난 다음에 나온다. 아직이면 think 로 생각하는 모습을 보여 준다 */
async function hear(reply, echo, face, think) {
  let back = false; reply.then(() => { back = true; }, () => { back = true; });
  if (echo) { await question(echo, face); if (!back) think(); }
  return reply;
}

/** 내가 묻는다. 카메라가 내 쪽으로 가고, 말이 끝나면 대답으로 넘어간다 */
async function question(text, face) {
  nameEl.textContent = tr('me');
  setPortrait(`${ME}_${face}`); talkEl.classList.add('hidden'); calm(); look('me');
  await type(text, 'me', face);
  await passBy(text);
}

/** 조연과 목격자의 사람들. 답을 기다리는 점(■■■) */
function mull(id, name) { if (!el.classList.contains('asked')) return; nameEl.textContent = name; textEl.textContent = ''; el.classList.add('thinking'); setPortrait(`${id}_f1`); look(id); }

/** 발표용 (주소 끝에 ?ai=1): AI 가 이번에 실제로 고른 도구를 고른 차례대로 켠다. 안 고른 것은 흐리게 둔다.
 *  평소에는 안 켠다. 거짓말할 때와 아닐 때 고르는 도구가 달라서 힌트가 된다 */
const SHOW_AI = new URLSearchParams(location.search).get('ai') === '1';
const TOOL = { check_statements: 'said', search_statements: 'said', search_memory: 'memory', look_evidence: 'proof', check_evidence: 'proof', ask_witness: 'other' }; const MARK = { said: 'quill', memory: 'tell', proof: 'show', other: 'tell' };
async function trail(steps) {
  if (!SHOW_AI || !steps) return;
  const used = [...new Set(steps.map((s) => TOOL[s.tool]).filter(Boolean))]; const rest = ['said', 'memory', 'proof'].filter((k) => !used.includes(k));
  const bit = (k, cls) => { const b = document.createElement('span'); b.className = cls; b.innerHTML = `${MARK[k] ? ico(MARK[k]) : ''}${tr(`think.${k}`)}`; return b; };
  const on = [...used, 'reply'].map((k) => bit(k, 'step')); trailEl.replaceChildren(...on, ...rest.map((k) => bit(k, 'rest')));
  for (const b of on) { await wait(420); b.classList.add('on'); sfx.tick(); }
  await wait(300);
}

/** 대답이 아직 안 왔다: 상대가 눈을 돌리고 생각하는 모습을 보여 준다. 사람마다 늘 같은 한마디라 힌트가 안 된다 */
function ponder(npc) {
  if (!el.classList.contains('asked')) return;
  nameEl.textContent = NPCS[npc].name; textEl.textContent = ['sunja', 'boss', 'sua'].includes(npc) ? `${tr(`mull.${npc}`)} ` : ''; el.classList.add('thinking'); look(npc);
  if (current?.room) { setPortrait(null); view()?.setEmotion?.('think'); } else setPortrait(`${npc}_think`);
}

async function showReply(r) {
  const { npc } = current;
  const plain = r.weave && !('ask' in r); const noted = plain && r.weave.some((l) => l.noted?.length);      // 고를 말 없이 묻고 답하기만 한 화제
  if (r.weave) { const { choice } = r; r = await trade(r, { id: npc, name: NPCS[npc].name }, (reply) => api.talk(npc, { choice, reply, ...(current.room ? { room: current.room } : { nearby: nearby(npc) }) }), current.room ? view() : null); r = { ...r, new_testimonies: [], woven: true, choices: store.state.suspects[npc].topics }; }
  if (r.panel) panel.show(r.panel);
  const room = current.room ? view() : null;
  if (r.contradiction) await strike(npc);
  if (!r.woven) {                                                // 주고받은 뒤에는 마지막 말과 얼굴을 그대로 둔다
    nameEl.textContent = NPCS[npc].name;
    if (room) { setPortrait(null); room.setEmotion(r.emotion); }   // 심문실: 방 안의 도트 얼굴이 표정을 바꾼다
    else setPortrait(`${npc}_${r.emotion}`);                       // 대답할 땐 다시 용의자 얼굴
  }
  talkEl.classList.add('hidden'); if (!struck) look(npc);   // 들통난 첫마디는 다가간 그대로 듣는다
  if (r.line && r.steps) { textEl.textContent = ''; await trail(r.steps); }
  if (r.line) await type(r.line, npc, r.emotion);
  jot(r.new_testimonies);
  if (r.line) await waitAdvance();                                 // 대답을 읽고 넘긴 다음에 메뉴가 뜬다
  if (r.after?.length) await tale(r.after, current.room ? 'room' : 'world');
  await lapse();                                                   // 반응을 들은 다음에 생명칸이 준다
  if (!current.room && (plain ? !noted : !r.woven) && !r.after?.length && !r.contradiction && !(r.new_testimonies || []).length) mood.miss();   // 건진 게 없는 질문
  if (r.event) current.pendingEvent = r.event;
  if (r.choices) renderChoices(r.choices, r.dig);
  talkEl.classList.remove('hidden');
  nextEl.classList.add('hidden');
  refreshLeft();
}

/** 심문실에서는 AI 가 켜져 있으면 정해진 물음을 안 내놓는다. 직접 말하거나 증거를 들이민다. AI 가 없으면 전처럼 고른다 */
function renderChoices(choices, dig) {
  if (current?.room && ['ready', 'on'].includes(ai.state)) choices = dig = [];
  choicesEl.replaceChildren(...digs(current?.npc, dig, (text) => ask({ text }, text)), ...choices.map((c) => chip(c.word ?? c.label, marks(c), () => ask({ choice: c.id })))); cap(true);
}
/** 방금 들은 말에서 걸리는 낱말. 말 속에서는 밑줄이 그어지고, 꺼낼 얘기 맨 앞에 붙는다. 한 번 꺼낸 낱말은 다시 안 붙는다 */
const dug = new Set();
function digs(who, list, pick) {
  return (list ?? []).filter((d) => !dug.has(`${who} ${d.word}`)).map((d) => {
    const at = textEl.textContent.indexOf(d.word); const node = [...textEl.childNodes].find((n) => n.nodeType === 3 && n.data.includes(d.word));
    if (at >= 0 && node) { const tail = node.splitText(node.data.indexOf(d.word)); tail.splitText(d.word.length); const u = document.createElement('u'); tail.replaceWith(u); u.append(tail); }
    return chip(d.show, 'topic dug', () => { dug.add(`${who} ${d.word}`); pick(d.say); });
  });
}
/** 물을 거리 앞에 「꺼낼 얘기」를 적는다. 대답을 고르는 메뉴에는 안 적는다 */
function cap(on) { if (on && choicesEl.querySelector('.topic')) choicesEl.dataset.cap = tr('talk.topics'); else delete choicesEl.dataset.cap; }
/** 줄을 넘기려고 연달아 누르던 키가, 막 뜬 선택지를 읽기도 전에 고르지 않게 잠깐은 안 받는다 */
const READ = 350;
/** 이미 들은 얘기(✓)와 새로 물을 수 있게 된 얘기(NEW) */
const marks = (c) => `topic${c.heard ? ' heard' : ''}${c.new ? ' new' : ''} ${c.cls ?? ''}`;
/** 물어볼 거리 하나. 누르면 할 말은 서버가 대답과 같이 준다 (content/asks.json) */
function chip(label, cls, onclick) { const b = document.createElement('button'); b.type = 'button'; b.className = `btn ${cls}`; b.textContent = label; b.setAttribute('aria-label', tr('talk.ask_label', label)); b.onclick = onclick; return b; }

let penned = null;       // 직접 쓰기를 기다리는 중
freeForm.addEventListener('submit', (e) => {
  if (penned) { e.preventDefault(); penned(freeInput.value); return; }
  e.preventDefault();
  const text = freeInput.value.trim();
  if (text && extraPick) { sfx.enter(); freeInput.value = ''; extraPick({ text }); return; }
  if (!text || !current) return;
  sfx.enter(); freeInput.value = '';
  ask({ text }, text);
});

$('.present').addEventListener('click', async () => {
  if (extraPick) { extraPick({ present: true }); return; }
  if (!current) return;
  const pick = await offer(current.npc);
  if (!pick) return;
  if (pick.slip) { ask({ slip: pick.slip }); return; }
  const clue = store.state.clues.find((c) => c.id === pick.clue);
  hold(clue); ask({ present: pick }, tr('talk.show', clue?.name ?? ''));
});

/** 증거를 상대 눈앞에 들어 보인다 */
const hold = (clue) => closeUp(notebook.picture(clue.id), clue.name, { ms: 1100, away: 'them' });

$('.share').addEventListener('click', async () => {
  if (!current) return;
  const pick = await offer(current.npc, 'share');
  if (!pick) return;
  const clue = store.state.clues.find((c) => c.id === pick.clue);
  ask({ share: pick }, tr('talk.share', clue?.name ?? ''));
});
// 심문실의 힌트: 누를 때만, 한 번에 하나씩 (backend 의 room_hint). 질문 수는 안 준다
$('.hint').addEventListener('click', async () => {
  if (!current?.room) return; let text; setBusy(true);
  try { ({ text } = await api.hint()); } catch (e) { sfx.deny(); toast(e.message, 'warn'); }
  setBusy(false); if (text) { talkEl.classList.add('hidden'); nameEl.textContent = ''; await type(text, 'me'); talkEl.classList.remove('hidden'); nextEl.classList.add('hidden'); }
  refreshLeft();
});
$('.bye').addEventListener('click', () => (extraPick ? extraPick(null) : endTalk()));
$('.ask-open').addEventListener('click', () => { aim(freeInput, true); freeInput.focus({ preventScroll: true }); });
$('.open-lt').addEventListener('click', () => laptop.open());
$('.open-nb').addEventListener('click', () => peek(() => notebook.open()));
document.addEventListener('keydown', (e) => {      // 글 치는 칸이 없는 대화(AI 가 꺼졌을 때의 조연)에서도 N 으로 증거를 내민다
  if (e.code !== 'KeyN' || !el.classList.contains('told') || el.classList.contains('offering') || !isOpen() || talkEl.classList.contains('hidden') || e.repeat || e.metaKey || e.ctrlKey || document.querySelector('.modal:not(.hidden)')) return;
  const b = $('.present'); if (b.getClientRects().length && !b.disabled) b.click();
});
document.addEventListener('keydown', (e) => {
  if (!el.classList.contains('tools') || el.classList.contains('offering') || !isOpen() || talkEl.classList.contains('hidden') || e.repeat || e.metaKey || e.ctrlKey || document.querySelector('.modal:not(.hidden)')) return;
  if (e.code === 'KeyN') peek(() => notebook.open()); else if (e.code === 'KeyL') setTimeout(() => peek(() => laptop.open()));          // 한 박자 뒤에. 바로 열면 누른 글자가 검색창에 찍힌다
});
// 대화 중에 연 수첩·노트북을 닫으면 다시 입력창으로
const refocus = () => { if (current && !talkEl.classList.contains('hidden')) freeInput.focus({ preventScroll: true }); };
notebook.onClose(refocus);
laptop.onClose(refocus);

// 글 치는 칸은 메뉴가 떠 있는 내내 초점을 갖는다 → 바로 치면 들어가고 Enter 로 묻는다. 단추는 방향키로 고른다. 글자 단축키는 없다: 누른 글자가 칸에 들어간다
menu({
  on: () => isOpen() && !el.classList.contains('offering') && !talkEl.classList.contains('hidden') && !notebook.isOpen() && !laptop.isOpen() && !document.querySelector('.modal:not(.hidden)'),
  items: () => [...talkEl.querySelectorAll('.choices button, .field, .row button')], input: freeInput,
  first: () => (el.classList.contains('answer') || el.classList.contains('told') ? choicesEl.firstElementChild : freeInput.disabled ? $('.bye') : freeInput),
  blank: () => penned?.(''),                       // 빈칸만 치고 Enter
  empty: (e) => (penned ? (e.key === 'Enter' && penned(''), null) : null) ?? choicesEl.querySelector('.btn:not(.heard)') ?? choicesEl.querySelector('.btn'),                                         // 할 말이 없으면 물어볼 이야기로
  esc(full) { if (full) freeInput.value = ''; else if (penned) return true; else if (el.classList.contains('stay')) return true; else if (current?.room) aim($('.bye')); else $('.bye').click(); return true; },   // 심문은 되돌릴 수 없으니 끝내기를 비추기만 한다
});

/** 대화 중인지 (대화 끝나고 처리할 이벤트를 미뤄 둘 때 씀) */
export function inTalk() { return !!current; }
export function deferEvent(ev) { if (current) current.pendingEvent = current.pendingEvent || ev; }

function endTalk() {
  if (!current) return;
  const c = current;
  current = null;
  sfx.close();
  close(); if (c.room) el.classList.remove('interro');       // 녹음 표시(REC)가 심문 뒤의 전화까지 따라가지 않게
  if (!c.room && store.state?.phase === 'day') mood.dayBgm();   // 모순 브금 뒤 지금 마음에 맞는 곡으로
  c.resolve(c.pendingEvent || null);
}

/** NPC와 대화. 끝나면 대화 중 생긴 이벤트(예: 부검 전화)를 돌려준다.
 *  room: 'interrogation' 이면 심문실 (초상화 대신 방 안 얼굴, 질문 5개). opening: 그 사람이 먼저 와서 건네는 첫마디 (js/visit.js) */
export function talk(npc, { room = null, opening = null } = {}) {
  return new Promise(async (resolve) => {
    current = { npc, pendingEvent: null, resolve, room };
    open();
    sfx.open();
    el.classList.toggle('interro', !!room);
    $('.bye span').textContent = room ? tr('talk.bye_room') : tr('talk.bye'); nextEl.classList.add('hidden');
    nameEl.textContent = NPCS[npc].name;
    if (!room) setPortrait(`${npc}_normal`);
    look(npc);
    textEl.textContent = '';
    talkEl.classList.add('hidden');
    const s = store.state.talk_session;
    if (!room && !opening && s && s.npc === npc) {
      // 같은 대화가 이어지는 중: 인사 없이 바로 질문
      nameEl.textContent = NPCS[npc].name;
      await type(NPCS[npc].again, npc); await waitAdvance();
      renderChoices(store.state.suspects[npc].topics);
      talkEl.classList.remove('hidden');
      refreshLeft();
      return;
    }
    // 말을 걸면 짧게 인사만 하고 메뉴를 띄운다. 무엇을 물을지는 형사가 고른다.
    const sp = store.state.suspects[npc];
    await type(opening ?? sp.greeting, npc); await waitAdvance();
    if (room) { nameEl.textContent = ''; await type(tr('night.guide'), 'me'); await waitAdvance(); nameEl.textContent = NPCS[npc].name; textEl.textContent = ''; }
    renderChoices(sp.topics);
    talkEl.classList.remove('hidden');
    refreshLeft();
  });
}


// ------------------------------------------------------------------ 조연 (대본 대화)
// 경비원·국밥집 사장처럼 정해진 이야기를 하는 사람. 화제를 골라 묻고,
// 증거나 소품을 보면 새 화제가 열린다.
let extraPick = null;   // 화제 메뉴가 떠 있을 때의 resolve

function topicMenu(topics, mind, { named = false, dig, who } = {}) {
  nextEl.classList.add('hidden'); const on = document.createElement('p'); on.className = 'mind'; on.textContent = mind?.[0] ?? ''; if (mind) freeInput.placeholder = mind[1];
  choicesEl.replaceChildren(...(mind ? [on] : []), ...digs(who, dig, (text) => extraPick?.({ text })), ...topics.map((t) => chip(t.word ?? t.label, marks(t), () => extraPick?.({ topic: t.id, label: t.label })))); cap(named);
  talkEl.classList.remove('hidden');
  const born = performance.now(); return new Promise((r) => { extraPick = (v) => { if (v?.topic && performance.now() - born < READ) return; extraPick = null; r(v); }; });
}

async function speakLines(id, name, lines, face) {
  if (!struck) look(id);
  for (const t of lines) {
    const tale = typeof t !== 'string';                  // {text} 는 말이 아니라 지문
    nameEl.textContent = tale ? '' : name;
    setPortrait(tale ? null : `${id}_f${face}`);
    talkEl.classList.add('hidden');
    await type(tale ? t.text : t, tale ? null : id, `f${face}`);
    await waitAdvance();
  }
}

/** opening: 이 사람이 먼저 걸어와서 하는 첫마디 (js/visit.js). mine: 그 말을 들은 내 혼잣말 */
export async function chatExtra(id, { opening = null, mine = null } = {}) {
  const x = store.state.extras[id]; let event = null;
  open();
  sfx.open();
  el.classList.add('extra');
  try {
    let r = await api.extra(id); if (opening) { r.lines = [opening]; r.face = 0; r.after = [...(mine ? [{ who: '', text: mine }] : []), ...(r.after ?? [])]; }
    if (!r.lines.length) textEl.textContent = ''; await speakLines(id, x.name, r.lines, r.face); if (r.after?.length) await tale(r.after);
    $('.bye span').textContent = tr('talk.bye');
    while (!event) {
      if (!r.after?.length) { nameEl.textContent = x.name; setPortrait(`${id}_f0`); }      // 뒤따르는 줄이 있었으면 그 줄이 그대로 남아 있다. 지문이 이 사람 말로 보이지 않게
      el.classList.toggle('told', r.typed === false);      // 정해진 말만 할 수 있는 사람: 말 치는 칸을 안 내놓는다
      const pick = await topicMenu(r.topics, null, { named: true, dig: r.dig, who: id });
      if (!pick) break;
      let ask;
      if (pick.present) {
        const sel = await offer(id, store.state.case === 'village' ? 'clue' : 'present');
        if (!sel) continue;
        const clue = store.state.clues.find((c) => c.id === sel.clue);
        ask = { body: { present: sel }, echo: tr('talk.show', clue?.name ?? ''), face: 'sharp' }; hold(clue);
      } else if (pick.text) {
        ask = { body: { text: pick.text }, echo: pick.text, face: 'think' };
      } else {
        ask = { body: { topic: pick.topic }, echo: null, face: 'think' };
      }
      setBusy(true);
      try { r = await hear(api.extra(id, ask.body), ask.echo, ask.face, () => mull(id, x.name)); }      // 이어지는 대화는 내 첫마디부터 적혀 있다
      catch (e) { setBusy(false); if (!pick.text) throw e; giveBack(pick.text, id, x.name); continue; }
      setBusy(false);
      if (r.contradiction && !r.weave) { notebook.proven(ask.body.present); await strike(id); }
      if (r.weave) { r = await trade(r, { id, name: x.name }, (reply) => api.extra(id, { topic: pick.topic, reply }), null, true); }
      else { if (r.lines.length && r.steps) { nameEl.textContent = x.name; textEl.textContent = ''; await trail(r.steps); } await speakLines(id, x.name, r.lines, r.face); if (!r.after?.length) jot(r.new_testimonies); }
      if (pick.topic && !r.weave && !r.lines.length && r.after?.[0]?.id === 'me') r.after[0].picked = true;
      if (r.after?.length) { await tale(r.after); jot(r.new_testimonies); if (r.dig?.length) { nameEl.textContent = x.name; setPortrait(`${id}_f${r.face}`); textEl.textContent = r.lines.at(-1); } }      // 걸리는 낱말이 있으면 그 말을 다시 보여 준다
      await lapse(); event = r.event ?? null;        // 이 말을 듣고 다음 장면으로 넘어간다
      tellClues(store.state.clues);   // 조연이 증거를 건네줄 때도 있다
    }
  } catch (e) {
    sfx.deny();
    toast(e.message, 'warn');
  } finally {
    extraPick = null; setBusy(false);
    el.classList.remove('extra', 'told');
    sfx.close();
    close();
    mood.dayBgm();               // 모순 음악이 흐르고 있었으면 장소의 곡으로. 아니면 그대로 이어진다
  }
  return event;
}
// ------------------------------------------------------------------ 대본과 AI 가 섞인 대화 (js/witness)
/** 한 사람과 이야기한다. c = { id, name, greeting, topics(), send(ask), pick(), after(r) }
 *  ask = {topic} 화제 단추 · {text} 직접 친 말 · {present} 보여 준 것. send 는 {lines: [{face, text}], contradiction, event} 를 돌려준다.
 *  says: 단추에 적힌 것이 그대로 내 말이다. 아니면 내 말도 답과 같이 온다 (weave).
 *  이야기를 끊는 일(event)이 생기면 그 말까지 듣고 끝난다 */
export async function converse(c) {
  const { id, name } = c; let event = null; let odd = null; let off = 0; let dug = null;      // odd: 이상하게 들린 말을 내 말로 더 묻는 중
  const inside = (text) => speakLines(id, name, [{ text }], 0);
  open(); sfx.open(); el.classList.add('plain');
  $('.bye span').textContent = tr('talk.bye');
  const first = async (text) => { nameEl.textContent = name; setPortrait(`${id}_f0`); talkEl.classList.add('hidden'); look(id); await type(text, id); await waitAdvance(); };
  try {
    await first(c.greeting);
    while (!event) {
      if (odd) { nameEl.textContent = name; textEl.textContent = odd.text; }      // 묻는 동안 그 말이 위에 남아 있다
      const got = await (odd ? topicMenu([{ id: 'skip', label: tr('odd.skip') }], [tr('odd.ask'), tr('talk.what')]) : topicMenu(c.topics(), null, { named: true, dig: dug, who: id })); if (!got) break;
      if (odd && got.topic) { odd = null; continue; }
      let ask; let echo; let face = 'think';
      if (got.present) { const sel = await c.pick(); if (!sel) continue; ask = { present: sel.id }; echo = tr('talk.shown', sel.name); face = 'normal'; closeUp(c.picture(sel.id), sel.name, { ms: 1100, away: 'them' }); }
      else if (got.text) { ask = { text: got.text, ...(odd && { odd: odd.id }) }; echo = got.text; face = 'normal'; } else { ask = { topic: got.topic }; echo = c.says ? got.label : null; }
      setBusy(true); let r;
      try { r = await hear(c.send(ask), echo, face, () => mull(id, name)); }
      catch (e) { setBusy(false); sfx.deny(); toast(e.message, 'warn'); await first(c.greeting); if (got.text) freeInput.value = got.text; continue; }
      setBusy(false);
      if (r.failed) { setPortrait(`${id}_f0`); giveBack(got.text ?? '', id, name); continue; }
      if (r.weave) { r = await trade(r, { id, name }, (reply) => c.send({ topic: got.topic, reply })); }
      if (r.contradiction) await strike(id);
      if (r.lines.length && r.steps) { nameEl.textContent = name; textEl.textContent = ''; await trail(r.steps); }
      for (const l of r.lines) await speakLines(id, name, [l.text], l.face);
      if (r.mine) await speakLines(id, name, [{ text: r.mine }], 0);
      c.after?.(r); jot(r.noted); event = r.event; dug = r.dig;
      if (event) break;
      if (odd && (r.hit || r.contradiction || r.clue)) { odd = null; if (r.hit) await inside(tr('odd.hit')); }
      else if (ask.odd) await inside(tr(off++ % 2 ? 'odd.off2' : 'odd.off'));
      else if (r.odd && !odd) {                              // 방금 그 말이 이상하게 들렸다. 무엇이 이상한지는 내가 생각한다
        await inside(tr('odd.feel', r.odd.text)); el.classList.add('answer', 'stay');
        const more = await topicMenu(['more', 'skip'].map((k) => ({ id: k, label: tr(`odd.${k}`) }))); el.classList.remove('answer', 'stay');
        if (more?.topic === 'more') { odd = r.odd; off = 0; }
      }
    }
  } finally {
    extraPick = null; setBusy(false); el.classList.remove('plain'); sfx.close(); close();
  }
  return event;
}

/** 한 마디 듣고 대답 하나를 고른다. options: [{id, text, dim}]. 고른 것의 id. stay = 그만둘 수 없는 물음 */
const cell = (face) => (/^f\d$/.test(face) ? Number(face[1]) : typeof face === 'number' ? face : FACE[face] ?? 0);      // 표정: 칸 번호, 'f2', 'sad'
export async function answer({ id, name, face: mood = 0, text, options, stay = false, tools = false, still = false }) {
  const face = cell(mood);
  open(); el.classList.add('plain', 'answer'); el.classList.toggle('tools', tools); el.classList.toggle('stay', stay); el.classList.toggle('still', still);      // still: 고를 말이 몇 개든 창의 크기와 자리가 그대로다
  nameEl.textContent = name; setPortrait(id ? `${id}_f${face}` : null); talkEl.classList.add('hidden'); if (id) look(id); await type(text, id, `f${face}`);
  const got = await topicMenu(options.map((o) => ({ id: o.id, label: o.text, heard: !!o.heard, cls: o.dim ? 'dim' : '' })));
  el.classList.remove('plain', 'answer', 'stay', 'tools', 'still'); talkEl.classList.add('hidden');
  return got?.topic ?? null;
}
/** 마지막 저녁상의 맨 위 줄: 누가 일어섰나, 말할 기회가 몇 번 남았나. 일어선 이름은 그 사람이 말할 때 켜진다 */
const riseEl = document.getElementById('rise');
/** 쓰다 말고 수첩을 펴 본다 */
function bookButton(book) {
  const b = document.createElement('button'); b.type = 'button'; b.textContent = tr('rise.book'); b.onclick = async () => { freeInput.blur(); await book(); freeInput.focus({ preventScroll: true }); };
  return b;
}
function risers({ people, left }, book) {
  const row = people.map((p) => { const b = document.createElement('span'); b.dataset.id = p.id; b.dataset.word = tr('rise.up'); b.textContent = p.name; if (p.up) b.classList.add('up'); return b; });
  const more = document.createElement('span'); more.className = 'left'; more.textContent = tr('rise.left', left);
  const open = bookButton(book);
  riseEl.replaceChildren(...row, more, open); riseEl.classList.remove('hidden');
}
function stoodUp(id) { const b = riseEl.querySelector(`[data-id="${id}"]`); if (b && !b.classList.contains('up')) { b.classList.add('up'); sfx.clue(); } }
export const noRisers = () => riseEl.classList.add('hidden');
/** 직접 쓰기: 물음 아래에 글자 칸 하나. 비워 둬도 된다. 친 글은 서버가 그대로 적어 둔다 */
export async function write({ id, name, face: mood = 0, text, label, max, wait, rise, book }) {
  if (rise) risers(rise, book); else if (book) { riseEl.replaceChildren(bookButton(book)); riseEl.classList.remove('hidden'); }
  const face = cell(mood); open(); el.classList.add('plain', 'pen'); nameEl.textContent = name; setPortrait(id ? `${id}_f${face}` : null); if (text) { talkEl.classList.add('hidden'); await type(text, id, `f${face}`); }
  choicesEl.replaceChildren(); cap(false); talkEl.classList.remove('hidden'); freeInput.value = ''; freeInput.placeholder = label; const was = freeInput.maxLength; freeInput.maxLength = max; freeInput.focus({ preventScroll: true });
  const got = await new Promise((r) => { penned = r; }); penned = null; freeInput.blur(); freeInput.value = ''; freeInput.maxLength = was; el.classList.remove('plain', 'pen'); talkEl.classList.add('hidden'); sfx.click(); if (wait) { nameEl.textContent = ''; textEl.textContent = wait; } if (rise) { riseEl.querySelector('button').disabled = true; riseEl.querySelector('.left').textContent = tr('rise.left', rise.left - 1); } return [...got].slice(0, max).join('');
}
export { close as closeDialog };

// 검은 화면(전화·컷신)에서는 대화창 밖 아무 데나 눌러도 넘어간다
document.getElementById('black').addEventListener('click', () => press());
