// 게임 중 메뉴(Esc)와 끝내기. 고르는 방법(방향키·Space·마우스)은 js/ui/kit.js 가 맡는다
import { sfx, stopBgm } from '../audio.js';
import { closeEyes } from './fx.js';
import { menu } from './kit.js';
import { keep } from '../save.js';
import { logOpen, openLog } from './log.js';
import { panel } from './panel.js';
import { openOptions, optionsOpen } from './options.js';
import { slotsOpen } from './slots.js';

const stage = document.getElementById('stage');
let el = null;
let act = {};
let leaving = false;                              // 나가는 중에 또 눌리지 않게

const m = document.createElement('div'); m.id = 'pause'; m.className = 'modal hidden';
m.innerHTML = '<div class="list"><b class="ticket">잠시 멈춤</b><button class="btn" data-do="back">계속하기</button><button class="btn" data-do="save">저장하기<kbd>⌘S</kbd></button><button class="btn" data-do="log">지난 대화</button><button class="btn" data-do="options">환경설정 · 조작법</button><button class="btn" data-do="ai">AI 모니터<kbd>P</kbd></button><button class="btn" data-do="home">메인 화면으로</button><button class="btn" data-do="quit">끝내기</button><p>여기까지 한 것은 저절로 저장된다</p></div>';
stage.append(m); if (!/Mac/.test(navigator.platform)) m.querySelector('kbd').textContent = 'Ctrl+S';
m.addEventListener('click', (e) => { const id = e.target.closest('[data-do]')?.dataset.do; if (id && !leaving) act[id](); });
menu({ on: () => !!el && !leaving && !slotsOpen() && !optionsOpen() && !logOpen(), items: () => [...m.querySelectorAll('.btn')], esc: () => { pause.close(); return true; } });

export const pause = {
  isOpen: () => !!el || slotsOpen() || optionsOpen() || logOpen(),
  open(save) { act = { back: pause.close, save, log: openLog, options: openOptions, ai: () => { pause.close(); panel.toggle(); }, home: goHome, quit }; el = m; m.classList.remove('hidden'); sfx.click(); },
  close() { el = null; m.classList.add('hidden'); },
};

/** 메인 화면으로. 새로 여는 게 제일 깨끗하다: 새로 열기 전에 자동 저장이 끝나기를 기다린다 */
export async function goHome() { if (leaving) return; leaving = true; stopBgm(0.4); await Promise.all([keep(true), closeEyes(400)]); location.reload(); }

/** 끝내기. 브라우저는 직접 연 창을 게임이 닫지 못하게 막는 일이 많다. 못 닫으면 꺼진 화면을 남기고, 아무 키나 누르면 다시 켠다 */
export async function quit() {
  if (leaving) return; leaving = true;
  stopBgm(0.4); await closeEyes(500);
  window.close();
  const off = document.createElement('div'); off.className = 'off-screen'; off.innerHTML = '<b class="ticket">게임을 껐다</b><p>이 창은 닫아도 된다</p><p class="again">다시 켜려면 아무 키나 누른다</p>'; stage.append(off);
  setTimeout(() => { const on = (e) => { e.preventDefault(); e.stopImmediatePropagation(); location.reload(); }; addEventListener('keydown', on, true); addEventListener('pointerdown', on, true); }, 500);
}
