// 그림 위에서 누르기. 까만 화면에 걸린 방 그림에서 물건 자리(box, 그림의 % 로 [왼쪽, 위, 너비, 높이])를 고른다.
// 자리가 없는 것(사람, 나가기, 물음의 답)은 맨 아래에 글로 늘어놓는다. 무엇이 무슨 글을 내는지는 서버가 안다.
import { sfx } from '../audio.js';

/** options = [{id, text, box?, seen?}]. 고른 id 를 돌려준다. 화살표로 옮기고 Space 로 고른다 */
export function pointAt(options, text = '') {
  const root = document.createElement('div'); root.id = 'room'; const foot = document.createElement('div'); foot.className = 'foot';
  if (text) { const p = document.createElement('p'); p.textContent = text; foot.append(p); }
  return new Promise((done) => {
    const all = options.map((o) => {
      const b = document.createElement('button'); b.type = 'button'; b.dataset.id = o.id; b.classList.toggle('seen', !!o.seen); const name = document.createElement('span'); name.textContent = o.text; b.append(name);
      if (o.box) { const [x, y, w, h] = o.box; b.className += ' spot'; Object.assign(b.style, { left: `${x}%`, top: `${y}%`, width: `${w}%`, height: `${h}%` }); b.classList.toggle('low', y + h > 88); b.classList.toggle('west', x + w / 2 < 10); b.classList.toggle('east', x + w / 2 > 90); root.append(b); } else foot.append(b);
      b.onclick = () => { removeEventListener('keydown', key, true); root.remove(); sfx.click(); done(o.id); };
      return b;
    });
    let n = -1;
    const key = (e) => {
      if (document.querySelector('.modal:not(.hidden)')) return;
      const dir = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (dir) { n = n < 0 ? (dir > 0 ? 0 : all.length - 1) : (n + dir + all.length) % all.length; all[n].focus({ preventScroll: true }); sfx.tick(); } else if (e.code === 'Space' || e.key === 'Enter') { if (!e.repeat && n >= 0) all[n].click(); } else return;
      e.preventDefault(); e.stopImmediatePropagation();
    };
    root.append(foot); document.getElementById('stage').append(root); addEventListener('keydown', key, true);
  });
}
