// 환경설정. 첫 화면과 게임 중 메뉴에서 연다. 값은 js/settings.js 가 이 브라우저에 남기고, 바꾸는 순간 바로 먹는다.
// ↑ ↓ 로 줄을 고르고 ← → 로 바꾼다. 음량 줄에서 Space 를 누르면 그 소리만 껐다 켠다. 고르는 방법은 js/ui/kit.js 가 맡는다
import { sfx } from '../audio.js';
import { settings } from '../settings.js';
import { menu } from './kit.js';

const STEPS = 10;
// bar: 음량 막대 (0~1 을 열 칸으로) · pick: 고를 값들 [값, 이름] · try: 바꾼 뒤 들려줄 소리
const ROWS = [
  '소리',
  { k: 'volume', name: '전체 음량', bar: true, try: () => sfx.click() },
  { k: 'bgm', name: '배경음', bar: true },
  { k: 'sfx', name: '효과음', bar: true, try: () => sfx.clue() },
  { k: 'voice', name: '말소리', bar: true, try: () => [0, 90, 180].forEach((t, i) => setTimeout(() => sfx.talk(300 + i * 30), t)) },
  { k: 'quiet', name: '다른 창을 볼 때', pick: [[true, '소리를 끈다'], [false, '소리가 계속 난다']] },
  '화면',
  { k: 'full', name: '전체 화면', pick: [[false, '끔'], [true, '켬']] },
  { k: 'shake', name: '화면 흔들림', pick: [[0, '끔'], [0.5, '약하게'], [1, '보통']] },
  { k: 'map', name: '장소 그림', pick: [['3d', '입체'], ['2d', '평면 (느린 컴퓨터용)']] },
  '글',
  { k: 'textSize', name: '글자 크기', pick: [['small', '작게'], ['mid', '중간'], ['big', '크게']] },
  { k: 'textSpeed', name: '글자 속도', pick: [[0.6, '느리게'], [1, '보통'], [2, '빠르게'], [99, '한 번에']] },
];
const KEYS = [
  ['모든 사건', [['방향키 · WASD', '걷기, 고르기'], ['마우스', '누른 데로 걸어가서 조사, 대화'], ['Space · Enter', '조사, 대화, 글 넘기기'], ['N', '수첩'], ['P', 'AI 모니터'], ['⌘S · Ctrl+S', '저장'], ['Esc', '메뉴, 닫기, 도입부 건너뛰기']]],
  ['상장 전야', [['L', '노트북 (검색)'], ['수첩에서 Z · 휠', '멀리, 가까이'], ['수첩에서 T', '실 잇기'], ['수첩에서 C', '나란히 놓고 보기']]],
  ['기억을 잃은 목격자', [['R', '떠올리기'], ['수첩에서 C', '나란히 놓고 보기']]],
];

const put = (tag, cls, text = '') => Object.assign(document.createElement(tag), { className: cls, textContent: text });
const m = put('div', 'modal hidden'); m.id = 'options';
const list = put('div', 'list'); const help = put('div', 'help hidden'); m.append(list, help); document.getElementById('stage').append(m);

// 전체 화면은 브라우저가 기억해 주지 않아서 설정에 남기지 않고 지금 상태를 그대로 읽는다
const full = () => !!document.fullscreenElement;
const get = (o) => (o.k === 'full' ? full() : settings.get(o.k));
function set(o, v) {
  if (o.k !== 'full') { settings.set(o.k, v); return; }
  (v ? document.documentElement.requestFullscreen() : document.exitFullscreen()).catch(() => sfx.deny());
}

list.append(put('b', 'ticket', '환경설정'));
const rows = new Map();          // 단추 → 그 줄
for (const o of ROWS) {
  if (typeof o === 'string') { list.append(put('h3', '', o)); continue; }
  const b = put('button', 'btn opt'); b.type = 'button'; b.append(put('span', 'name', o.name));
  if (o.bar) { const bar = put('span', 'bar'); for (let i = 1; i <= STEPS; i++) bar.append(Object.assign(put('i', ''), { title: String(i) })); b.append(bar); }
  b.append(put('em', 'val')); rows.set(b, o); list.append(b);
  b.onclick = (e) => {
    const at = o.bar ? [...b.querySelectorAll('.bar i')].indexOf(e.target) : -1;
    if (at >= 0) change(o, (at + 1) / STEPS);                    // 막대의 칸을 누르면 거기까지
    else if (o.bar) mute(o); else step(o, 1);                    // 음량 줄은 껐다 켜고, 나머지는 다음 값으로
  };
}
const acts = put('div', 'acts'); list.append(acts);
const act = (text, fn) => { const b = put('button', 'btn', text); b.type = 'button'; b.onclick = fn; acts.append(b); return b; };
act('조작법 보기', () => page(true));
const reset = act('처음 값으로', () => {
  if (!reset.classList.contains('sure')) { reset.classList.add('sure'); reset.textContent = '전부 처음 값으로. 한 번 더 누르면 되돌린다'; sfx.deny(); return; }
  settings.reset(); calm(); sfx.clue();
});
const calm = () => { if (!reset.classList.contains('sure')) return; reset.classList.remove('sure');   // 아래의 지켜보기가 스스로를 끝없이 부르지 않게
  reset.textContent = '처음 값으로'; };
const back = act('뒤로', () => close()); back.append(put('kbd', '', 'Esc'));
list.append(put('p', 'hint', '↑ ↓ 고르기 · ← → 바꾸기 · 음량 줄에서 Space 는 끄기와 켜기'));

help.append(put('b', 'ticket', '조작법'));
for (const [title, keys] of KEYS) { help.append(put('h3', '', title)); for (const [k, what] of keys) { const p = put('p', ''); p.append(put('kbd', '', k), put('span', '', what)); help.append(p); } }
const helpBack = put('button', 'btn', '뒤로'); helpBack.type = 'button'; helpBack.onclick = () => page(false); helpBack.append(put('kbd', '', 'Esc')); help.append(helpBack);

const was = {};                  // 끄기 전의 음량
function change(o, v) { if (v === get(o)) return; set(o, v); sfx.tick(); o.try?.(); }
function mute(o) { const v = get(o); if (v > 0) { was[o.k] = v; change(o, 0); } else change(o, was[o.k] || 1); }
/** ← → : 막대는 한 칸씩, 고르는 줄은 옆의 값으로 (끝에서는 멈춘다) */
function step(o, d, wrap = true) {
  if (o.bar) { change(o, Math.max(0, Math.min(STEPS, Math.round(get(o) * STEPS) + d)) / STEPS); return; }
  const at = o.pick.findIndex(([v]) => v === get(o)); const to = wrap ? (at + d + o.pick.length) % o.pick.length : Math.max(0, Math.min(o.pick.length - 1, at + d));
  change(o, o.pick[to][0]);
}

function draw() {
  for (const [b, o] of rows) {
    const v = get(o); const val = b.querySelector('.val');
    if (o.bar) { const n = Math.round(v * STEPS); b.querySelectorAll('.bar i').forEach((i, k) => i.classList.toggle('on', k < n)); val.textContent = n ? n : '끔'; b.classList.toggle('mute', !n); continue; }
    const at = Math.max(0, o.pick.findIndex(([x]) => x === v)); val.textContent = o.pick[at][1]; b.classList.toggle('lo', at === 0); b.classList.toggle('hi', at === o.pick.length - 1);
  }
}
for (const o of ROWS) if (o.k && o.k !== 'full') settings.on(o.k, draw);
document.addEventListener('fullscreenchange', draw);
/** 글자 크기 네 단계 (css/ui.css 의 t-small · t-mid · 그대로 · big). 화면 폭이 1100 보다 좁으면 읽히도록 한 단계씩 올린다 */
const stage = document.getElementById('stage'); const LEVEL = ['t-small', 't-mid', 't-large', 'big'];
const fitText = () => { const n = ['small', 'mid', 'big'].indexOf(settings.get('textSize')) + (stage.clientWidth < 1100 ? 1 : 0); LEVEL.forEach((c, i) => stage.classList.toggle(c, i === n)); };
new ResizeObserver(fitText).observe(stage); settings.on('textSize', fitText);

let done = null; let first = null;
const on = () => !!done;
function page(keys) { help.classList.toggle('hidden', !keys); list.classList.toggle('hidden', keys); first = keys ? helpBack : acts.firstChild; calm(); }
function close() { if (!done) return; const f = done; done = null; m.classList.add('hidden'); sfx.close(); f(); }
menu({
  on, items: () => [...m.querySelectorAll('.btn')], first: () => first,
  esc: () => { if (help.classList.contains('hidden')) close(); else { page(false); sfx.close(); } return true; },
  side: (d, cur) => { const o = rows.get(cur); if (o) step(o, d, false); return !!o; },
});
new MutationObserver(() => { if (!reset.classList.contains('cur')) calm(); }).observe(reset, { attributes: true, attributeFilter: ['class'] });

/** 환경설정을 연다. 닫으면 끝난다 */
export function openOptions() {
  if (done) return Promise.resolve();
  page(false); first = list.querySelector('.opt'); draw(); m.classList.remove('hidden'); sfx.click();
  return new Promise((f) => { done = f; });
}
export const optionsOpen = on;
