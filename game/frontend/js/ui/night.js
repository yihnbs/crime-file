// 까만 화면 위의 두 장면: 여럿 가운데 한 사람 고르기, 하루의 끝. 글은 부르는 쪽이 준다
import { photo } from './board_art.js';
import { covered, ico, menu, peek } from './kit.js';
import { sfx } from '../audio.js';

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

/** 하루의 끝. sum: [[아이콘, 글], ...], acts: [[단추 글, 할 일], ...]. 치우는 함수를 돌려준다 */
export function dayEnd({ title, sum, note, acts = [] }) {
  const d = document.createElement('div'); d.className = 'end'; stage.append(d);
  d.innerHTML = `<b class="ticket">${title}</b><p class="sum">${sum.map(([i, t]) => `<span>${ico(i)}${t}</span>`).join('')}</p><p class="muted">${note}</p><p class="acts">${acts.map(([t]) => `<button class="btn">${t}</button>`).join('')}</p>`;
  d.querySelectorAll('.acts .btn').forEach((b, i) => { b.onclick = acts[i][1]; }); table = d;
  // 제목은 타자기로 한 글자씩 친다. 자리는 처음부터 잡아 두고, 단추는 바로 누를 수 있다
  const head = d.querySelector('.ticket'); const all = [...title]; let n = 0; head.setAttribute('aria-label', title);
  const show = () => { head.replaceChildren(all.slice(0, n).join(''), Object.assign(document.createElement('span'), { className: 'later', textContent: all.slice(n).join('') })); };
  const hit = () => { n++; show(); if (all[n - 1] !== ' ') sfx.clack(); if (n < all.length) timer = setTimeout(hit, 90 + Math.random() * 60); else timer = setTimeout(() => sfx.ding(), 220); };
  show(); let timer = setTimeout(hit, 500);
  return () => { clearTimeout(timer); table = null; d.remove(); };
}
