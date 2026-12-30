// 작은 연출: 알림, 모순 쾅, 화면 흔들림.
import { tr } from '../i18n.js';
import { bgm, hush, sfx, stopBgm } from '../audio.js';
import { settings } from '../settings.js';
import { view } from '../stage.js';
import { ico, letters } from './kit.js';
import { closeUp } from './closeup.js';
import { notebook } from './notebook.js';

const stage = document.getElementById('stage');
const toastBox = document.getElementById('toast');
const bangEl = document.getElementById('bang');

const ICON = { clue: 'pin', warn: 'bang', note: 'quill', place: 'spot', save: 'disk' };
/** 알림. kind: clue 증거 · note 증언 · warn 안 되는 일 · place 장소 이름 · save 저장 */
export function toast(msg, kind = '') {
  const d = document.createElement('div');
  d.className = `${kind === 'place' ? 'ticket' : 'strip'} ${kind}`; d.innerHTML = ICON[kind] ? ico(ICON[kind]) : ''; d.append(msg);
  toastBox.appendChild(d);
  setTimeout(() => d.remove(), 3300);
}

/** 새 증거 알림. 이미 알린 것은 건너뛴다 → 부검처럼 여러 개가 한꺼번에 들어오면 수첩을 통째로 넘겨도 새것만 나온다.
 *  quiet: 알리지 않고 아는 것으로만 적어 둔다 (처음부터 수첩에 있던 증거) */
const told = new Set();
let first = true; export const INTO = () => { const t = first ? tr('fx.kept_first') : tr('fx.kept'); first = false; return t; };   // 처음 얻었을 때만 꺼내 보는 법을 같이 알려 준다
export function tellClues(clues, quiet = false) {
  const fresh = clues.filter((c) => !told.has(c.name)); fresh.forEach((c) => told.add(c.name)); if (quiet) return;
  if (fresh.length === 1) closeUp(notebook.picture(fresh[0].id), fresh[0].name, { note: INTO(), ms: 1700 });   // 하나면 눈앞에 들어 보이고, 여럿이면 줄로 알린다
  else fresh.forEach((c) => toast(tr('fx.kept_name', c.name), 'clue'));
}

export function shake() {
  stage.style.setProperty('--shake', settings.get('shake'));
  stage.classList.remove('shake');
  void stage.offsetWidth;
  stage.classList.add('shake');
  view()?.shake?.();
}

const lids = document.getElementById('lids');
{ // 눈꺼풀 가장자리: 가운데가 처진 곡선을 두 칸짜리 계단으로
  const N = 40; const p = ['0 0', '100% 0']; for (let i = N; i > 0; i--) { const y = `calc(100% - ${2 * Math.round(8 * ((2 * i - 1) / N - 1) ** 2)} * var(--u))`; p.push(`${(i * 100) / N}% ${y}`, `${((i - 1) * 100) / N}% ${y}`); }
  lids.style.setProperty('--lash', `polygon(${p.join(',')})`);
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function lid(state, ms) {
  lids.style.setProperty('--lid', `${ms}ms`);
  lids.className = state;
  return sleep(ms);
}

/** 눈 감기: 위아래 눈꺼풀이 닫힌다 */
export function closeEyes(ms = 450) { return lid('shut', ms); }

/** 눈 뜨기: 반쯤 떴다가 한 번 깜빡이고 완전히 뜬다 */
export async function openEyes() {
  await lid('half', 520);
  await sleep(160);
  await lid('shut', 160);
  await sleep(120);
  await lid('', 620);
}

/** 장소·시간 전환: 감았다가 (그 사이에 change 실행) 다시 뜬다 */
export async function blink(change) {
  await closeEyes();
  await sleep(250);
  if (change) await change();
  await openEyes();
}

/** 조작 안내: 화면 아래에 [키, 하는 일] 을 늘어놓는다. 한 번 걸어 보고 한 번 조사하거나 말을 걸어 볼 때까지 남아 있는다 */
export function keysBar(list, ms = 7000) {
  const d = document.createElement('div'); d.id = 'keys'; d.innerHTML = list.map(([k, t]) => `<kbd>${k}</kbd><em>${t}</em>`).join(''); document.getElementById('keys')?.remove(); stage.append(d);
  const me = () => view()?.world?.me; const [x, y] = [me()?.x, me()?.y]; const born = performance.now(); let walked = false; let acted = false; const talk = document.getElementById('dialog');
  const look = setInterval(() => {
    const m = me(); walked ||= !!m && Math.hypot(m.x - x, m.y - y) > 16; acted ||= !talk.classList.contains('hidden'); if (d.isConnected && !(walked && acted && performance.now() - born > ms)) return;
    clearInterval(look); d.classList.add('bye'); setTimeout(() => d.remove(), 600);
  }, 300);
}

const SHOUT = tr('fx.clash'); const drawn = {};
const shout = (text) => (drawn[text] ||= letters(text, { k: 3 }).then((c) => { c.style.setProperty('--w', c.width); return c; })); shout(SHOUT);   // 처음 외칠 때 늦지 않게 미리 찍어 둔다
export function bang(text = SHOUT) {
  bangEl.setAttribute('aria-label', text); shout(text).then((c) => bangEl.replaceChildren(c));
  bangEl.classList.remove('hidden');
  shake();
  setTimeout(() => bangEl.classList.add('hidden'), 1400);
}

/** 모순 발견. 하나씩 차례로: 멈춤 0.10 → 다가감 0.28 → 불이 꺼짐 0.20 → 쾅, 흔들림 0.34 → 음악 (다 합쳐 0.92초).
 *  id = 거짓말이 들통난 사람, cut = 멈춤이 풀리는 순간 부를 것 (대화창 걷기).
 *  카메라가 도착하기를 기다리지 않고 시간으로만 넘어가므로, 도중에 무엇을 눌러도 막히지 않는다 */
export async function clash(id, cut) {
  const v = view();
  hush(100); stopBgm(0.03); v?.freeze?.(true); stage.classList.add('freeze'); await sleep(100);
  stage.classList.remove('freeze'); v?.freeze?.(false); cut?.();
  sfx.rush(); v?.focus?.(id, 'close'); await sleep(280);
  sfx.snap(); v?.light?.('shock', id); await sleep(200);
  sfx.bang(); bang(); await sleep(340);
  bgm('tension', 0.35);
}
