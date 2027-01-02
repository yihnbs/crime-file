// 소문이 도는 동안 (backend 의 rumor.py). 누가 누구에게 갈지는 서버가 한 사람씩 알려 준다. 나는 그동안 걸어 다니고, 가까이 가야 말이 들린다.
import { api, store } from '../api.js';
import { closeDialog, overhear, tale } from '../ui/dialog.js';
import { view } from '../stage.js';

const EAR = 58;                  // 이만큼 가까우면 들린다 (칸)
const TICK = 100;
const nap = (ms) => new Promise((r) => { setTimeout(r, ms); });

/** 한 사람이 말하는 동안. 다 들을 틈을 주고 끝낸다. 멀어지면 안 들리고, 다시 다가가면 마저 들린다 */
async function murmur(w, { who, to, name, line }) {
  const pair = [w.who(who), w.who(to)]; const need = 2200 + line.length * 90; let heard = 0; let on = false;
  pair[0].mutter = true;
  for (let t = 0; heard ? heard < need && t < need * 2.5 : t < 7000; t += TICK) {
    const near = pair.some((n) => Math.hypot(n.x - w.me.x, n.y - w.me.y) < EAR);
    if (near !== on) { on = near; overhear(on && { id: who, name, text: line }); if (on) view()?.focus?.(who, 'talk'); else view()?.release?.(); }
    if (on) heard += TICK;
    await nap(TICK);
  }
  pair[0].mutter = false; if (on) { overhear(null); view()?.release?.(); }
}

export async function gossip(ask) {
  const w = view()?.world; closeDialog(); w.mute = true; w.roam.loose(true); store.busy = false;
  const turn = (n) => { const p = api.answer(ask.at, n); p.catch(() => {}); return p; };      // 걷고 말하는 동안 다음 사람이 미리 정한다
  try {
    for (let n = 0, next = turn(0); next; n++) {
      const { hop } = await next; if (!hop || hop.keep) break;
      next = hop.over ? null : turn(n + 1);
      if (hop.to === 'me') { store.busy = true; await w.approach(hop.who); w.face(hop.who); await tale([{ id: hop.who, who: hop.name, text: hop.line }]); break; }
      await w.roam.visit(hop.who, hop.to); await murmur(w, hop); w.roam.part(hop.who, hop.to);
    }
  } finally { w.mute = false; w.roam.loose(false); store.busy = true; }
  await api.answer(ask.at, 'end');
}
