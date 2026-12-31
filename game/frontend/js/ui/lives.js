// 생명칸: 전구 다섯. 몇 칸인지는 서버가 정하고(backend/app/lives.py) 여기는 보여 주기만 한다. 수상한 마을은 마을 인심이다.
// 줄어들 때는 바로 안 그린다. 상대의 반응을 다 들은 다음에 부르는 쪽이 lapse() 를 부르면 하나가 지직거리다 나간다.
// 한 칸 남으면 낮은 심장 소리가 되풀이되고, 0 이면 짧은 장면(content/scenes.json 의 over) 다음에 돌아갈 곳을 고른다.
import { tr } from '../i18n.js';
import { api, bus, store } from '../api.js';
import { bgm, sfx, stopBgm } from '../audio.js';
import { restart } from '../save.js';
import { rest } from '../stage.js';
import { witness } from '../witness/api.js';
import * as mood from '../mood.js';
import { closeDialog, say } from './dialog.js';
import { dayLine } from './day.js';
import { fadeOut } from './fx.js';
import { ico } from './kit.js';
import { dayEnd } from './night.js';
import { goHome } from './pause.js';
import { pickSlot } from './slots.js';

const FULL = 5; const HEART = 2400;      // 심장 소리 사이 (ms)
const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const own = document.createElement('div'); own.id = 'lives'; own.className = 'hidden'; document.getElementById('hud').after(own);      // 위쪽 표시가 없는 화면(심문, 장면, 목격자)에서 같은 자리에
const day = document.createElement('span'); day.className = 'date ticket'; const bulbs = document.createElement('span'); bulbs.className = 'lives'; own.append(day, bulbs);      // 며칠째인지는 목격자만 여기 적는다. 다른 사건은 #hud 에 있다
let lit = null; let pulse = 0;

const kind = () => (['witness', 'village'].includes(store.state.case) ? store.state.case : 'ipo');
function paint(n, was = n) {
  const html = `<span>${tr(`lives.${kind()}`)}</span>${Array.from({ length: FULL }, (_, i) => ico(i < n ? 'bulb' : i < was ? 'dead gone' : 'dead')).join('')}`;
  for (const el of [bulbs, document.querySelector('.hud-left .lives')]) { el.innerHTML = html; el.setAttribute('aria-label', tr('lives.left', n)); }
  lit = n; clearInterval(pulse); pulse = n === 1 ? setInterval(() => { if (!document.hidden && !store.over) sfx.heart(0.45); }, HEART) : 0;
}
const onState = ({ detail: s }) => { day.textContent = s.case === 'witness' ? dayLine(s) : ''; if (s.lives !== undefined && (lit === null || s.lives > lit)) paint(s.lives); };
bus.addEventListener('state', onState); bus.addEventListener('witness', onState);

/** 이제부터 보인다 · 치운다 */
export const showLives = (on = true) => own.classList.toggle('hidden', !on || store.state?.lives === undefined);
/** 방금 것으로 다 꺼졌나. 마지막 말을 읽을 틈을 줄 때 본다 */
export const fatal = () => store.state?.lives === 0;

/** 줄었으면 이제 끈다. 0 이면 돌아오지 않는다 (고른 데서 화면을 새로 연다) */
export async function lapse() {
  const n = store.state?.lives; if (n === undefined || lit === null || n >= lit || store.over) return;
  paint(n, lit); sfx.fizz(); await wait(800);
  if (n === 0) { await over(); await new Promise(() => {}); }
}

async function over() {
  store.over = true; const w = store.state.case === 'witness'; mood.suspend(true); stopBgm(0.6); sfx.rain(0); sfx.still();
  await fadeOut(900); closeDialog(); store.busy = true; showLives(false);
  document.querySelectorAll('#hud, #whud, #prompt, #aim, .modal').forEach((el) => el.classList.add('hidden')); document.getElementById('dialog').classList.remove('interro');
  document.getElementById('black').classList.remove('hidden'); rest(); document.getElementById('lids').className = ''; await wait(400);
  await say((await (w ? witness : api).scene(kind() === 'village' ? 'over_village' : 'over')).map((l) => ({ who: l.who, text: l.text, sfx: l.sfx, portrait: null })));
  const go = (n) => { sessionStorage.setItem(GO, n); location.reload(); };
  const off = dayEnd({ title: tr(`over.${kind()}`), sum: [], note: '', acts: [
    [tr('over.load'), async () => { const n = await pickSlot(); if (n !== null) go(n); }],
    [tr(w ? 'over.chapter' : 'over.day'), async () => { const { seen } = await api.back('dawn'); await restart(seen); go(0); }],
    [tr('go.home'), goHome]] });
  bgm('lullaby'); return off;
}

const GO = 'whiteout.go';
/** 다 꺼진 뒤에 고른 저장 칸. 있으면 첫 화면을 건너뛰고 바로 잇는다. 한 번만 */
export function chosen() { const n = sessionStorage.getItem(GO); sessionStorage.removeItem(GO); return n === null ? null : +n; }
