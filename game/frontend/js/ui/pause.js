// 게임 중 메뉴(Esc)와 끝내기. 고르는 방법(방향키·Space·마우스)은 js/ui/kit.js 가 맡는다
import { tr } from '../i18n.js';
import { sfx, stopBgm } from '../audio.js';
import { fadeOut } from './fx.js';
import { menu } from './kit.js';
import { keep, leave } from '../save.js';
import { logOpen, openLog } from './log.js';
import { panel } from './panel.js';
import { openOptions, optionsOpen } from './options.js';
import { slotsOpen } from './slots.js';

const stage = document.getElementById('stage');
let el = null;
let act = {};
let leaving = false;                              // 나가는 중에 또 눌리지 않게

const m = document.createElement('div'); m.id = 'pause'; m.className = 'modal hidden';
m.innerHTML = `<div class="list"><b class="ticket">${tr('pause.title')}</b><button class="btn" data-do="back">${tr('pause.back')}</button><button class="btn" data-do="save">${tr('pause.save')}<kbd>⌘S</kbd></button><button class="btn" data-do="log">${tr('pause.log')}</button><button class="btn" data-do="options">${tr('pause.options')}</button><button class="btn" data-do="ai">${tr('pause.ai')}<kbd>P</kbd></button><button class="btn" data-do="home">${tr('go.home')}</button><button class="btn" data-do="quit">${tr('go.quit')}</button><p>${tr('pause.note')}</p></div>`;
stage.append(m); if (!/Mac/.test(navigator.platform)) m.querySelector('kbd').textContent = 'Ctrl+S';
m.addEventListener('click', (e) => { const id = e.target.closest('[data-do]')?.dataset.do; if (id && !leaving) act[id](); });
menu({ on: () => !!el && !leaving && !slotsOpen() && !optionsOpen() && !logOpen(), items: () => [...m.querySelectorAll('.btn')], esc: () => { pause.close(); return true; } });

export const pause = {
  isOpen: () => !!el || slotsOpen() || optionsOpen() || logOpen(),
  open(save) { act = { back: pause.close, save, log: openLog, options: openOptions, ai: () => { pause.close(); panel.toggle(); }, home: goHome, quit }; el = m; m.classList.remove('hidden'); sfx.click(); },
  close() { el = null; m.classList.add('hidden'); },
};

/** 메인 화면으로. 새로 여는 게 제일 깨끗하다: 새로 열기 전에 자동 저장이 끝나기를 기다린다 */
export async function goHome() { if (leaving) return; leaving = true; stopBgm(0.4); await Promise.all([keep(true), fadeOut(400)]); leave(); location.reload(); }

/** 끝내기. 브라우저는 직접 연 창을 게임이 닫지 못하게 막는 일이 많다. 못 닫으면 꺼진 화면을 남기고, 아무 키나 누르면 다시 켠다 */
export async function quit() {
  if (leaving) return; leaving = true;
  stopBgm(0.4); await Promise.all([keep(true), fadeOut()]); leave();
  window.close();
  const off = document.createElement('div'); off.className = 'off-screen'; off.innerHTML = `<b class="ticket">${tr('pause.off')}</b><p>${tr('pause.off_close')}</p><p class="again">${tr('pause.off_again')}</p>`; stage.append(off);
  setTimeout(() => { const on = (e) => { e.preventDefault(); e.stopImmediatePropagation(); location.reload(); }; addEventListener('keydown', on, true); addEventListener('pointerdown', on, true); }, 500);
}
