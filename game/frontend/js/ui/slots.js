// 저장 칸 고르기. 저장할 때와 불러올 때 같은 화면을 쓴다. 고르는 방법(방향키·Space·마우스)은 js/ui/kit.js 가 맡는다
import { tr } from '../i18n.js';
import { sfx } from '../audio.js';
import { PLACES } from '../places.js';
import { CASE, about, clock, erase, slots } from '../save.js';
import { menu } from './kit.js';
import { TOUCH } from '../touch.js';

const m = document.createElement('div'); m.id = 'slots'; m.className = 'modal hidden';
m.innerHTML = `<div class="list"><b class="ticket"></b><div class="rows"></div><button class="btn back">${tr('go.back')}<kbd>Esc</kbd></button><p class="hint">${tr('slots.hint')}</p></div>`;
document.getElementById('stage').append(m);
const rows = m.querySelector('.rows');
let done = null; let first = null; let mode = false; let last = 0;                    // last = 이번에 마지막으로 저장한 칸
const on = () => !!done && !m.classList.contains('hidden');
menu({ on, items: () => [...m.querySelectorAll('.btn')], first: () => first, esc: () => { end(null); return true; } });
m.querySelector('.back').onclick = () => end(null);

function end(n) { if (!done) return; const f = done; done = null; m.classList.add('hidden'); if (n === null) sfx.close(); f(n); }

const put = (tag, cls, text) => Object.assign(document.createElement(tag), { className: cls, textContent: text });
/** 한 줄: 번호, 사건 이름과 어디까지 했나, 저장한 때 */
function row(n, d) {
  const b = document.createElement('button'); b.type = 'button'; b.className = `btn slot${d ? '' : ' empty'}`; b.dataset.n = n;
  const where = d && d.state.phase !== 'evening' && !['night', 'end'].includes(d.state.beat?.kind) && d.state.beat?.time !== 'night' && !d.state.ending && PLACES[d.spot?.place]?.name;
  b.append(put('i', 'no', n > 0 ? n : tr('slots.auto')), put('span', 'what', d ? CASE[d.case] : tr('slots.empty')), put('time', '', d ? clock(d.time) : ''), put('small', '', d ? [about(d), where].filter(Boolean).join(' · ') : '')); return b;
}

/** 칸을 고른다. 고른 번호, 뒤로 가면 null. saving 이면 자동 저장 칸은 빠지고, 차 있는 칸은 한 번 더 물어본다 */
export async function pickSlot({ saving = false } = {}) {
  mode = saving; await fill(); m.classList.remove('hidden'); sfx.click();
  return new Promise((f) => { done = f; });
}
/** 칸들을 서버에서 다시 읽어 그린다. at = 그린 뒤 골라 둘 칸 */
async function fill(at = null) {
  const saving = mode; const { count, slots: full } = await slots(); const by = Object.fromEntries(full.map((d) => [d.n, d]));
  m.querySelector('.ticket').textContent = saving ? tr('slots.where_save') : tr('slots.where_load');
  rows.replaceChildren(...[...(saving ? [] : full.filter((d) => d.n <= 0).map((d) => d.n)), ...Array.from({ length: count }, (_, i) => i + 1).filter((n) => saving || by[n])].map((n) => {
    const b = row(n, by[n]); const note = b.querySelector('small'); const said = note.textContent;
    b.disabled = !saving && !by[n];
    b.onclick = () => {
      const sure = b.classList.contains('sure') && !b.classList.contains('del'); calm();
      if (saving && by[n] && !sure) { b.classList.add('sure'); note.textContent = tr('slots.over'); b.calm = () => { b.classList.remove('sure'); note.textContent = said; }; sfx.deny(); return; }
      if (saving) last = n; end(n);
    };
    if (!TOUCH || !by[n]) return b;
    const line = put('div', 'line', ''); const x = put('button', 'btn wipe', tr('slots.wipe')); x.type = 'button'; x.onclick = () => wipe(b); line.append(b, x); return line;      // Delete 키가 없는 기기: 줄 끝의 「지우기」
  }));
  const all = [...rows.querySelectorAll('.slot')]; const find = (n) => all.find((b) => +b.dataset.n === n && !b.disabled);
  first = find(at) ?? (saving ? find(last) ?? all.find((b) => b.classList.contains('empty')) ?? all[0] : find(full.toSorted((a, b) => b.time - a.time)[0]?.n) ?? m.querySelector('.back'));
}
// Delete: 고른 칸을 지운다. 한 번 더 눌러야 지워진다
addEventListener('keydown', async (e) => {
  if (!on() || (e.key !== 'Delete' && e.key !== 'Backspace') || e.repeat) return; e.preventDefault();
  await wipe(m.querySelector('.slot.cur:not(.empty)'));
}, true);
async function wipe(b) {
  if (!b) { sfx.deny(); return; }
  if (!b.classList.contains('del')) { calm(); const note = b.querySelector('small'); const said = note.textContent; b.classList.add('sure', 'del'); note.textContent = tr('slots.erase'); b.calm = () => { b.classList.remove('sure', 'del'); note.textContent = said; }; sfx.deny(); return; }
  try { await erase(+b.dataset.n); sfx.slack(); await fill(+b.dataset.n > 0 ? +b.dataset.n + 1 : null); } catch { sfx.deny(); }
}
/** 다른 줄로 옮기면 덮어쓰기는 없던 일 */
function calm(but = null) { for (const b of rows.querySelectorAll('.slot')) if (b !== but && b.calm) { b.calm(); b.calm = null; } }
new MutationObserver(() => calm(m.querySelector('.slot.cur') ?? m.querySelector('.wipe.cur')?.previousSibling)).observe(m, { subtree: true, attributes: true, attributeFilter: ['class'] });

export const slotsOpen = on;
