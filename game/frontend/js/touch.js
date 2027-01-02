// 휴대폰과 태블릿. 손가락으로 쓰는 기기인지, 화면이 얼마나 작은지, 자판이 어디까지 올라왔는지를 <html> 에 적어 준다. 모양은 css/touch.css, 손가락 단추는 js/ui/pad.js.
//  touch   손가락으로 쓰는 기기. 컴퓨터에서는 안 붙어서 아무것도 안 바뀐다 (주소 끝에 ?touch=1 · ?touch=0 을 붙이면 컴퓨터에서도 켜고 끌 수 있다)
//  phone   도트 한 칸이 아주 작은 화면. 글씨와 단추를 도트 칸이 아니라 손가락과 눈에 맞춘다
//  upright 휴대폰을 세워 들었다 (모양은 css/upright.css, 장면이 나를 따라오는 것은 js/ui/upright.js) · typing 글을 치는 중 · keyed 진짜 자판의 방향키를 썼다
//  --vw --vh 화면 크기 · --see-top --see-low 글을 치는 동안 자판에 안 가린 자리 (무대의 위끝 · 아래끝에서 잰다)
const want = new URLSearchParams(location.search).get('touch');
export const TOUCH = want ? want === '1' : matchMedia('(pointer: coarse)').matches;
const root = document.documentElement; const see = window.visualViewport;
export const isPhone = () => root.classList.contains('phone');
export const isUpright = () => root.classList.contains('upright');

// ------------------------------------------------------------------ 전체 화면
/** 아이폰의 사파리는 웹 페이지의 전체 화면을 안 받아 준다. 대신 홈 화면에 추가하면 앱처럼 열린다 (manifest.json) */
export const canFull = !!(document.fullscreenEnabled && root.requestFullscreen);
export const asApp = navigator.standalone === true || matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches;
/** 전체 화면으로 바꾼다. 못 하는 브라우저에서는 그대로 둔다. 가로로 붙들어 두지 않는다: 세워서도 눕혀서도 한다 */
export async function goFull() {
  if (canFull && !document.fullscreenElement) await root.requestFullscreen({ navigationUI: 'hide' });
}

if (TOUCH) {
  root.classList.add('touch'); const stage = document.getElementById('stage');
  let W = 0; let H = 0; let field = null; let risen = false;             // risen = 이번에 자판이 올라온 것을 봤다
  function fit() {
    const w = document.body.clientWidth; const h = document.body.clientHeight;
    if (!(field && w === W && h < H)) {                                 // 자판이 화면을 줄이는 브라우저에서도 치는 동안 무대는 그대로 둔다
      W = w; H = h; root.style.setProperty('--vw', `${W}px`); root.style.setProperty('--vh', `${H}px`);
      const short = Math.min(W, H); const long = Math.max(W, H); const up = H > W && W < 600; root.classList.toggle('phone', up || Math.min(long, short * 16 / 9) / 640 < 1.25); root.classList.toggle('upright', up);
    }
    spot();
  }
  /** 자판에 안 가린 자리를 잰다. 자판 높이를 안 알려 주는 브라우저도 있어서, 휴대폰은 알기 전까지 아래 절반이 가렸다고 친다 */
  function spot() {
    if (!field) return; const s = stage.getBoundingClientRect(); const top = see?.offsetTop ?? 0; const tall = Math.min(see?.height ?? H, document.body.clientHeight); const up = H - tall > 90;
    if (up) risen = true; else if (risen) { field.blur(); return; }       // 자판만 내렸다 (안드로이드의 뒤로 가기)
    const low = up ? top + tall : top + H * (isPhone() ? 0.44 : 1);
    root.style.setProperty('--see-top', `${Math.round(top - s.top)}px`); root.style.setProperty('--see-low', `${Math.round(s.bottom - low)}px`);
  }
  const isField = (e) => e?.matches?.('input.field');
  addEventListener('focusin', (e) => { if (!isField(e.target)) return; field = e.target; risen = false; root.classList.add('typing'); spot(); });
  addEventListener('focusout', (e) => { if (!isField(e.target)) return; field = null; root.classList.remove('typing'); scrollTo(0, 0); setTimeout(fit, 300); });      // 자판이 다 내려간 뒤에 잰다. 덜 내려갔을 때 재면 세운 폰을 눕힌 줄 안다
  // 글 치는 칸 밖을 누르면 자판이 내려간다
  addEventListener('pointerdown', (e) => { if (field && !e.target.closest('input, button')) field.blur(); }, true);
  addEventListener('resize', fit); addEventListener('orientationchange', () => { field?.blur(); setTimeout(fit, 250); }); see?.addEventListener('resize', spot); see?.addEventListener('scroll', spot);
  addEventListener('keydown', (e) => { if (e.isTrusted && /^(Arrow|Tab)/.test(e.code)) root.classList.add('keyed'); }, true); addEventListener('touchstart', () => root.classList.remove('keyed'), { capture: true, passive: true });
  // 꾹 누르면 뜨는 메뉴, 두 손가락 확대
  addEventListener('contextmenu', (e) => { if (!isField(e.target)) e.preventDefault(); }); addEventListener('gesturestart', (e) => e.preventDefault());
  for (const i of document.querySelectorAll('input.field')) { i.setAttribute('autocapitalize', 'off'); i.setAttribute('autocorrect', 'off'); i.spellcheck = false; i.enterKeyHint = i.closest('#laptop') ? 'search' : 'send'; }
  fit();
}
