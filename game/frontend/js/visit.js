// 인물이 스스로 찾아온다. 얘기를 끝내고 돌아서면 뒤에서 그 사람이 무엇을 할지 정하고 (backend/app/moves.py),
// 누가 오기로 했으면 내 발이 멈추고, 멀리 있던 그 사람이 걸어와서 말을 건다.
import { store } from './api.js';
import { sfx } from './audio.js';

const CALM = 1.2;               // 내가 이만큼은 혼자 걷고 난 다음에 온다. 대화가 끝나자마자 덮치지 않게 (초)
const SEEN = 90;                // 이쯤 떨어져 있던 사람이 먼저 본 사람이 된다. 걸어오는 것이 보이게 (맵의 칸)
const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
let turn = 0;

/** npc 와 얘기가 끝났다. world() 지금 걷는 세계, free() 지금 불러 세워도 되나, act(할 일) 그동안 다른 일을 막고 한다,
    move(npc, 둘레 사람) · take() 서버에 묻고 받는 것, talk(id, 첫마디, 내 혼잣말) 그 사람과의 대화창 */
export async function afterTalk(npc, { world, free, act, move, take, talk }) {
  const at = () => `${store.sid} ${store.state?.beat?.id ?? store.state?.chapter}`; const mine = ++turn; const was = at();
  const me = world()?.me; const far = (n) => Math.hypot(n.x - me.x, n.y - me.y);
  const near = (world()?.cast ?? []).filter((n) => n.r && n.id !== npc && !n.tail).sort((a, b) => Math.abs(far(a) - SEEN) - Math.abs(far(b) - SEEN)).map((n) => n.id);
  let r; try { r = await move(npc, near); } catch { return; }      // 못 정했으면 아무 일도 없다
  if (!r.some) return;
  const ready = () => free() && world()?.calm > CALM && (!r.who || world().who(r.who));
  while (!ready()) { await wait(200); if (mine !== turn || was !== at()) return; }
  if (!r.who) { take().catch(() => {}); return; }
  await act(async () => {
    store.busy = true;
    try {
      const x = await take(); if (!x.who) return null;
      const w = world(); w.me.walking = false; w.me.col = 0; w.face(x.who); sfx.steps(); await wait(350);
      await w.approach(x.who, 9); w.face(x.who); await wait(200);
      while (document.querySelector('.modal:not(.hidden)')) await wait(200);      // 걸어오는 동안 메뉴나 수첩을 폈으면 덮을 때까지 기다렸다 말을 건다
      return await talk(x.who, x.line, x.mine);
    } finally { store.busy = false; }
  });
}
