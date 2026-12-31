// 증거 한 장을 화면 앞으로 들어 올린다: 새로 얻었을 때, 그리고 상대에게 내밀 때.
// 걷기도 대사도 막지 않는다. 그림은 부르는 쪽이 준다 (수사 수첩의 종이, 기억 수첩의 그림)
import { duck, sfx } from '../audio.js';

const el = document.getElementById('closeup'); const pic = el.querySelector('.pic'); const [tag, label] = [el.querySelector('small'), el.querySelector('b')];
const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
let turn = 0;

/** art: 캔버스나 그림(없으면 이름만), name: 증거 이름, note: 이름 위의 작은 글. ms 만큼 보여 주고 내려놓는다. away: 'book' 수첩으로 들어간다 · 'them' 상대에게 간다 */
export async function closeUp(art, name, { note = '', ms = 900, away = 'book' } = {}) {
  const me = ++turn; pic.replaceChildren(...(art ? [art] : [])); if (art) pic.style.setProperty('--cw', art.width < 100 ? art.width * 2 : art.width); tag.textContent = note; label.textContent = name;
  el.className = 'in'; sfx.lift(); duck(ms); await wait(ms); if (me !== turn) return;
  el.className = away; if (away === 'book' && art) await stow(art, me); else await wait(260); if (me === turn) el.className = 'hidden';
}
/** 수첩으로 들어간다: 오른쪽 위로 가면서 세 번 작아진다. 도트 한 칸이 늘 화면 점의 정수배라 굵기가 고르다 */
async function stow(art, me) {
  const from = art.getBoundingClientRect(); const wide = art.naturalWidth || art.width; const dot = devicePixelRatio; const big = Math.max(1, Math.round(from.width * dot / wide));
  const far = el.getBoundingClientRect().width * 0.43; const snap = (v) => Math.round(v * dot) / dot;
  for (const k of [3, 2, 1]) {
    art.style.width = `${wide * Math.max(1, Math.round(big * k / 4)) / dot}px`; art.style.translate = ''; const at = art.getBoundingClientRect();
    art.style.translate = `${snap(from.x + far * (4 - k) / 3) - at.x}px ${snap(from.y) - at.y}px`; await wait(75); if (me !== turn) return;
  }
}
