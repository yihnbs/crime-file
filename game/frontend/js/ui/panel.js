// AI 패널: 플레이 중에는 감정·행동·게이지·기억 검색 건수만 보여 준다 (속마음·비밀은 안 보임).
import { tr } from '../i18n.js';
import { ai, bus } from '../api.js';

/** AI 가 지금 어떤지, 화면에 적는 말 */
export const AI_SAID = { off: tr('panel.off_note'), lost: tr('panel.lost_note') };
const MOOD = { normal: tr('mood.normal'), nervous: tr('mood.nervous'), worried: tr('mood.worried'), angry: tr('mood.angry'), shocked: tr('mood.shocked'), sad: tr('mood.sad'), sweat: tr('mood.sweat') };
const LIVE = { off: tr('live.off'), ready: tr('live.ready'), on: tr('live.on'), lost: tr('live.lost') };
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
    const cls = r.bad ? 'bad' : r.id === 'face' ? 'face' : '';
    return `<div class="prow mind"><span>${r.k}</span>${gauge(r.bar, cls)}<span>${r.bar} ${delta(r.d)}</span></div>`;
  }
  return `<div class="prow mind"><span>${r.k}</span><span>${r.v}</span></div>`;
}

/** 켜짐·꺼짐 표시. 아직 아무하고도 얘기 안 했으면 무엇이 보일지 적어 둔다 */
let used = false; const P = (text) => Object.assign(document.createElement('p'), { textContent: text });
function status() {
  live.textContent = LIVE[ai.state]; live.className = `live ${ai.state}`; el.querySelector('.flow').classList.toggle('idle', ai.state === 'off'); if (used) return;
  body.replaceChildren(P(ai.state === 'off' ? tr('panel.no_key') : ai.state === 'lost' ? tr('panel.cannot', ai.why ?? tr('panel.why_unknown')) : tr('panel.empty')), ...(ai.state !== 'off' && ai.model ? [P(ai.model)] : []));
}
bus.addEventListener('ai', status); status();
const ENGINE = (e) => (/^mock/.test(e) ? tr('panel.script') : e.replace(/^claude/, 'Claude'));

export const panel = {
  isOpen: () => !el.classList.contains('hidden'),
  /** 떠올리기: 친 말과 가까운 기억들 (벡터 검색 결과) */
  trace(word, rows) {
    used = true;
    const p = document.createElement('div'); p.className = 'prow'; p.innerHTML = `<b></b><span>${tr('panel.trace')}</span>`; p.firstChild.textContent = word;
    body.innerHTML = rows.map((r) => `<div class="prow"><span>${r.name}</span>${gauge(Math.round(r.score * 100))}<span>${r.score.toFixed(2)}</span></div>`).join(''); body.prepend(p);
  },
  /** 형사가 혼자 한 수사: 어떤 도구로 무엇을 찾았고, 나를 얼마나 믿게 됐나 */
  dug(d) {
    if (!d.steps.length) return; used = true;
    const row = (cls, ...cells) => { const e = document.createElement('div'); e.className = `prow ${cls}`; e.append(...cells.map((c) => Object.assign(document.createElement('span'), { textContent: c }))); return e; };
    const trust = document.createElement('div'); trust.className = 'prow'; trust.innerHTML = `<span>${tr('det.belief')}</span>${gauge(d.belief)}<span>${d.belief} ${delta(d.delta)}</span>`;
    body.replaceChildren(row('dug', tr('det.alone', d.runs)),
      ...d.steps.flatMap((s) => [row('mind', s.who ? tr('det.tool.ask_person', s.who) : tr(`det.tool.${s.tool}`), tr('panel.count', s.count)), ...s.found.slice(0, 1).map((f) => row('quote', f))]),
      trust, ...(d.note ? [row('quote', d.note)] : []));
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
      <div class="prow"><span>${tr('panel.emotion')}</span><span>${MOOD[p.emotion] ?? p.emotion}</span></div>
      <div class="prow"><span>${tr('panel.action')}</span><span>${p.action}</span></div>
      <div class="prow"><span>${tr('panel.trust')}</span>${gauge(p.trust)}<span>${p.trust} ${delta(p.trust_delta)}</span></div>
      <div class="prow"><span>${tr('panel.guard')}</span>${gauge(p.suspicion, 'sus')}<span>${p.suspicion} ${delta(p.suspicion_delta)}</span></div>
      ${(p.mind || []).map(mindRow).join('')}
      <div class="prow"><span>${tr('panel.memories')}</span><span>${tr('panel.count', p.memories_used)}</span></div>
      <div class="prow"><span>${tr('panel.retries')}</span><span>${tr('panel.times', p.retries)}</span></div>`;
  },
};
