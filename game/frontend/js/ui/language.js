// 메인 화면 구석의 LANGUAGE 쪽지. 수사 보드에 꽂힌 종이 한 장이고, 고르면 아래로 펼쳐지며 언어가 나온다. 목록은 js/i18n.js 의 LANGS 표 그대로다.
// 키보드: 메뉴에서 → 로 쪽지에 오고, Enter 로 펼치고, ↑↓ 로 고르고, Enter 로 바꾼다. Esc 나 ← 는 한 단계씩 돌아간다
import { LANG, LANGS, speak } from '../i18n.js';
import { sfx } from '../audio.js';
import { paper, pin } from './board_art.js';

const W = 72; const HEAD = 41; const ROW = 17;                     // 도트 칸
const make = (tag, cls, more = {}) => Object.assign(document.createElement(tag), { className: cls, ...more });
let note; let tag; let list; let art; let rows; let home;
let state = 'off'; let at = 0;                                     // off 메뉴를 고르는 중 · on 쪽지에 와 있다 · open 펼쳐졌다

function draw() {
  const tall = state === 'open' ? HEAD - 12 + ROW * LANGS.length : HEAD; const cv = paper('file', W, tall, 'language'); const g = cv.getContext('2d');
  g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#f1ede2'; g.fillRect(8, 2, W * 2 - 34, 28); g.fillRect(8, 24, W * 2 - 14, tall * 2 - 34);     // 서류 무늬는 지우고 종이만 쓴다
  g.scale(2, 2); pin(g, W / 2, 4); art.replaceWith(cv); art = cv; cv.style.cssText = `width:calc(${W + 3} * var(--u));height:calc(${tall + 4} * var(--u))`;
  note.className = `lang ${state}`; home.classList.toggle('aside', state !== 'off'); tag.setAttribute('aria-expanded', state === 'open');
  rows.forEach((b, i) => { b.classList.toggle('on', i === at); });
}
function go(next) { if (next === 'open' && state !== 'open') at = LANGS.indexOf(LANG); if (next === state) return; state = next; draw(); (next === 'off' ? sfx.type : sfx.press)(); }
const pick = (i) => { if (LANGS[i] === LANG) { go('on'); return; } sfx.click(); speak(LANGS[i].id); };

/** 쪽지를 붙인다. 한 번만 만든다 */
export function langNote(root) {
  if (note) { state = 'off'; draw(); return note; }
  home = root; note = make('div', 'lang'); art = make('canvas', ''); tag = make('button', 'tag', { type: 'button' }); tag.append(make('b', '', { textContent: 'LANGUAGE' }), make('span', '', { textContent: LANG.name })); tag.setAttribute('aria-haspopup', 'listbox');
  list = make('div', 'list'); list.setAttribute('role', 'listbox'); list.setAttribute('aria-label', 'LANGUAGE');
  rows = LANGS.map((l, i) => { const b = make('button', 'row', { type: 'button', lang: l.html, textContent: l.name }); b.style.fontFamily = `${l.small}, sans-serif`; b.setAttribute('role', 'option'); b.setAttribute('aria-selected', l === LANG); b.onmousemove = () => { if (at !== i) { at = i; draw(); sfx.type(); } }; return b; });
  list.append(...rows); note.append(art, tag, list); root.append(note);
  note.addEventListener('click', (e) => { e.stopPropagation(); const i = rows.indexOf(e.target.closest('.row')); if (i >= 0) pick(i); else go(state === 'open' ? 'on' : 'open'); });
  root.addEventListener('pointerdown', (e) => { if (state !== 'off' && !note.contains(e.target)) go('off'); });
  draw(); return note;
}

/** 메뉴가 키를 받기 전에 먼저 묻는다. 쪽지가 쓴 키면 true */
export function langKey(e) {
  if (!note) return false;
  const left = e.code === 'ArrowLeft' || e.code === 'KeyA' || e.key === 'Escape'; const ok = (e.code === 'Space' || e.key === 'Enter') && !e.repeat; const step = { ArrowUp: -1, KeyW: -1, ArrowDown: 1, KeyS: 1 }[e.code];
  if (state === 'off') { if (e.code !== 'ArrowRight' && e.code !== 'KeyD') return false; e.preventDefault(); go('on'); return true; }
  if (['F5', 'F11', 'F12'].includes(e.key) || e.metaKey || e.ctrlKey) return true;
  e.preventDefault();
  if (left) go(state === 'open' ? 'on' : 'off');
  else if (state === 'on') { if (ok) go('open'); else if (step) go('off'); }
  else if (ok) pick(at);
  else if (step) { at = (at + step + LANGS.length) % LANGS.length; draw(); sfx.type(); }
  return true;
}
