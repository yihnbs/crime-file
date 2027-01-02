// 그림 위에서 누르기. 까만 화면에 걸린 방 그림에서 물건 자리(box, 그림의 % 로 [왼쪽, 위, 너비, 높이])를 고른다.
// 자리가 없는 것(사람, 나가기, 물음의 답)은 맨 아래에 글로 늘어놓는다. 무엇이 무슨 글을 내는지는 서버가 안다.
import { sfx } from '../audio.js';
import { tr } from '../i18n.js';
import { TOUCH, isPhone } from '../touch.js';

const DIRS = { l: [-1, 0], r: [1, 0], u: [0, -1], d: [0, 1] };
let last = null;   // 방금 살펴본 것. 보고 돌아오면 거기서 이어서 고른다

/** options = [{id, text, box?, seen?}]. 고른 id 를 돌려준다. 화살표는 화면에서 그쪽에 있는 것으로 옮기고, Space 로 고른다 */
export function pointAt(options, text = '') {
  const root = document.createElement('div'); root.id = 'room'; const foot = document.createElement('div'); foot.className = 'foot';
  if (text) { const p = document.createElement('p'); p.textContent = text; foot.append(p); }
  return new Promise((done) => {
    let cur = null; let touched = null; const ways = document.createElement('span'); ways.className = 'ways'; ways.innerHTML = '<i class="l"></i><i class="r"></i><i class="u"></i><i class="d"></i>';   // 고른 것 둘레의 화살표. 그쪽에 갈 것이 있을 때만 보인다
    const light = (b) => { if (b === cur) return; cur?.classList.remove('cur'); cur = b; b.classList.add('cur'); b.append(ways); for (const [k, d] of Object.entries(DIRS)) ways.dataset[k] = toward(...d) ? '1' : ''; };
    const all = options.map((o) => {
      const b = document.createElement('button'); b.type = 'button'; b.tabIndex = -1; b.dataset.id = o.id; b.classList.toggle('seen', !!o.seen); const name = document.createElement('span'); name.className = 'name'; name.textContent = o.text; b.append(name);
      if (o.box) { const [x, y, w, h] = o.box; b.className += ' spot'; Object.assign(b.style, { left: `${x}%`, top: `${y}%`, width: `${w}%`, height: `${h}%` }); b.classList.toggle('low', y + h > 78); const side = isPhone() ? 30 : 10; b.classList.toggle('west', x + w / 2 < side); b.classList.toggle('east', x + w / 2 > 100 - side); root.append(b); } else foot.append(b);
      let ready = !TOUCH || !o.box; b.onpointerdown = () => { ready = !TOUCH || !o.box || b === touched; touched = b; };                 // 손가락은 처음 누르면 이름이 보이고, 한 번 더 눌러야 고른다
      b.onclick = () => { if (!ready) { light(b); sfx.tick(); return; } removeEventListener('keydown', key, true); root.remove(); sfx.click(); last = o.id; done(o.id); };
      b.onpointerenter = (e) => { if (e.pointerType !== 'touch') light(b); };
      return b;
    });
    /** 그쪽에 있는 것 가운데 제일 가까운 것. 옆으로 비껴난 만큼 멀게 친다 */
    const toward = (dx, dy) => {
      const mid = (b) => { const r = b.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }; const [x, y] = mid(cur); let best = null; let far = Infinity;
      for (const b of all) { if (b === cur) continue; const [bx, by] = mid(b); const go = (bx - x) * dx + (by - y) * dy; const off = Math.abs((bx - x) * dy) + Math.abs((by - y) * dx); if (go > 4 && go + off * 2 < far) { far = go + off * 2; best = b; } }
      return best;
    };
    const key = (e) => {
      if (document.querySelector('.modal:not(.hidden)')) return;
      const dir = DIRS[{ ArrowLeft: 'l', ArrowRight: 'r', ArrowUp: 'u', ArrowDown: 'd' }[e.key]];
      if (dir) { const b = toward(...dir); if (b) { light(b); sfx.tick(); } } else if (e.key === 'Tab') { light(all[(all.indexOf(cur) + (e.shiftKey ? -1 : 1) + all.length) % all.length]); sfx.tick(); } else if (e.code === 'Space' || e.key === 'Enter') { if (!e.repeat) cur.click(); } else return;
      e.preventDefault(); e.stopImmediatePropagation();
    };
    const how = document.createElement('small'); how.textContent = tr('village.room_keys'); foot.append(how);
    root.append(foot); document.getElementById('stage').append(root); addEventListener('keydown', key, true);
    light(all.find((b) => b.dataset.id === last) ?? all[0]);
  });
}
