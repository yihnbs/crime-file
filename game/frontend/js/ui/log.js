// 지난 대화. 대사를 실수로 넘겼을 때 게임 중 메뉴에서 다시 본다. 대사는 js/ui/dialog.js 가 찍을 때마다 여기로 넘긴다.
// 이번에 켠 동안의 것만 가지고 있다 (새로 켜면 비워진다). ↑ ↓ 로 훑고 Esc 로 닫는다
import { tr } from '../i18n.js';
import { sfx } from '../audio.js';
import { menu } from './kit.js';

const KEEP = 100;
const lines = [];                // [{who, text}] 오래된 것부터
/** 화면에 찍힌 대사 한 줄을 적어 둔다 */
export function note(who, text) {
  if (!text?.trim()) return;
  lines.push({ who, text }); if (lines.length > KEEP) lines.shift();
}

const put = (tag, cls, text = '') => Object.assign(document.createElement(tag), { className: cls, textContent: text });
const m = put('div', 'modal hidden'); m.id = 'log';
const page = put('div', 'page'); const view = put('div', 'rows scroll'); const back = put('button', 'btn back', tr('go.close')); back.type = 'button'; back.append(put('kbd', '', 'Esc'));
page.append(put('b', 'ticket', tr('pause.log')), view, back); m.append(page); document.getElementById('stage').append(m);

let open = false; let first = null;
function close() { if (!open) return; open = false; m.classList.add('hidden'); sfx.close(); }
back.onclick = close;
menu({ on: () => open, items: () => [...view.querySelectorAll('.line'), back], view: () => view, first: () => first, esc: () => { close(); return true; } });

/** 지난 대화를 연다. 가장 최근 줄이 맨 아래에 골라져 있다 */
export function openLog() {
  view.replaceChildren(...lines.map((l) => { const p = put('p', `line${l.who === tr('me') ? ' me' : ''}`); p.append(put('b', '', l.who || ''), put('span', '', l.text)); return p; }));
  if (!lines.length) view.append(put('p', 'none', tr('log.none')));
  first = view.querySelector('.line:last-of-type') ?? back; open = true; m.classList.remove('hidden'); view.scrollTop = view.scrollHeight; sfx.click();
}
export const logOpen = () => open;
