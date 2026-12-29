// 실제 게임에서 방마다 조사 지점·출구에 걸어가서: 안내 글씨가 화면 안에 뜨는지, 3D 맵인지, 스페이스에 반응하는지 본다.
// node spots_check.mjs <ipo|wit> <저장폴더>   (GAME=서버 주소)
import { launch, toOffice } from './drive.mjs';
import { goTo, sleep, flush, peek } from './proto_game.mjs';
const [which, out] = process.argv.slice(2); const U = process.env.GAME; let bad = 0; const { browser, page, errors } = await launch();
const ck = (ok, w) => { if (!ok) bad++; console.log(`[${which}]`, ok ? '통과' : '*** 실패', w); };
const ev = (f, a) => page.evaluate(f, a);
const travel = (to) => ev(async (to) => { const s = await import('/js/stage.js'); await s.view().travel(to); }, to);
const info = () => ev(async () => { const v = (await import('/js/stage.js')).view(); const w = v.world; const p = document.getElementById('prompt'); const r = p.getBoundingClientRect(); const cs = getComputedStyle(p);
  return { three: !!v.set, place: w.id, target: w.target && `${w.target.kind}:${w.target.id}`, glow: w.glow.id, shown: !p.classList.contains('hidden') && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0.5, text: p.textContent.trim(), box: [r.left, r.top, r.right, r.bottom].map(Math.round), font: cs.fontFamily.slice(0, 30),
    spots: w.place.spots.map((s) => s.id), exits: w.place.exits.map((e) => e.to), dialog: !document.getElementById('dialog').classList.contains('hidden') }; });
const ui = () => ev(async () => { const on = (await import('/js/witness/main.js')).free(); const q = (s) => document.querySelector(s); const vis = (s) => !!q(s) && !q(s).classList.contains('hidden'); return { on, dialog: vis('#dialog'), film: vis('#film'), recall: vis('#recall'), book: vis('#wbook'), lids: q('#lids').className, black: vis('#black'), hud: vis('#whud') }; });
const free = (u) => u.on && u.hud && !u.dialog && !u.film && !u.recall && !u.book && !u.lids && !u.black;
const untilFree = async (ms = 20000) => { const t = Date.now(); for (;;) { const u = await ui(); if (free(u)) return; if (Date.now() - t > ms) throw new Error('자유 이동으로 안 돌아옴 ' + JSON.stringify(u)); if (u.dialog || u.film) await page.keyboard.press('Space'); else if (u.recall || u.book) await page.keyboard.press('Escape'); await sleep(90); } };
const calm = async () => { await untilFree(); await sleep(300); await untilFree(); };
async function room(id, { press = true, skip = [] } = {}) {
  const first = await info(); if (first.place !== id) { await travel(id); await sleep(1300); }
  const i0 = await info(); ck(i0.three && i0.place === id, `${id}: 3D 맵으로 열린다`);
  for (const t of [...i0.spots.map((s) => `spot:${s}`), ...i0.exits.map((e) => `exit:${e}`)]) {
    if (skip.includes(t)) continue;
    const r = await goTo(page, t); if (!r.ok) { ck(false, `${id} ${t}: 걸어서 못 감 ${JSON.stringify(r.last?.fail || r.target)}`); continue; }
    await sleep(450); const i = await info(); const [l, tp, rt, b] = i.box; const inside = l >= 0 && tp >= 0 && rt <= 1280 && b <= 720 && rt - l > 20;
    ck(i.shown && inside && i.text.length > 1, `${id} ${t}: 안내 글씨 "${i.text}" [${i.box}]`);
    if (t.startsWith('spot:')) ck(i.glow === t.slice(5), `${id} ${t}: 물건이 빛난다`);
    await page.screenshot({ path: `${out}/${id}_${t.replace(':', '_')}_1.png` });
    if (press && t.startsWith('spot:')) { await page.keyboard.press('Space'); await sleep(1100); const j = await info(); await page.screenshot({ path: `${out}/${id}_${t.replace(':', '_')}_2.png` }); ck(j.dialog, `${id} ${t}: 스페이스 → 글이 뜬다`); await flush(page); await sleep(500);
      if (which === 'wit') await calm(); else { for (let n = 0; n < 40; n++) { const q = await ev(() => document.getElementById('dialog').classList.contains('hidden')); if (q) break; await page.keyboard.press('Space'); await sleep(200); } await sleep(400); } }
  }
}
try {
  if (which === 'ipo') { await toOffice(page, U); await sleep(800); await room('lobby'); await room('gukbap'); }
  else {
    await page.goto(U); await ev(async () => { const p = async (u, b) => (await fetch('/api/w/' + u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) })).json(); const { sid } = await p('new', {}); for (const [u, b] of [['look', { spot: 'w_window' }], ['recall', { text: '비' }]]) await p(u, { sid, ...b }); addEventListener('pagehide', () => localStorage.setItem('whiteout.save', JSON.stringify({ sid, case: 'witness', spot: null, seen: [], time: Date.now() }))); });
    await page.reload(); await page.waitForFunction(() => document.querySelector('#home').classList.contains('on')); await sleep(400); await page.keyboard.press('Space'); await page.waitForFunction(() => !document.querySelector('#whud').classList.contains('hidden') && !document.querySelector('#lids').className, null, { timeout: 20000 }); await sleep(900);
    await room('ward'); await room('hall', { skip: ['exit:ward'] });
    // 장이 바뀌면 생기는 것: 2장의 죽, 4장의 신발 자국 (그림만 본다)
    await ev(async () => { (await import('/js/witness/places.js')).seat(4); }); await travel('ward'); await sleep(1300); await room('ward', { press: false, skip: ['spot:w_hand', 'spot:w_locker', 'spot:w_window', 'spot:w_monitor', 'spot:w_charger', 'exit:hall'] });
    await travel('hall'); await sleep(1300); await room('hall', { press: false, skip: ['spot:h_station', 'spot:h_vending', 'spot:h_board', 'spot:h_clock', 'exit:ward'] });
  }
} catch (e) { bad++; console.log(`[${which}] *** 멈춤`, e.message.split('\n')[0]); await page.screenshot({ path: `${out}/${which}_멈춤.png` }); }
console.log(`[${which}] 콘솔 에러`, JSON.stringify(errors.slice(0, 6))); console.log(`[${which}] ${bad ? `실패 ${bad}` : '전부 통과'}`); await browser.close(); process.exit(bad ? 1 : 0);
