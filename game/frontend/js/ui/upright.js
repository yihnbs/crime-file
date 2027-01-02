// 휴대폰을 세워 들었을 때의 장면. 걷는 화면과 그 위에 얹는 표시를 #scene 하나로 싸 두고, 화면보다 넓은 그 상자를 내가 있는 쪽으로 옆으로 민다.
// 눕혔을 때 #scene 은 없는 것과 같다 (css: display: contents). 크기와 자리는 css/upright.css.
import { TOUCH, isUpright } from '../touch.js';
import { roofAt, roofOpen } from '../witness/roof.js';
import { view } from '../stage.js';

if (TOUCH) {
  const stage = document.getElementById('stage'); const dialog = document.getElementById('dialog'); const scene = document.createElement('div'); scene.id = 'scene';
  const game = document.getElementById('game'); game.before(scene); scene.append(game, ...['marks', 'bulbs', 'aim', 'flag', 'prompt'].map((id) => document.getElementById(id)));
  /** 지금 가운데에 둘 곳 (장면 폭의 0~1). 말하는 동안에는 상대, 걷는 동안에는 나, 옥상에서는 기억 속의 나 */
  function middle() {
    if (roofOpen()) return roofAt(); const v = view(); const w = v?.world; if (!w || !v.floor) return 0.5;
    const t = dialog.classList.contains('hidden') ? w.me : w.who(w.target?.id) ?? w.target ?? w.me;
    return v.floor(t.x, t.y)[0];
  }
  let x = null; let was = '';
  (function follow() {
    requestAnimationFrame(follow); if (!isUpright()) { x = null; return; }
    const wide = scene.clientWidth; const room = stage.clientWidth; if (!wide || wide <= room) return;
    let to; try { to = middle(); } catch { to = 0.5; } if (!Number.isFinite(to)) to = 0.5;
    to = Math.max(room - wide, Math.min(0, room / 2 - to * wide)); const far = to - (x ?? to);
    x = x === null || Math.abs(far) > room || Math.abs(far) < 0.5 ? to : x + far * 0.14;                   // 부드럽게 따라온다. 장소가 바뀌면 바로 그 자리에서 시작한다
    const now = `${Math.round(x * devicePixelRatio) / devicePixelRatio}px`; if (now !== was) stage.style.setProperty('--pan', was = now);
  }());
}
