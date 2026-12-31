// 헤맬 때 한 줄: 새로 알아낸 것 없이 3분을 돌아다녔으면 상장 전야는 선배의 문자, 다른 사건은 내 혼잣말이 온다.
// 정해진 글이고(서버의 must) 장소나 사람 이름까지만 말한다. AI 는 안 쓴다. 환경설정에서 끌 수 있다
import { tr } from './i18n.js';
import { store } from './api.js';
import { sfx } from './audio.js';
import { settings } from './settings.js';
import { ico } from './ui/kit.js';

const LOST = new URLSearchParams(location.search).get('lost') || 180;      // 초. 시험할 때만 주소로 줄인다
let still = 0; let last = '';
/** walking 지금 돌아다니는 중인가, calm 지금 띄워도 되나, ask 서버에 한 줄을 부탁한다 */
export function watchLost({ walking, calm, ask }) {
  setInterval(async () => {
    const s = store.state; if (!s || !walking() || document.hidden || !settings.get('nudge')) return;
    const now = [s.sid, s.case, s.beat?.id, s.chapter, s.clues.length, s.testimonies.length].join(); if (now !== last) { last = now; still = 0; return; }
    if (++still < LOST || !calm()) return; still = 0;
    const { text } = await ask().catch(() => ({})); if (text) show(text, s.case === 'witness' || s.case === 'village' ? null : tr('who.senior'));
  }, 1000);
}
function show(text, from) {
  document.getElementById('nudge')?.remove(); const d = document.createElement('div'); d.id = 'nudge'; d.className = 'strip'; d.setAttribute('role', 'status'); d.innerHTML = ico(from ? 'phone' : 'tell');
  if (from) { d.append(Object.assign(document.createElement('b'), { textContent: from })); sfx.buzz(); } d.append(text); document.getElementById('stage').append(d); setTimeout(() => d.remove(), 9000);
}
