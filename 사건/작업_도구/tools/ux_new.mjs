// 새로 고친 화면들: node ux_new.mjs <url> <out> <w> <h> <board|laptop|w>
import { boot, goTo, put, sleep } from './ux_lib.mjs';
const [U, out, w, h, part] = process.argv.slice(2); const b = await boot(U, +w, +h); const { page, ev, post } = b; const K = (k) => page.keyboard.press(k); const shot = (n) => page.screenshot({ path: `${out}/${w}_${n}.png` }); const say = (...a) => console.log(part, ...a);
const rich = async () => {
  const made = await post('/api/new'); const { sid } = made; const seen = ['trophy', 'diary', 'clock', 'phone', 'cabinet', 'sua_desk', 'whiteboard', 'balloons', 'body', 'server_door']; for (const object of seen) await post('/api/investigate', { sid, object }).catch((e) => say(object, e.message));
  let st = made.state; for (const npc of ['sua', 'boss']) for (let i = 0; i < 3; i++) { const t = st.suspects[npc].topics.find((t) => !t.heard); if (t) st = (await post('/api/talk', { sid, npc, choice: t.id }).catch((e) => say(e.message)))?.state ?? st; }
  for (const q of ['출입', '주차', '난방']) { const r = await post('/api/search', { sid, query: q }); for (const d of r.results) if (!d.locked) await post('/api/open_doc', { sid, doc: d.id }); }
  say('증거', st?.clues.length, '증언', st?.testimonies.length); return { sid, seen };
};
try {
  if (part === 'board') {
    const { sid, seen } = await rich(); await b.load(sid, { place: 'office', x: 120, y: 153, row: 'side', flip: true }, seen);
    await K('n'); await sleep(2600); await shot('b1'); await page.mouse.move(400, 300); await page.mouse.wheel(0, -100); await sleep(300); await shot('b2_zoom'); await K('z'); await sleep(200); await K('z'); await sleep(300); await shot('b3');
    const c = await page.locator('#notebook .clues li').first(); await c.click(); await sleep(300); await shot('b4_read'); await K('c'); await sleep(200); await page.locator('#notebook .testimonies li').first().click(); await sleep(300); await shot('b5_two'); await K('Escape');
    await sleep(200); await page.locator('#notebook .testimonies li').nth(1).hover(); await K('t'); await sleep(100); await page.locator('#notebook .clues li').nth(4).click(); await sleep(700); await page.keyboard.type('시간이 안 맞는다'); await shot('b6_jot'); await K('Enter'); await sleep(400); await shot('b7_word');
    say('메모', await ev(() => JSON.parse(localStorage.getItem('whiteout.board')).words)); await K('Escape'); await sleep(400);
    await goTo(page, 'npc:sua'); await K('Space'); await b.menuUp(); await K('n'); await sleep(1200); await shot('b8_pick'); 
    const li = await ev(() => [...document.querySelectorAll('#notebook li.pick')].length); say('고를 수 있는 증언', li); await page.locator('#notebook li.pick').first().click(); await sleep(500); await shot('b9_pick2'); await K('ArrowRight'); await K('Space'); await sleep(650); await shot('b10_close'); await sleep(900); await shot('b11_after');
  }
  if (part === 'laptop') {
    const { sid, seen } = await rich(); await b.load(sid, { place: 'office', x: 157, y: 150, row: 'up', flip: false }, seen); await K('l'); await sleep(400); await shot('l0');
    const find = async (q, n) => { await page.locator('#laptop input').fill(q); await K('Enter'); await sleep(700); await shot(n); }; await find('출입', 'l1'); await K('Enter'); await sleep(500); await shot('l2_log'); await find('ㅁㄴㅇㄹ', 'l3_none'); await find('츌입', 'l4_typo'); await find('단톡방', 'l5'); await K('Enter'); await sleep(500); await shot('l6_chat'); await find('실사 메일', 'l7'); await K('Enter'); await sleep(500); await shot('l8_mail'); await find('법인카드', 'l9_lock');
    await page.locator('#laptop input').fill('출입'); await K('Enter'); await sleep(600); await K('ArrowDown'); const cur = await ev(() => document.querySelector('.cur')?.className); await K('Enter'); await sleep(500); say('검색 뒤 ↓ Enter:', cur, await ev(() => document.querySelector('#laptop h3')?.textContent));
  }
  if (part === 'w') {
    const { sid } = await post('/api/w/new'); let s; const all = async () => { for (const spot of ['w_hand', 'w_locker', 'w_window', 'w_monitor', 'w_charger', 'w_food', 'h_station', 'h_vending', 'h_board', 'h_clock', 'h_floor', 'h_bag']) s = (await post('/api/w/look', { sid, spot }).catch(() => ({})))?.state ?? s; for (const npc of Object.keys(s.people)) for (let i = 0; i < 6; i++) { const t = s.people[npc].here && s.people[npc].topics.find((t) => !t.heard); if (!t) break; s = (await post('/api/w/talk', { sid, npc, topic: t.id }).catch(() => ({}))).state ?? s; } };
    await all(); for (const t of ['비', '싸웠다', '휴대폰']) { s = (await post('/api/w/recall', { sid, text: t })).state; await all(); } say('장', s.chapter, '모은 것', s.clues.length, '말', s.testimonies.length);
    await b.load(sid, { place: 'ward', x: 180, y: 80, row: 'up', flip: false }, []); await K('n'); await sleep(900); await shot('w1_book'); 
    for (const [i, id] of (await ev(() => [...document.querySelectorAll('#wbook .thing')].map((x) => x.dataset.id))).entries()) { await page.click(`#wbook [data-id="${id}"]`); await sleep(150); await page.locator('#wbook .read').screenshot({ path: `${out}/pic_${id}.png` }); }
    await K('c'); await page.click('#wbook [data-tab="said"]'); await sleep(200); await page.locator('#wbook .thing').nth(2).click(); await sleep(300); await shot('w2_two'); await K('Escape'); await sleep(300);
    await K('r'); await sleep(900); await shot('w3_recall'); await page.keyboard.type('바다'); await sleep(200); await shot('w4_type'); await K('Enter'); await sleep(1500); await shot('w5_miss'); await sleep(1500); await shot('w6_gone'); await page.keyboard.type('단추'); await K('Enter'); await sleep(2150); await shot('w7_hit'); await page.waitForFunction(() => !document.getElementById('film').classList.contains('hidden'), null, { timeout: 9000 }); await sleep(1500); await shot('w8_film'); for (let i = 0; i < 40 && await ev(() => !document.getElementById('film').classList.contains('hidden')); i++) { await K('Space'); await sleep(140); } await sleep(700); await shot('w9_reel');
  }
} catch (e) { say('***', e.message.split('\n')[0]); await shot(`x_${part}`); }
say('오류', b.errors.slice(0, 4)); await b.browser.close();
