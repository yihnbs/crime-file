// 국밥집 사장에게 여러 자리에서 진짜 키로 말 걸기 + 세 사람의 "다시 말 걸 때" 한 줄
import { boot, goTo, go, sleep, state, settle, SHOTS } from './polish_lib.mjs';
let bad = 0; const check = (ok, what) => { if (!ok) bad++; console.log(ok ? '통과' : '*** 실패', what); };
const { browser, page, errors, warns } = await boot({ map: process.argv[2] || '3d' }); await sleep(500);
const only = process.argv[3] ? [process.argv[3]] : []; const who = () => page.evaluate(() => [...document.querySelectorAll('#dialog .name, #dialog [class*=name]')].map((e) => e.textContent.trim()).filter(Boolean)[0] || '');
const text = () => page.evaluate(() => document.querySelector('#dialog').textContent);
const WANT = { boss: '더 있습니까?', sunja: '…또 뭐 물어보게?', sua: '...또 물어보실 게 있으세요?' };
const ready = () => page.evaluate(() => { const t = document.querySelector('#dialog .talk'); return !t.classList.contains('hidden') && [...t.querySelectorAll('button')].some((b) => !b.disabled); });
const lines = async () => { for (let i = 0; i < 150 && !(await ready()); i++) { await page.keyboard.press('Space'); await sleep(50); } };
for (const id of only) {
  await goTo(page, `npc:${id}`, { tries: 12 }); await page.keyboard.press('Space'); await sleep(200); await lines();
  if (await page.isVisible('#dialog .ask-open')) await page.click('#dialog .ask-open'); await page.click('#dialog .choices button >> nth=0'); await sleep(200); await lines(); await page.click('#dialog .bye'); await sleep(600);
  await goTo(page, `npc:${id}`, { tries: 12 }); await page.keyboard.press('Space'); let t = ''; for (let i = 0; i < 50 && !t.includes(WANT[id]); i++) { await sleep(60); t = await text(); } check(t.includes(WANT[id]), `${id} "${WANT[id]}"`); await page.screenshot({ path: `${SHOTS}/4_again_${id}.png` }); await lines(); await page.click('#dialog .bye'); await sleep(500);
}
if (process.argv[3]) { console.log('실패', bad, '에러', JSON.stringify(errors.slice(0, 3))); await browser.close(); process.exit(); }
await go(page, 'lobby'); await go(page, 'gukbap');
const r = await goTo(page, 'extra:owner', { tries: 12 }); check(r.ok, `사장에게 걸어가 말 걸기 자리 (${JSON.stringify(await page.evaluate(async () => { const w = (await import('/js/stage.js')).view().world; return [Math.round(w.me.x), Math.round(w.me.y), w.target?.id]; }))})`);
await page.keyboard.press('Space'); await sleep(900); check((await state(page)).busy, `대화가 열린다 (${await who()})`); await page.screenshot({ path: `${SHOTS}/4_owner.png` });
await settle(page); if (await page.isVisible('#dialog .bye')) await page.click('#dialog .bye'); await sleep(500);
// 진짜 world.js 의 pick() 으로, 걸어서 갈 수 있는 모든 칸에서 무엇이 잡히는지 다시 센다
const n = await page.evaluate(async () => {
  const { World } = await import('/js/world.js'); const { PLACES } = await import('/js/places.js'); const res = {};
  for (const id of Object.keys(PLACES)) {
    const w = new World(id, null); const P = PLACES[id]; const s = P.spawn._; const seen = new Set([`${s.x},${s.y}`]); const q = [[s.x, s.y]]; const c = res[id] = {}; for (const t of [...w.cast, ...P.spots, ...P.exits.map((e) => ({ id: '출구:' + e.to }))]) c[t.id] = 0;
    for (let i = 0; i < q.length; i++) { const [x, y] = q[i]; w.me.x = x; w.me.y = y; w.pick(); if (w.target) c[w.target.kind === 'exit' ? '출구:' + w.target.id : w.target.id]++; for (const [a, b] of [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]]) { const k = `${a},${b}`; if (!seen.has(k) && !w.hit(a, b)) { seen.add(k); q.push([a, b]); } } }
    if (id === 'office') { const k = P.spots.find((t) => t.id === 'clock'); c['벽시계 거리별'] = [0, 2, 4, 6, 8, 10].map((r) => `+${r}: ${q.filter(([x, y]) => Math.hypot(k.x - x, k.y - y) < Math.sqrt(0) + k.r + r + 8).length}`).join(' '); c.clock_r = k.r; }
  } return res;
}); console.log(JSON.stringify(n, null, 0));
 console.log('실패', bad, '에러', JSON.stringify(errors.slice(0, 3)), '경고', JSON.stringify(warns.slice(0, 2))); await browser.close();
