// 결말 뒤의 되돌아보기. 서버가 준 세 덩어리 { title, moments: [[줄, ...], ...], night: { before, talk: [{who, text}], after }, last: [줄, ...] } 를 까만 화면에 한 장씩 친다.
// 모양은 전부 이 파일에 있다. 바꿀 때는 이 파일만 갈아 끼우면 된다. lookBack() 은 다 보면 끝난다
import { api } from '../api.js';
import { sfx } from '../audio.js';
import { covered } from './kit.js';
import { strokes } from './night.js';

const LOOK = `
#lookback { position: absolute; inset: 0; z-index: 42; background: var(--night); display: grid; align-content: center; justify-content: center; gap: calc(8 * var(--u)); padding: 0 calc(60 * var(--u)); cursor: pointer; font: var(--b) / 1.6 var(--font); color: var(--ivory); word-break: keep-all; }
#lookback p { margin: 0; max-width: calc(460 * var(--u)); } #lookback .dim { color: var(--slate); } #lookback .title { font: var(--T) / 1.4 var(--font-title); }
#lookback .said { display: grid; grid-template-columns: calc(70 * var(--u)) 1fr; } #lookback .said span:first-child { color: var(--lamp); }
#lookback .later { visibility: hidden; }`;

export async function lookBack() {
  const { look } = await api.lookback().catch(() => ({})); if (!look) return;
  const { title, moments, night, last } = look;
  const pages = [[{ text: title, cls: 'title' }], ...moments.map((m) => m.map((text) => ({ text }))),
    ...(night ? [[{ text: night.before, cls: 'dim' }, ...night.talk, { text: night.after, cls: 'dim' }]] : []), last.map((text, i) => ({ text, cls: i ? 'dim' : '' }))];
  const d = document.createElement('div'); d.id = 'lookback'; const style = Object.assign(document.createElement('style'), { textContent: LOOK });
  document.getElementById('stage').append(d); let fast = false; let wake = () => {}; const wait = (ms) => new Promise((r) => { wake = r; if (ms) setTimeout(r, ms); });
  const press = (e) => { if (covered() || e.repeat || e.metaKey || e.ctrlKey || (e.type === 'keydown' && ![' ', 'Enter'].includes(e.key))) return; e.preventDefault(); e.stopPropagation(); fast = true; wake(); };
  ['keydown', 'pointerdown'].forEach((k) => addEventListener(k, press, true));
  try {
    for (const page of pages) {
      fast = false;
      const rows = page.map(({ who, text, cls = '' }) => {
        const p = document.createElement('p'); p.className = who ? 'said' : cls; const el = document.createElement('span');
        if (who) p.append(Object.assign(document.createElement('span'), { textContent: who })); p.append(el); return { p, el, text };
      });
      const put = (el, done, rest) => el.replaceChildren(done, Object.assign(document.createElement('span'), { className: 'later', textContent: rest }));
      rows.forEach(({ p, el, text }) => { put(el, '', text); p.style.visibility = 'hidden'; }); d.replaceChildren(style, ...rows.map((r) => r.p));
      for (const { p, el, text } of rows) {
        p.style.visibility = ''; const all = [...text];
        for (let i = 0; i < all.length && !fast; i++) for (const s of strokes(all[i])) { if (fast) break; put(el, all.slice(0, i).join('') + s, all.slice(i + 1).join('')); sfx.key(s === ' '); await wait(26 + Math.random() * 28); }
        el.textContent = text; if (!fast) await wait(320);
      }
      await wait(0);                                // 누를 때까지 그대로 둔다
    }
  } finally { ['keydown', 'pointerdown'].forEach((k) => removeEventListener(k, press, true)); d.remove(); }
}
