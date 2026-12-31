// 저장과 이어하기. 전부 서버 DB에 남는다 (backend/app/slots.py): 자동 저장은 사건마다 하나씩(번호가 0 이하), 1~5번은 직접 저장한 순간의 판.
// 증거·증언·생명칸은 서버가 행동마다 저장하고, 여기서는 화면 쪽 일(장소, 서 있던 자리, 이미 본 물건)을 같이 보낸다.
// 저절로도 저장되므로 저장 버튼을 안 누르고 창을 닫아도 하던 데서 이어진다.
import { SPEAK, tr } from './i18n.js';
import { api, bus, store } from './api.js';
import { view } from './stage.js';
import { dayNo } from './ui/day.js';

const OLD = 'whiteout.save';     // 예전에는 브라우저에 한 칸만 남겼다. 있으면 한 번 옮겨 온다
let spot = null;                 // 낮에 마지막으로 서 있던 곳. 심문실에 있는 동안에도 기억한다
let sent = '';
const HERE = 'whiteout.here';     // 하던 중이라는 표시. 이 창에만 남는다
let left = false;
/** 스스로 나간다. 다음에 열리면 메인 화면부터 */
export function leave() { left = true; try { sessionStorage.removeItem(HERE); } catch { /* 표시가 없을 뿐이다 */ } }
/** 하던 중에 창이 저절로 새로 열렸나 (브라우저가 메모리가 모자라면 그런다). 한 번만 알려 준다 */
export function cutOff() { try { const v = sessionStorage.getItem(HERE); sessionStorage.removeItem(HERE); return !!v; } catch { return false; } }

async function call(path, method = 'GET', body = null) {
  const r = await fetch(`/api/slots${path}`, { method, keepalive: !!body, headers: { 'Content-Type': 'application/json', ...SPEAK }, body });
  if (!r.ok) throw new Error(tr('save.slots_fail')); return r.json();
}
/** 지금 판에서 남길 것 */
function shot() {
  const s = store.state; const w = view()?.world;
  if (w && !w.leaving) spot = { sid: s.sid, place: w.id, x: w.me.x, y: w.me.y, row: w.me.row, flip: w.me.flip };
  return JSON.stringify({ sid: s.sid, spot: spot?.sid === s.sid ? spot : null, seen: [...store.seen] });
}
/** 자동 저장. always 가 아니면 달라진 게 있을 때만 보낸다 */
export async function keep(always = false) {
  if (!store.state || store.over) return; if (!left) try { sessionStorage.setItem(HERE, '1'); } catch { /* 못 적으면 메인 화면부터 */ }
  const body = shot(); if (!always && body === sent) return;
  sent = body; try { await call('/0', 'PUT', body); } catch { sent = ''; }
}
/** 다 꺼진 뒤 오늘 처음으로 되돌린 판을 자동 저장에 맞춰 적는다. 서 있던 자리는 잊는다 */
export const restart = (seen) => call('/0', 'PUT', JSON.stringify({ sid: store.sid, spot: null, seen }));
/** n번 칸에 저장한다. 못 하면 오류 */
export const saveTo = (n) => call(`/${n}`, 'PUT', shot());

/** 차 있는 칸들 {count, slots: [{n, case, spot, seen, time, state}]}. n 이 0 이하면 그 사건의 자동 저장이고, 가장 최근 것이 먼저다. 저장할 때는 0번으로 보내면 서버가 사건에 맞는 칸에 넣는다 */
export async function slots() {
  try {
    let got = await call(''); const old = localStorage.getItem(OLD);
    if (old && !got.slots.some((s) => s.n <= 0)) { const { sid, spot, seen } = JSON.parse(old); await call('/0', 'PUT', JSON.stringify({ sid, spot, seen })).catch(() => {}); got = await call(''); }
    if (old) localStorage.removeItem(OLD);
    return got;
  } catch (e) { console.warn(e); return { count: 5, slots: [] }; }
}
/** 처음부터 다시 하기 전에, 하던 판 d 를 n번 칸에 옮겨 둔다. 못 하면 오류 */
export const putAside = (n, d) => call(`/${n}`, 'PUT', JSON.stringify({ sid: d.sid, spot: d.spot, seen: d.seen }));
/** n번 칸을 비운다 */
export const erase = (n) => call(`/${n}`, 'DELETE', '{}');
/** n번 칸의 판을 꺼내 온다. 칸은 그대로 남는다 */
export const loadFrom = (n) => call(`/${n}/load`, 'POST', '{}');

/** 저장된 판으로 돌아간다 */
export function resume(d) { spot = d.spot && { ...d.spot, sid: d.sid }; store.seen = new Set(d.seen); api.resume(d.sid, d.state); }

export const CASE = { ipo: tr('case.ipo'), witness: tr('case.witness'), village: tr('case.village') };
/** 첫 화면의 「이어하기」 옆: 사건 이름과 며칠째인지 (상장 전야 2일차) */
export function dayOf({ state: s }) { return `${CASE[s.case] ?? CASE.ipo} ${tr('save.only_day', dayNo(s))}`; }
/** 어디까지 했나: 1일차 낮 · 증거 5 */
export function about({ state: s }) {
  if (s.case === 'witness') return tr('save.witness', s.clues.filter((c) => c.kind === 'memory').length);
  if (s.case === 'village') return tr('save.village', tr(`village.day.${s.day}`), s.clues.length);
  const part = s.beat ? tr(s.beat.kind === 'end' ? 'save.end' : s.beat.kind === 'night' || s.beat.time === 'night' ? 'save.night' : 'save.day') : s.phase === 'day' ? tr('save.day') : s.can_interrogate || s.interro ? tr('save.night') : tr('save.end');
  return tr('save.ipo', s.day, part, s.clues.length);
}
export function clock(time) { const d = new Date(time); return tr('save.clock', d.getMonth() + 1, d.getDate(), String(d.getHours()).padStart(2, '0'), String(d.getMinutes()).padStart(2, '0')); }

['state', 'witness'].forEach((n) => bus.addEventListener(n, () => keep(true)));
setInterval(keep, 5000);
addEventListener('pagehide', () => keep(true));
