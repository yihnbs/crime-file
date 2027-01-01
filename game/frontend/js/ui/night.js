// 까만 화면 위의 두 장면: 여럿 가운데 한 사람 고르기, 하루의 끝. 글은 부르는 쪽이 준다
import { photo } from './board_art.js';
import { covered, ico, menu, peek } from './kit.js';
import { sfx } from '../audio.js';
import { tr } from '../i18n.js';

const stage = document.getElementById('stage'); const SIZE = [90, 84];       // 사진 크기 (도트 칸)
let table = null;
menu({ on: () => !!table && !covered(), items: () => [...table.querySelectorAll('button')] });

/** 사진 여러 장 가운데 하나를 고른다. people: [{id, name, role}]. 돌려주는 값: 고른 id, 아무도 안 고르면 null */
export function choose({ title, lead, people, skip, cls = '', tools = [] }) {
  return new Promise((resolve) => {
    const m = document.createElement('div'); m.className = `modal pick-one ${cls}`;
    m.innerHTML = `<div class="table"><b class="ticket">${title}</b><div class="lead">${lead}</div><div class="cards">${people.map((p) => `<button data-id="${p.id}"><span><b>${p.name}</b><small>${p.role}</small></span></button>`).join('')}</div><button class="btn skip">${skip}</button>${tools.length ? `<p class="tools">${tools.map(([t, k]) => `<button class="btn">${t}<kbd>${k}</kbd></button>`).join('')}</p>` : ''}</div>`;
    // 고르는 동안 펴 볼 수 있는 것 (수첩, 노트북). 펴 둔 동안 이 판은 비켜 있고, 덮으면 고르던 자리로 돌아온다
    const look = (i) => { if (covered()) return; m.classList.add('aside'); peek(tools[i][2], () => m.classList.remove('aside')); };
    const key = (e) => { const i = tools.findIndex((t) => e.code === `Key${t[1]}`); if (i >= 0 && !e.repeat && !e.metaKey && !e.ctrlKey) setTimeout(() => look(i)); };
    if (tools.length) { document.addEventListener('keydown', key); m.querySelectorAll('.tools .btn').forEach((b, i) => { b.onclick = () => look(i); }); }
    const done = (id) => { table = null; document.removeEventListener('keydown', key); m.remove(); resolve(id); };
    m.querySelectorAll('[data-id]').forEach((b) => {
      const { id } = b.dataset; const cv = document.createElement('canvas'); [cv.width, cv.height] = SIZE.map((n) => n * 2); photo(cv, { type: 'person', id }, [0, 0, ...SIZE]).catch(() => {});
      cv.style.setProperty('--w', SIZE[0]); cv.style.setProperty('--h', SIZE[1]); b.prepend(cv); b.onclick = () => done(id);
    });
    m.querySelector('.skip').onclick = () => done(null); stage.append(m); table = m;
  });
}

// ------------------------------------------------------------------ 하루의 끝
const FIRST = [...'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ']; const HALF = { 9: 8, 10: 8, 11: 8, 14: 13, 15: 13, 16: 13, 19: 18 };      // ㅘ 는 ㅗ 부터 친다 (가운뎃소리의 번호)
const HALF_END = { 3: 1, 5: 4, 6: 4, 9: 8, 10: 8, 11: 8, 12: 8, 13: 8, 14: 8, 15: 8, 18: 17 };                                 // ㄺ 은 ㄹ 부터 친다 (받침의 번호)
/** 글자 하나를 자판으로 칠 때 차례로 보이는 모양: 한 → ㅎ 하 한. 한글이 아니면 한 번에 */
export function strokes(ch) {
  const n = ch.charCodeAt(0) - 0xAC00; if (n < 0 || n > 11171) return [ch];
  const [a, v, t] = [Math.floor(n / 588), Math.floor(n / 28) % 21, n % 28]; const put = (m, e = 0) => String.fromCharCode(0xAC00 + a * 588 + m * 28 + e);
  return [FIRST[a], ...(HALF[v] ? [put(HALF[v])] : []), put(v), ...(HALF_END[t] ? [put(v, HALF_END[t])] : []), ...(t ? [put(v, t)] : [])];
}

/** 하루나 이야기의 끝. sum: [[아이콘, 글], ...], acts: [[단추 글, 할 일], ...], remark: 형사의 한마디 (늦게 올 수 있는 약속), met: 그 밑에 놓이는 만난 사람들 {lead, pairs: [[이름, 이름], ...], tail}. 치우는 함수를 돌려준다.
 *  키보드로 치듯 자음과 모음이 하나씩 나온다: 제목 → sum → note → 한마디 → 만난 사람들 → 단추. 누르면 바로 다 나온다. 한마디가 늦으면 단추가 먼저 나온다 */
export function dayEnd({ title, sum, note = '', remark = null, met = null, acts = [] }) {
  const people = met ? [met.lead, ...met.pairs.map((p) => tr('met.pair', ...p)), ...(met.tail ? [met.tail] : [])] : [];
  const d = document.createElement('div'); d.className = 'end'; stage.append(d);
  d.innerHTML = `<b class="ticket"></b><p class="sum">${sum.map(([i]) => `<span class="wait">${ico(i)}<span></span></span>`).join('')}</p>${note ? '<p class="muted"></p>' : ''}${remark ? '<p class="remark" aria-live="polite"></p>' : ''}${met ? `<div class="met">${people.map(() => '<p></p>').join('')}</div>` : ''}<p class="acts wait">${acts.map(([t]) => `<button class="btn">${t}</button>`).join('')}</p>`;
  const $ = (s) => d.querySelector(s); d.querySelectorAll('.acts .btn').forEach((b, i) => { b.onclick = acts[i][1]; });
  let fast = false; let wake = () => {};
  const wait = (ms) => (fast ? null : new Promise((r) => { wake = r; setTimeout(r, ms); }));
  // 자리는 다 친 글로 미리 잡아 둔다. 치는 동안 글이 옆으로 밀리지 않게
  const draw = (el, done, rest) => el.replaceChildren(done, Object.assign(document.createElement('span'), { className: 'later', textContent: rest }));
  const lines = [[$('.ticket'), title], ...[...d.querySelectorAll('.sum > span')].map((el, i) => [el.lastChild, sum[i][1]]), ...(note ? [[$('.muted'), note]] : [])];
  const after = [...d.querySelectorAll('.met p')].map((el, i) => [el, people[i]]);
  [...lines, ...after].forEach(([el, text]) => draw(el, '', text));
  async function type(el, text) {
    el.closest('.wait')?.classList.remove('wait'); const all = [...text];
    for (let i = 0; i < all.length && !fast && d.isConnected; i++) {
      for (const s of strokes(all[i])) { if (fast) break; draw(el, all.slice(0, i).join('') + s, all.slice(i + 1).join('')); sfx.key(s === ' '); await wait(38 + Math.random() * 42); }
    }
    el.textContent = text; if (d.isConnected && !fast) sfx.enter(); await wait(260);
  }
  const skip = (e) => { if (fast || (e.type === 'keydown' && ![' ', 'Enter'].includes(e.key))) return; e.preventDefault(); e.stopImmediatePropagation(); fast = true; wake(); };
  const listen = (on) => ['keydown', 'pointerdown'].forEach((k) => (on ? addEventListener : removeEventListener)(k, skip, true));
  (async () => {
    listen(true); await wait(700);
    for (const [el, text] of lines) await type(el, text);
    const said = remark && Promise.resolve(remark).catch(() => ''); const line = said && await Promise.race([said, wait(2500) ?? new Promise((r) => { setTimeout(r); })]);
    if (line) await type($('.remark'), line);
    for (const [el, text] of after) await type(el, text);
    listen(false); if (!d.isConnected) return; $('.acts').classList.remove('wait'); table = d;
    if (said && !line) { fast = false; const late = await said; if (late && d.isConnected) await type($('.remark'), late); }
  })();
  return () => { listen(false); fast = true; wake(); if (table === d) table = null; d.remove(); };
}
