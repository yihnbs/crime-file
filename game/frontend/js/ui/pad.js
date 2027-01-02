// 손가락 단추. 왼쪽 엄지는 걷는 판, 오른쪽 엄지는 조사 · 대화 단추. 손가락으로 쓰는 기기에서만 나온다 (js/touch.js).
// 누르면 진짜 자판을 누른 것과 똑같은 신호(KeyboardEvent)를 보낸다. 그래서 걷기, 기억 속 옥상, 멍 맞추기가 자판에서 하던 그대로 움직인다.
import { TOUCH, asApp, canFull, goFull, isPhone } from '../touch.js';
import { tr } from '../i18n.js';
import { dots, ico } from './kit.js';
import { press } from './dialog.js';

const send = (type, code) => document.body.dispatchEvent(new KeyboardEvent(type, { code, key: code === 'Space' ? ' ' : code.replace('Key', '').toLowerCase().replace(/^arrow(.)/, (_, c) => `Arrow${c.toUpperCase()}`), bubbles: true, cancelable: true }));
const $ = (s) => document.querySelector(s); const seen = (s) => !!$(s) && !$(s).classList.contains('hidden');

/** 지금 무엇을 하는 화면인가: walk 걷는 중 · roof 기억 속 옥상 · fit 멍 맞추기 · '' 단추가 필요 없다 */
function mode() {
  if (seen('#fit')) return $('#fit').classList.contains('good') ? '' : 'fit'; if (seen('#roof')) return 'roof';
  if (!(seen('#hud') || seen('#whud')) || seen('#dialog') || seen('#film') || seen('#black') || $('#lids').className || $('.modal:not(.hidden), .end, #skip, #room, #bag, #seal, #phone')) return '';
  return 'walk';
}

if (TOUCH) {
  const stage = $('#stage'); const make = (cls, html = '') => Object.assign(document.createElement('div'), { className: cls, innerHTML: html });
  // ---------------------------------------------------------------- 걷는 판: 도트로 찍은 십자. 누른 쪽이 켜진다
  const ARROWS = ['.......w.......', '......www......', '.....wwwww.....', '....wwwwwww....'];
  const arm = (on) => dots(ARROWS, { w: on ? '#ffdf94' : '#a3b8ea' }).toDataURL();
  document.head.append(Object.assign(document.createElement('style'), { textContent: `:root{--arrow:url(${arm(false)});--arrow-on:url(${arm(true)})}` }));
  const pad = make('pad hidden', '<i class="u"></i><i class="l"></i><i class="r"></i><i class="d"></i>'); pad.setAttribute('aria-hidden', 'true');
  const CODE = { u: 'ArrowUp', l: 'ArrowLeft', r: 'ArrowRight', d: 'ArrowDown' }; let held = new Set(); let finger = null;
  function hold(next) {
    for (const k of held) if (!next.has(k)) send('keyup', CODE[k]); for (const k of next) if (!held.has(k)) send('keydown', CODE[k]);
    held = next; for (const i of pad.children) i.classList.toggle('on', held.has(i.className[0]));
  }
  function steer(e) {
    const r = pad.getBoundingClientRect(); const x = e.clientX - r.left - r.width / 2; const y = e.clientY - r.top - r.height / 2; const next = new Set();
    if (Math.hypot(x, y) > r.width * 0.09) { const a = Math.round(Math.atan2(y, x) / (Math.PI / 4)); if (Math.abs(a) <= 1) next.add('r'); if (Math.abs(a) >= 3) next.add('l'); if (a >= 1 && a <= 3) next.add('d'); if (a <= -1 && a >= -3) next.add('u'); }      // 여덟 쪽
    hold(next);
  }
  const drop = () => { finger = null; hold(new Set()); };
  pad.addEventListener('pointerdown', (e) => { e.preventDefault(); finger = e.pointerId; try { pad.setPointerCapture(finger); } catch { /* 못 붙들어도 판 안에서는 된다 */ } steer(e); });
  pad.addEventListener('pointermove', (e) => { if (e.pointerId === finger) steer(e); });
  for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) pad.addEventListener(t, (e) => { if (e.pointerId === finger) drop(); });
  addEventListener('blur', drop); document.addEventListener('visibilitychange', drop);

  // ---------------------------------------------------------------- 조사 · 대화 단추, 돌리기 단추
  const act = Object.assign(document.createElement('button'), { type: 'button', className: 'act hidden', tabIndex: -1 }); act.innerHTML = `<span class="lens">${ico('lens')}</span><span class="tell">${ico('tell')}</span>`; act.setAttribute('aria-label', tr('keys.act'));
  const go = () => { send('keydown', 'Space'); send('keyup', 'Space'); };
  act.onclick = go; $('#prompt').addEventListener('click', (e) => { e.stopPropagation(); go(); });
  const turn = make('turn hidden'); for (const [code, mark] of [['KeyQ', '↺'], ['KeyE', '↻']]) {
    const b = Object.assign(document.createElement('button'), { type: 'button', tabIndex: -1, textContent: mark }); b.setAttribute('aria-label', tr('fit.turn')); turn.append(b);
    b.addEventListener('pointerdown', (e) => { e.preventDefault(); try { b.setPointerCapture(e.pointerId); } catch { /* 그대로 둔다 */ } b.classList.add('on'); send('keydown', code); });
    for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) b.addEventListener(t, () => { b.classList.remove('on'); send('keyup', code); });
  }
  const hands = make(''); hands.id = 'hands'; hands.append(pad, act, turn); stage.append(hands);

  let was = null;
  setInterval(() => {
    const now = mode();
    if (now !== was) { was = now; drop(); hands.dataset.mode = now; pad.classList.toggle('hidden', !['walk', 'roof'].includes(now)); act.classList.toggle('hidden', !['walk', 'roof'].includes(now)); turn.classList.toggle('hidden', now !== 'fit'); }
    if (!now) return; const near = now === 'roof' ? $('#roof').matches('.near, .ready') || !!$('#roof p').textContent : seen('#prompt');
    act.classList.toggle('on', near); act.classList.toggle('person', now === 'walk' && seen('#aim'));
  }, 80);

  // ---------------------------------------------------------------- 대사 넘기기: 창 밖 아무 데나 눌러도 넘어간다
  document.addEventListener('click', (e) => {
    if (!seen('#dialog') || $('#dialog').matches('.offering') || !$('#dialog .talk').classList.contains('hidden') || $('.modal:not(.hidden)') || e.target.closest('button, input, #dialog .box, #black')) return;
    if (press()) e.stopPropagation();
  }, true);

  // ---------------------------------------------------------------- 세워 들었을 때, 처음 눌렀을 때
  const tip = make('', `<i></i><p>${tr('turn.ask')}</p><small>${tr('turn.lock')}</small>`); tip.id = 'turn'; document.body.append(tip); const full = () => goFull().catch(() => {});
  tip.onclick = full;
  if (canFull && !asApp) addEventListener('click', () => { if (isPhone()) full(); }, { once: true, capture: true });
}
