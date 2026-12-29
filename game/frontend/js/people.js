// 화면에 이름을 적을 때 보는 곳: 누구이고, 무슨 일을 하고, 얘기해 본 적이 있나.
import { store } from './api.js';

export const NPCS = {
  // again: 방금 하던 대화를 다시 이어 갈 때 하는 말
  sua: { name: '백수아', role: '재무팀 대리', again: '...또 물어보실 게 있으세요?' },
  boss: { name: '강태오', role: '대표', again: '더 있습니까?' },
  sunja: { name: '오순자', role: '야간 미화원', again: '…또 뭐 물어보게?' },
};
const EXTRAS = { guard: { name: '마동철', role: '야간 경비원' }, owner: { name: '탁만수', role: '국밥집 사장' }, kim: { name: '김다은', role: '재무팀 주임' } };

/** 이 사람의 {name, role, met}. 얘기해 본 적 없으면 아직 이름을 모른다 */
export function who(id) {
  const s = store.state; const p = s?.people?.[id] ?? NPCS[id] ?? EXTRAS[id]; if (!p) return null;
  return { name: p.name, role: p.role.replace(/\s*\(.*\)$/, ''), met: p.met ?? !!s?.met?.includes(id) };
}
/** 받침이 있으면 앞의 것, 없으면 뒤의 것을 붙인다: josa('민상혁', '과', '와') */
export function josa(word, a, b) { const c = word.charCodeAt(word.length - 1) - 0xac00; return word + (c >= 0 && c < 11172 && c % 28 ? a : b); }
/** 말 걸기 안내 글 */
export function talkLabel(id) { const p = who(id); return !p ? '대화하기' : p.met ? `${josa(p.name, '과', '와')} 대화하기` : `${p.role}에게 말 걸기`; }
