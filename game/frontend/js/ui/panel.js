// AI 패널: 플레이 중에는 감정·행동·게이지·기억 검색 건수만 보여 준다 (속마음·비밀은 안 보임).
import { ai, bus } from '../api.js';

/** AI 가 지금 어떤지, 화면에 적는 말 */
export const AI_SAID = { off: 'AI 꺼짐 · 인물이 정해진 대본으로 답한다', lost: 'AI 연결 끊김 · 다시 말을 걸면 또 이어 본다' };
const MOOD = { normal: '평온', nervous: '초조', worried: '걱정', angry: '화남', shocked: '놀람', sad: '슬픔', sweat: '진땀' };
const LIVE = { off: '꺼짐', ready: '대기 중', on: '연결됨', lost: '끊김' };
const el = document.getElementById('panel'); const live = el.querySelector('.live');
const body = el.querySelector('.panel-body');
const steps = [...el.querySelectorAll('.flow span')];

function delta(v) {
  if (!v) return '<span class="delta">±0</span>';
  return `<span class="delta ${v > 0 ? 'up' : 'down'}">${v > 0 ? '+' : ''}${v}</span>`;
}

const gauge = (v, cls = '') => `<div class="gauge ${cls}"><i style="--v:${v}"></i></div>`;
function mindRow(r) {
  if (r.bar !== undefined) {
    const cls = r.bad ? 'bad' : r.k === '체면' ? 'face' : '';
    return `<div class="prow mind"><span>${r.k}</span>${gauge(r.bar, cls)}<span>${r.bar} ${delta(r.d)}</span></div>`;
  }
  return `<div class="prow mind"><span>${r.k}</span><span>${r.v}</span></div>`;
}

/** 켜짐·꺼짐 표시. 아직 아무하고도 얘기 안 했으면 무엇이 보일지 적어 둔다 */
let used = false; const P = (text) => Object.assign(document.createElement('p'), { textContent: text });
function status() {
  live.textContent = LIVE[ai.state]; live.className = `live ${ai.state}`; el.querySelector('.flow').classList.toggle('idle', ai.state === 'off'); if (used) return;
  body.replaceChildren(P(ai.state === 'off' ? 'AI 키가 없어서 인물이 정해진 대본으로 답한다. 직접 친 말은 가장 가까운 이야깃거리로 알아듣는다.' : ai.state === 'lost' ? `AI 에 닿지 못했다: ${ai.why ?? '까닭을 모른다'}.` : '인물에게 말을 걸면, AI 가 무엇을 떠올리고 어떻게 대답을 골랐는지 여기 보인다.'), ...(ai.state !== 'off' && ai.model ? [P(ai.model)] : []));
}
bus.addEventListener('ai', status); status();
const ENGINE = (e) => (/^mock/.test(e) ? '대본' : e.replace(/^claude/, 'Claude'));

export const panel = {
  isOpen: () => !el.classList.contains('hidden'),
  /** 떠올리기: 친 말과 가까운 기억들 (벡터 검색 결과) */
  trace(word, rows) {
    used = true;
    const p = document.createElement('div'); p.className = 'prow'; p.innerHTML = '<b></b><span>기억 검색 (VectorDB)</span>'; p.firstChild.textContent = word;
    body.innerHTML = rows.map((r) => `<div class="prow"><span>${r.name}</span>${gauge(Math.round(r.score * 100))}<span>${r.score.toFixed(2)}</span></div>`).join(''); body.prepend(p);
  },
  toggle() { el.classList.toggle('hidden'); },
  show(p) {
    if (!p) return; used = true;
    steps.forEach((s, i) => {
      s.classList.remove('on');
      setTimeout(() => s.classList.add('on'), 90 * i);
      setTimeout(() => s.classList.remove('on'), 90 * i + 700);
    });
    body.innerHTML = `
      <div class="prow"><b>${p.npc}</b><span>${ENGINE(p.engine)}</span></div>
      <div class="prow"><span>감정</span><span>${MOOD[p.emotion] ?? p.emotion}</span></div>
      <div class="prow"><span>행동</span><span>${p.action}</span></div>
      <div class="prow"><span>신뢰</span>${gauge(p.trust)}<span>${p.trust} ${delta(p.trust_delta)}</span></div>
      <div class="prow"><span>경계</span>${gauge(p.suspicion, 'sus')}<span>${p.suspicion} ${delta(p.suspicion_delta)}</span></div>
      ${(p.mind || []).map(mindRow).join('')}
      <div class="prow"><span>떠올린 기억 (VectorDB)</span><span>${p.memories_used}건</span></div>
      <div class="prow"><span>비밀 누설 검증 재시도</span><span>${p.retries}회</span></div>`;
  },
};
