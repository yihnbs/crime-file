// 휴대폰을 세워 들었을 때의 장면. 걷는 화면과 그 위에 얹는 표시를 #scene 하나로 싸 두고, 화면보다 넓은 그 상자를 내가 있는 쪽으로 옆으로 민다.
// 눕혔을 때 #scene 은 없는 것과 같다 (css: display: contents). 크기와 자리는 css/upright.css.
import { TOUCH, isUpright } from '../touch.js';
import { roofAt, roofOpen } from '../witness/roof.js';
import { view } from '../stage.js';

if (TOUCH) {
  const stage = document.getElementById('stage'); const dialog = document.getElementById('dialog'); const roof = document.getElementById('roof'); const scene = document.createElement('div'); scene.id = 'scene';
  const game = document.getElementById('game'); game.before(scene); scene.append(game, ...['marks', 'bulbs', 'aim', 'flag', 'prompt'].map((id) => document.getElementById(id)));
  /** 지금 가운데에 둘 곳 (장면 폭의 0~1). 말하는 동안에는 상대, 걷는 동안에는 나, 옥상에서는 기억 속의 나 */
  function middle() {
    if (roofOpen()) return [roofAt()]; const v = view(); const w = v?.world; if (!w || !v.floor) return [0.5];
    const me = v.floor(w.me.x, w.me.y)[0]; if (dialog.classList.contains('hidden')) return [me]; const t = w.who(w.target?.id) ?? w.target; if (!t) return [me];
    const it = v.floor(t.x, t.y)[0]; return Math.abs(it - me) * scene.clientWidth < stage.clientWidth * 0.5 ? [it, me] : [it];      // 나란히 섰으면 둘 다 보이게
  }
  /** 장면을 얼마나 밀까. 얼굴 그림이 떠 있으면 그 옆 빈 곳에 사람이 오게 하고, 벽 쪽이라 못 비키면 얼굴을 오른쪽으로 옮긴다 */
  const face = dialog.querySelector('.portrait'); let right = false;
  function slide(wide, room) {
    let who; try { who = middle(); } catch { who = [0.5]; } if (!who.every(Number.isFinite)) who = [0.5];
    const mid = (Math.min(...who) + Math.max(...who)) / 2; const at = (x) => Math.max(room - wide, Math.min(0, x - mid * wide)); if (dialog.classList.contains('hidden') || face.classList.contains('hidden')) { if (dialog.classList.contains('hidden')) right = false; return at(room / 2); }
    const w = face.offsetWidth + 10; const half = 26; const left = at((w + room) / 2); const other = at((room - w) / 2);
    const badLeft = Math.min(...who) * wide + left < w + half; const badRight = Math.max(...who) * wide + other > room - w - half;
    if (right ? badRight && !badLeft : badLeft && !badRight) right = !right;
    return right ? other : left;
  }
  let x = null; let was = '';
  (function follow() {
    requestAnimationFrame(follow); if (!isUpright()) { x = null; return; }
    stage.classList.toggle('flat', !!view() && !view().floor);      // 심문실
    const wide = (roofOpen() ? roof : scene).clientWidth; const room = stage.clientWidth; if (!wide || wide <= room) return;
    const to = slide(wide, room); dialog.classList.toggle('face-right', right); const far = to - (x ?? to);
    x = x === null || Math.abs(far) > room || Math.abs(far) < 0.5 ? to : x + far * 0.14;                   // 부드럽게 따라온다. 장소가 바뀌면 바로 그 자리에서 시작한다
    const now = `${Math.round(x * devicePixelRatio) / devicePixelRatio}px`; if (now !== was) stage.style.setProperty('--pan', was = now);
  }());
}
