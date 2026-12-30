import { launch, toOffice } from './drive.mjs'; import { sleep, goTo } from './proto_game.mjs';
const { browser, page, errors } = await launch(); await toOffice(page, process.env.GAME);
for (const [room, who] of [['lobby', 'extra:guard'], ['gukbap', 'extra:owner'], ['gukbap', 'extra:kim']]) { await page.evaluate(async (t) => { const v = (await import('/js/stage.js')).view(); if (v.world.id !== t) await v.travel(t); }, room); await sleep(1300);
  const r = await goTo(page, who); await page.screenshot({ path: `cast/g/${who.slice(6)}.png` }); await page.keyboard.press('Space'); await sleep(1500); const t = await page.evaluate(() => { const d = document.getElementById('dialog'); return d.classList.contains('hidden') ? null : d.querySelector('.text').textContent; }); console.log(who, r.ok ? '닿음' : '*** 못 감', t ? '대화 뜸' : '*** 안 뜸');
  for (let i = 0; i < 40; i++) { if (await page.evaluate(() => document.getElementById('dialog').classList.contains('hidden'))) break; await page.keyboard.press(i % 3 === 2 ? 'Escape' : 'Space'); await sleep(200); } await sleep(300); }
console.log(JSON.stringify(errors)); await browser.close();
