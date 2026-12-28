// AI 패널: 플레이 중에는 감정·행동·게이지·기억 검색 건수만 보여 준다 (속마음·비밀은 안 보임).
const el = document.getElementById('panel');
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

export const panel = {
  isOpen: () => !el.classList.contains('hidden'),
  /** 떠올리기: 친 말과 가까운 기억들 (벡터 검색 결과) */
  trace(word, rows) {
    const p = document.createElement('div'); p.className = 'prow'; p.innerHTML = '<b></b><span>기억 검색 (VectorDB)</span>'; p.firstChild.textContent = word;
    body.innerHTML = rows.map((r) => `<div class="prow"><span>${r.name}</span>${gauge(Math.round(r.score * 100))}<span>${r.score.toFixed(2)}</span></div>`).join(''); body.prepend(p);
  },
  toggle() { el.classList.toggle('hidden'); },
  show(p) {
    if (!p) return;
    steps.forEach((s, i) => {
      s.classList.remove('on');
      setTimeout(() => s.classList.add('on'), 90 * i);
      setTimeout(() => s.classList.remove('on'), 90 * i + 700);
    });
    body.innerHTML = `
      <div class="prow"><b>${p.npc}</b><span>엔진: ${p.engine}</span></div>
      <div class="prow"><span>감정</span><span>${p.emotion}</span></div>
      <div class="prow"><span>행동</span><span>${p.action}</span></div>
      <div class="prow"><span>신뢰</span>${gauge(p.trust)}<span>${p.trust} ${delta(p.trust_delta)}</span></div>
      <div class="prow"><span>경계</span>${gauge(p.suspicion, 'sus')}<span>${p.suspicion} ${delta(p.suspicion_delta)}</span></div>
      ${(p.mind || []).map(mindRow).join('')}
      <div class="prow"><span>떠올린 기억 (VectorDB)</span><span>${p.memories_used}건</span></div>
      <div class="prow"><span>비밀 누설 검증 재시도</span><span>${p.retries}회</span></div>`;
  },
};
